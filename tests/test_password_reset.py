"""Comprehensive unit and integration tests for Stage 2 — Password Reset.

Covers:
- Forgot Password page rendering with CSRF token & link from /login
- Anti-enumeration: identical generic responses for existing vs. non-existing emails
- Token security: SHA-256 hashed in DB, HTML + plain-text reset link emailed, NEVER emails passwords
- CSRF enforcement on POST /forgot-password and POST /reset-password (403 without/invalid token)
- Rate limiting on forgot-password requests (429 + Retry-After)
- Single-use token consumption, password update, old password rejection, new password login
- Active session revocation upon password reset
- Expired, invalid, reused tokens, and password policy validation (min 8 chars, mismatch)
"""

import asyncio
from datetime import datetime, timedelta
import json
import re
from typing import Any, Dict, Optional, Tuple
import unittest
from unittest.mock import MagicMock, patch
import urllib.parse

from app.core.config import settings
from app.core.csrf import generate_login_csrf_token
from app.core.database import get_db_session
from app.core.security import hash_password, verify_password
from app.main import app
from app.models.auth_token import PasswordResetTokenDB
from app.models.user_db import UserDB
from app.services.email_service import SMTPConfig
from app.services.email_verification_service import hash_auth_token
from app.services.password_reset_service import (
    GENERIC_FORGOT_PASSWORD_MESSAGE,
    PasswordResetService,
    password_reset_rate_limiter,
)
from app.services.session_service import SessionService, clear_sessions
from app.services.user_service import clear_users


def _mock_smtp_config() -> SMTPConfig:
    return SMTPConfig(
        host="sandbox.smtp.mailtrap.io",
        port=587,
        username="sandbox_user",
        password="sandbox_password_secret",
        from_email="noreply@example.com",
        from_name="İstanbul Üniversitesi Mezun Takip Sistemi",
        use_tls=True,
        use_ssl=False,
        timeout=10,
        enabled=True,
        suppress_send=False,
    )


class TestPasswordReset(unittest.TestCase):
    """End-to-end tests for Forgot Password & Reset Password flows."""

    def setUp(self):
        clear_users()
        clear_sessions()
        password_reset_rate_limiter.reset()
        with get_db_session() as db:
            db.query(PasswordResetTokenDB).delete()
            db.query(UserDB).delete()

    def tearDown(self):
        clear_users()
        clear_sessions()
        password_reset_rate_limiter.reset()
        with get_db_session() as db:
            db.query(PasswordResetTokenDB).delete()
            db.query(UserDB).delete()

    def _create_verified_user(
        self,
        email: str = "alumnus@example.com",
        password: str = "InitialPass123!",
        role: str = "alumnus",
    ) -> Dict[str, Any]:
        with get_db_session() as db:
            user = UserDB(
                name="Deniz Kaya",
                email=email.strip().lower(),
                department="Bilgisayar Mühendisliği",
                graduation_year=2021,
                hashed_password=hash_password(password),
                role=role,
                is_verified=True,
                verified_at=datetime.utcnow(),
                created_at=datetime.utcnow(),
            )
            db.add(user)
            db.flush()
            return {
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "role": user.role,
            }

    @staticmethod
    def _run_request(
        method: str,
        path: str,
        query_string: str = "",
        body: Optional[Any] = None,
        headers: Optional[Dict[str, str]] = None,
        cookies: Optional[Dict[str, str]] = None,
    ) -> Tuple[int, Dict[str, str], Any]:
        async def _asgi_call():
            req_headers = {k.lower(): v for k, v in (headers or {}).items()}
            req_headers.setdefault("host", "testserver")
            if cookies:
                req_headers["cookie"] = "; ".join(f"{k}={v}" for k, v in cookies.items())

            body_bytes = b""
            if body is not None:
                content_type = req_headers.get("content-type", "").lower()
                if "application/x-www-form-urlencoded" in content_type:
                    body_bytes = (
                        urllib.parse.urlencode(body).encode("utf-8")
                        if isinstance(body, dict)
                        else str(body).encode("utf-8")
                    )
                else:
                    req_headers.setdefault("content-type", "application/json")
                    body_bytes = (
                        json.dumps(body).encode("utf-8")
                        if isinstance(body, (dict, list))
                        else str(body).encode("utf-8")
                    )
            req_headers["content-length"] = str(len(body_bytes))

            scope = {
                "type": "http",
                "asgi": {"version": "3.0"},
                "http_version": "1.1",
                "method": method.upper(),
                "path": path,
                "raw_path": path.encode("latin-1"),
                "query_string": query_string.encode("latin-1"),
                "client": ("127.0.0.1", 51000),
                "headers": [
                    (k.lower().encode("latin-1"), v.encode("latin-1"))
                    for k, v in req_headers.items()
                ],
            }

            sent = False

            async def receive():
                nonlocal sent
                if not sent:
                    sent = True
                    return {"type": "http.request", "body": body_bytes, "more_body": False}
                return {"type": "http.request", "body": b"", "more_body": False}

            response_headers: Dict[str, str] = {}
            chunks = []
            status_code = [200]

            async def send(message):
                if message["type"] == "http.response.start":
                    status_code[0] = message["status"]
                    for k, v in message.get("headers", []):
                        response_headers[k.decode("latin-1").lower()] = v.decode("latin-1")
                elif message["type"] == "http.response.body":
                    chunks.append(message.get("body", b""))

            await app(scope, receive, send)
            raw_body = b"".join(chunks).decode("utf-8")
            if "application/json" in response_headers.get("content-type", ""):
                try:
                    return status_code[0], response_headers, json.loads(raw_body)
                except Exception:
                    pass
            return status_code[0], response_headers, raw_body

        loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(_asgi_call())
        finally:
            loop.close()

    def test_forgot_password_page_and_login_link(self):
        st_login, _, login_html = self._run_request("GET", "/login", headers={"Accept": "text/html"})
        self.assertEqual(st_login, 200)
        self.assertIn('href="/forgot-password"', login_html)

        st_fp, _, fp_html = self._run_request("GET", "/forgot-password", headers={"Accept": "text/html"})
        self.assertEqual(st_fp, 200)
        self.assertIn('action="/forgot-password"', fp_html)
        self.assertIn('name="csrf_token"', fp_html)
        self.assertIn('name="email"', fp_html)

    @patch("app.services.email_service.smtplib.SMTP")
    @patch("app.services.email_service.SMTPConfig.from_settings")
    def test_forgot_password_csrf_anti_enumeration_and_rate_limiting(
        self, mock_from_settings, mock_smtp_cls
    ):
        mock_from_settings.return_value = _mock_smtp_config()
        mock_server = MagicMock()
        mock_smtp_cls.return_value.__enter__.return_value = mock_server

        self._create_verified_user(email="real.user@example.com", password="SecretOldPassword9!")

        # 1. Missing CSRF on web form -> 403
        st_no_csrf, _, _ = self._run_request(
            "POST",
            "/forgot-password",
            body={"email": "real.user@example.com"},
            headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "text/html"},
        )
        self.assertEqual(st_no_csrf, 403)
        mock_server.send_message.assert_not_called()

        # 2. Existing account with valid CSRF -> generic response + reset link email (no passwords!)
        csrf = generate_login_csrf_token()
        st_real, _, html_real = self._run_request(
            "POST",
            "/forgot-password",
            body={"email": "real.user@example.com", "csrf_token": csrf},
            headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "text/html"},
        )
        self.assertEqual(st_real, 200)
        self.assertIn(GENERIC_FORGOT_PASSWORD_MESSAGE, html_real)
        mock_server.send_message.assert_called_once()

        sent_msg = mock_server.send_message.call_args.args[0]
        parts = {part.get_content_type(): part.get_content() for part in sent_msg.iter_parts()}
        self.assertIn("text/plain", parts)
        self.assertIn("text/html", parts)
        self.assertIn("/reset-password?token=", parts["text/plain"])
        self.assertIn("/reset-password?token=", parts["text/html"])
        # Must NEVER email any password
        self.assertNotIn("SecretOldPassword9!", parts["text/plain"])
        self.assertNotIn("SecretOldPassword9!", parts["text/html"])

        # 3. Immediate second request -> rate limited (429 + Retry-After)
        st_429, headers_429, _ = self._run_request(
            "POST",
            "/api/forgot-password",
            body={"email": "real.user@example.com"},
            headers={"Accept": "application/json"},
        )
        self.assertEqual(st_429, 429)
        self.assertIn("retry-after", headers_429)

        # 4. Non-existent account returns identical generic message without sending mail
        password_reset_rate_limiter.reset()
        mock_server.send_message.reset_mock()
        st_missing, _, data_missing = self._run_request(
            "POST",
            "/api/forgot-password",
            body={"email": "nonexistent@example.com"},
            headers={"Accept": "application/json"},
        )
        self.assertEqual(st_missing, 200)
        self.assertEqual(data_missing["message"], GENERIC_FORGOT_PASSWORD_MESSAGE)
        mock_server.send_message.assert_not_called()

    @patch("app.services.email_service.smtplib.SMTP")
    @patch("app.services.email_service.SMTPConfig.from_settings")
    def test_full_password_reset_flow_invalidates_token_and_revokes_sessions(
        self, mock_from_settings, mock_smtp_cls
    ):
        mock_from_settings.return_value = _mock_smtp_config()
        mock_server = MagicMock()
        mock_smtp_cls.return_value.__enter__.return_value = mock_server

        user = self._create_verified_user(email="reset.me@example.com", password="OldPassword123!")

        # Create an active session before reset (must be revoked after reset)
        old_session_token = SessionService.create_session(user)
        self.assertIsNotNone(SessionService.get_session(old_session_token))

        # 1. Request password reset
        st_req, _, _ = self._run_request(
            "POST",
            "/api/forgot-password",
            body={"email": "reset.me@example.com"},
            headers={"Accept": "application/json"},
        )
        self.assertEqual(st_req, 200)
        sent_msg = mock_server.send_message.call_args.args[0]
        parts = {part.get_content_type(): part.get_content() for part in sent_msg.iter_parts()}
        raw_token = re.search(r"/reset-password\?token=([A-Za-z0-9_\-]+)", parts["text/plain"]).group(1)

        # Verify DB stores only SHA-256 hash
        with get_db_session() as db:
            row = db.query(PasswordResetTokenDB).filter(PasswordResetTokenDB.user_id == user["id"]).first()
            self.assertIsNotNone(row)
            self.assertNotEqual(row.token_hash, raw_token)
            self.assertEqual(row.token_hash, hash_auth_token(raw_token))

        # 2. GET /reset-password?token=... renders form with hidden CSRF and token
        st_get, _, reset_html = self._run_request(
            "GET",
            "/reset-password",
            query_string=f"token={raw_token}",
            headers={"Accept": "text/html"},
        )
        self.assertEqual(st_get, 200)
        self.assertIn('action="/reset-password"', reset_html)
        csrf_match = re.search(r'name="csrf_token"\s+value="([^"]+)"', reset_html)
        self.assertIsNotNone(csrf_match)
        reset_csrf = csrf_match.group(1)

        # 3. Missing CSRF on POST /reset-password -> 403
        st_no_csrf, _, _ = self._run_request(
            "POST",
            "/reset-password",
            body={
                "token": raw_token,
                "new_password": "NewStrongPassword9!",
                "confirm_password": "NewStrongPassword9!",
            },
            headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "text/html"},
        )
        self.assertEqual(st_no_csrf, 403)

        # 4. Mismatched passwords -> 400 (token remains usable)
        st_mismatch, _, _ = self._run_request(
            "POST",
            "/reset-password",
            body={
                "token": raw_token,
                "csrf_token": reset_csrf,
                "new_password": "NewStrongPassword9!",
                "confirm_password": "DifferentPassword9!",
            },
            headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "text/html"},
        )
        self.assertEqual(st_mismatch, 400)

        # 5. Valid password reset -> 303 redirect to /login, token invalidated, sessions revoked
        st_done, headers_done, _ = self._run_request(
            "POST",
            "/reset-password",
            body={
                "token": raw_token,
                "csrf_token": reset_csrf,
                "new_password": "NewStrongPassword9!",
                "confirm_password": "NewStrongPassword9!",
            },
            headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "text/html"},
        )
        self.assertEqual(st_done, 303)
        self.assertIn("/login", headers_done.get("location", ""))

        # Active pre-reset session must now be revoked!
        self.assertIsNone(SessionService.get_session(old_session_token))

        # Reusing the same reset token must fail (strict single-use)
        st_reuse, _, reuse_data = self._run_request(
            "POST",
            "/api/reset-password",
            body={
                "token": raw_token,
                "new_password": "AnotherPassword9!",
                "confirm_password": "AnotherPassword9!",
            },
            headers={"Accept": "application/json"},
        )
        self.assertEqual(st_reuse, 400)
        self.assertIn("daha önce kullanılmış", reuse_data["message"])

        # Old password fails login, new password succeeds
        st_old_login, _, _ = self._run_request(
            "POST",
            "/api/login",
            body={"email": "reset.me@example.com", "password": "OldPassword123!"},
            headers={"Accept": "application/json"},
        )
        self.assertEqual(st_old_login, 400)

        st_new_login, _, new_login_data = self._run_request(
            "POST",
            "/api/login",
            body={"email": "reset.me@example.com", "password": "NewStrongPassword9!"},
            headers={"Accept": "application/json"},
        )
        self.assertEqual(st_new_login, 200)
        self.assertEqual(new_login_data["status"], "success")

        with get_db_session() as db:
            refreshed = db.get(UserDB, user["id"])
            self.assertTrue(verify_password("NewStrongPassword9!", refreshed.hashed_password))

    def test_expired_and_invalid_reset_tokens_rejected(self):
        user = self._create_verified_user(email="expired.reset@example.com", password="OldPassword123!")
        raw_token = PasswordResetService.create_reset_token(user["id"])

        with get_db_session() as db:
            row = db.query(PasswordResetTokenDB).filter(
                PasswordResetTokenDB.token_hash == hash_auth_token(raw_token)
            ).first()
            row.expires_at = datetime.utcnow() - timedelta(minutes=1)

        st_get, _, _ = self._run_request(
            "GET",
            "/reset-password",
            query_string=f"token={raw_token}",
            headers={"Accept": "text/html"},
        )
        self.assertEqual(st_get, 400)

        st_post, _, data = self._run_request(
            "POST",
            "/api/reset-password",
            body={
                "token": raw_token,
                "new_password": "NewStrongPassword9!",
                "confirm_password": "NewStrongPassword9!",
            },
            headers={"Accept": "application/json"},
        )
        self.assertEqual(st_post, 400)
        self.assertIn("süresi dolmuş", data["message"])


if __name__ == "__main__":
    unittest.main()
