"""Comprehensive unit and integration tests for Stage 1 — Email Verification.

Covers:
- Registration creating unverified account (`is_verified=False`) and sending HTML + plain-text verification email
- Token security: SHA-256 hashing in DB (raw token never stored), single-use consumption, expiration, invalidation on resend
- Enforcement: unverified users blocked from login (/login, /api/login) and protected routes (/dashboard, /api/me, /admin)
- Verification flow: GET /verify-email and POST /api/verify-email activate user and allow login
- Resend verification: CSRF enforcement, rate limiting (429 + Retry-After), anti-enumeration generic responses
- Preservation of pre-existing/admin accounts and role-based security rules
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
from app.core.security import hash_password
from app.main import app
from app.models.auth_token import EmailVerificationTokenDB
from app.models.user_db import UserDB
from app.services.email_service import SMTPConfig
from app.services.email_verification_service import (
    EmailVerificationService,
    GENERIC_RESEND_MESSAGE,
    hash_auth_token,
    resend_verification_rate_limiter,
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


class TestEmailVerification(unittest.TestCase):
    """End-to-end tests for email verification tokens, templates, and access enforcement."""

    def setUp(self):
        clear_users()
        clear_sessions()
        resend_verification_rate_limiter.reset()
        with get_db_session() as db:
            db.query(EmailVerificationTokenDB).delete()
            db.query(UserDB).delete()

    def tearDown(self):
        clear_users()
        clear_sessions()
        resend_verification_rate_limiter.reset()
        with get_db_session() as db:
            db.query(EmailVerificationTokenDB).delete()
            db.query(UserDB).delete()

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
                "client": ("127.0.0.1", 50000),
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

    @patch("app.services.email_service.smtplib.SMTP")
    @patch("app.services.email_service.SMTPConfig.from_settings")
    def test_registration_creates_unverified_user_hashes_token_and_sends_multipart_email(
        self, mock_from_settings, mock_smtp_cls
    ):
        mock_from_settings.return_value = _mock_smtp_config()
        mock_server = MagicMock()
        mock_smtp_cls.return_value.__enter__.return_value = mock_server

        status_code, _, data = self._run_request(
            "POST",
            "/api/register",
            body={
                "name": "Elif Aydın",
                "email": "elif.aydin@example.com",
                "department": "Bilgisayar Mühendisliği",
                "graduation_year": 2024,
                "password": "StrongPassword1!",
                "confirm_password": "StrongPassword1!",
            },
            headers={"Accept": "application/json"},
        )

        self.assertEqual(status_code, 201)
        self.assertEqual(data["status"], "success")
        self.assertFalse(data["data"]["is_verified"])

        # Email sent with both HTML and plain-text templates
        mock_server.send_message.assert_called_once()
        sent_msg = mock_server.send_message.call_args.args[0]
        self.assertEqual(sent_msg["To"], "elif.aydin@example.com")
        self.assertIn("Doğrulayın", sent_msg["Subject"])
        self.assertTrue(sent_msg.is_multipart())
        parts = {part.get_content_type(): part.get_content() for part in sent_msg.iter_parts()}
        self.assertIn("text/plain", parts)
        self.assertIn("text/html", parts)

        # Extract raw token from verification URL
        match = re.search(r"/verify-email\?token=([A-Za-z0-9_\-]+)", parts["text/plain"])
        self.assertIsNotNone(match, "Verification URL with token must be in plain-text email")
        raw_token = match.group(1)
        self.assertIn(raw_token, parts["text/html"])
        # Password must never be in email
        self.assertNotIn("StrongPassword1!", parts["text/plain"])
        self.assertNotIn("StrongPassword1!", parts["text/html"])

        # Database stores ONLY SHA-256 hash, never the raw token
        with get_db_session() as db:
            user = db.query(UserDB).filter(UserDB.email == "elif.aydin@example.com").first()
            self.assertIsNotNone(user)
            self.assertFalse(user.is_verified)
            self.assertIsNone(user.verified_at)

            token_row = db.query(EmailVerificationTokenDB).filter(
                EmailVerificationTokenDB.user_id == user.id
            ).first()
            self.assertIsNotNone(token_row)
            self.assertNotEqual(token_row.token_hash, raw_token)
            self.assertEqual(token_row.token_hash, hash_auth_token(raw_token))
            self.assertIsNone(token_row.used_at)

    @patch("app.services.email_service.smtplib.SMTP")
    @patch("app.services.email_service.SMTPConfig.from_settings")
    def test_unverified_user_blocked_at_login_and_allowed_after_single_use_verification(
        self, mock_from_settings, mock_smtp_cls
    ):
        mock_from_settings.return_value = _mock_smtp_config()
        mock_server = MagicMock()
        mock_smtp_cls.return_value.__enter__.return_value = mock_server

        # 1. Register new user
        st_reg, _, _ = self._run_request(
            "POST",
            "/api/register",
            body={
                "name": "Caner Demir",
                "email": "caner.demir@example.com",
                "department": "Elektrik-Elektronik",
                "graduation_year": 2023,
                "password": "Password123!",
                "confirm_password": "Password123!",
            },
            headers={"Accept": "application/json"},
        )
        self.assertEqual(st_reg, 201)

        sent_msg = mock_server.send_message.call_args.args[0]
        parts = {part.get_content_type(): part.get_content() for part in sent_msg.iter_parts()}
        raw_token = re.search(r"/verify-email\?token=([A-Za-z0-9_\-]+)", parts["text/plain"]).group(1)

        # 2. Unverified login via /api/login is blocked with 403
        st_api_login, _, login_err = self._run_request(
            "POST",
            "/api/login",
            body={"email": "caner.demir@example.com", "password": "Password123!"},
            headers={"Accept": "application/json"},
        )
        self.assertEqual(st_api_login, 403)
        self.assertEqual(login_err.get("code"), "email_not_verified")

        # 3. Unverified login via web form /login is blocked with 403 and offers resend link
        csrf = generate_login_csrf_token()
        st_web_login, _, login_html = self._run_request(
            "POST",
            "/login",
            body={
                "email": "caner.demir@example.com",
                "password": "Password123!",
                "csrf_token": csrf,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "text/html"},
        )
        self.assertEqual(st_web_login, 403)
        self.assertIn("/resend-verification", login_html)

        # Wrong password still returns generic 400 (no enumeration of verification status)
        st_wrong_pw, _, wrong_pw_data = self._run_request(
            "POST",
            "/api/login",
            body={"email": "caner.demir@example.com", "password": "WrongPassword!"},
            headers={"Accept": "application/json"},
        )
        self.assertEqual(st_wrong_pw, 400)
        self.assertNotIn("code", wrong_pw_data)

        # 4. Verify email via GET /verify-email?token=...
        st_verify, _, verify_html = self._run_request(
            "GET",
            "/verify-email",
            query_string=f"token={raw_token}",
            headers={"Accept": "text/html"},
        )
        self.assertEqual(st_verify, 200)
        self.assertIn("E-posta Adresiniz Doğrulandı", verify_html)

        # 5. Reusing the same token must fail (strict single-use)
        st_reuse, _, reuse_html = self._run_request(
            "GET",
            "/verify-email",
            query_string=f"token={raw_token}",
            headers={"Accept": "text/html"},
        )
        self.assertEqual(st_reuse, 400)
        self.assertIn("daha önce kullanılmış", reuse_html)

        # 6. Now login succeeds!
        st_ok_login, _, ok_data = self._run_request(
            "POST",
            "/api/login",
            body={"email": "caner.demir@example.com", "password": "Password123!"},
            headers={"Accept": "application/json"},
        )
        self.assertEqual(st_ok_login, 200)
        self.assertEqual(ok_data["status"], "success")
        self.assertTrue(ok_data["data"]["is_verified"])

    def test_expired_and_invalid_verification_tokens_are_rejected(self):
        with get_db_session() as db:
            user = UserDB(
                name="Expired User",
                email="expired@example.com",
                department="Matematik",
                graduation_year=2020,
                hashed_password=hash_password("Pass1234!"),
                role="alumnus",
                is_verified=False,
                created_at=datetime.utcnow(),
            )
            db.add(user)
            db.flush()
            user_id = user.id

        # Create an already-expired token
        raw_token = EmailVerificationService.create_verification_token(user_id)
        with get_db_session() as db:
            row = db.query(EmailVerificationTokenDB).filter(
                EmailVerificationTokenDB.token_hash == hash_auth_token(raw_token)
            ).first()
            row.expires_at = datetime.utcnow() - timedelta(minutes=5)

        st_exp, _, data_exp = self._run_request(
            "POST",
            "/api/verify-email",
            body={"token": raw_token},
            headers={"Accept": "application/json"},
        )
        self.assertEqual(st_exp, 400)
        self.assertIn("süresi dolmuş", data_exp["message"])

        # Random unknown token
        st_bad, _, _ = self._run_request(
            "POST",
            "/api/verify-email",
            body={"token": "invalid-token-that-does-not-exist-1234567890"},
            headers={"Accept": "application/json"},
        )
        self.assertEqual(st_bad, 400)

        with get_db_session() as db:
            refreshed = db.get(UserDB, user_id)
            self.assertFalse(refreshed.is_verified)

    def test_middleware_blocks_unverified_session_from_protected_routes_while_preserving_admin(self):
        with get_db_session() as db:
            unverified = UserDB(
                name="Unverified Member",
                email="unverified@example.com",
                department="Tarih",
                graduation_year=2022,
                hashed_password=hash_password("Pass1234!"),
                role="alumnus",
                is_verified=False,
                created_at=datetime.utcnow(),
            )
            admin = UserDB(
                name="Verified Admin",
                email="admin@example.com",
                department="Bilgisayar",
                graduation_year=2015,
                hashed_password=hash_password("AdminPass123!"),
                role="admin",
                is_verified=True,
                created_at=datetime.utcnow(),
            )
            db.add_all([unverified, admin])
            db.flush()
            unverified_dict = {"id": unverified.id, "name": unverified.name, "email": unverified.email, "role": "alumnus"}
            admin_dict = {"id": admin.id, "name": admin.name, "email": admin.email, "role": "admin"}

        # Even if a session exists for an unverified user, middleware blocks protected routes
        unv_token = SessionService.create_session(unverified_dict)
        unv_cookies = {settings.SESSION_COOKIE_NAME: unv_token}

        st_api, _, _ = self._run_request("GET", "/api/me", headers={"Accept": "application/json"}, cookies=unv_cookies)
        self.assertEqual(st_api, 403)

        st_dash, headers_dash, _ = self._run_request("GET", "/dashboard", headers={"Accept": "text/html"}, cookies=unv_cookies)
        self.assertEqual(st_dash, 303)
        self.assertIn("/login", headers_dash.get("location", ""))

        # Existing verified admin still accesses /admin cleanly
        adm_token = SessionService.create_session(admin_dict)
        adm_cookies = {settings.SESSION_COOKIE_NAME: adm_token}
        st_admin, _, _ = self._run_request("GET", "/admin", headers={"Accept": "text/html"}, cookies=adm_cookies)
        self.assertEqual(st_admin, 200)

    @patch("app.services.email_service.smtplib.SMTP")
    @patch("app.services.email_service.SMTPConfig.from_settings")
    def test_resend_verification_csrf_anti_enumeration_invalidation_and_rate_limit(
        self, mock_from_settings, mock_smtp_cls
    ):
        mock_from_settings.return_value = _mock_smtp_config()
        mock_server = MagicMock()
        mock_smtp_cls.return_value.__enter__.return_value = mock_server

        with get_db_session() as db:
            user = UserDB(
                name="Resend User",
                email="resend@example.com",
                department="Hukuk",
                graduation_year=2022,
                hashed_password=hash_password("Pass1234!"),
                role="alumnus",
                is_verified=False,
                created_at=datetime.utcnow(),
            )
            db.add(user)
            db.flush()
            user_id = user.id

        old_token = EmailVerificationService.create_verification_token(user_id)

        # 1. Web form without CSRF must be rejected with 403
        st_no_csrf, _, _ = self._run_request(
            "POST",
            "/resend-verification",
            body={"email": "resend@example.com"},
            headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "text/html"},
        )
        self.assertEqual(st_no_csrf, 403)

        # 2. Valid resend via web form with CSRF succeeds and invalidates previous token
        csrf = generate_login_csrf_token()
        st_ok, _, html_ok = self._run_request(
            "POST",
            "/resend-verification",
            body={"email": "resend@example.com", "csrf_token": csrf},
            headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "text/html"},
        )
        self.assertEqual(st_ok, 200)
        self.assertIn(GENERIC_RESEND_MESSAGE, html_ok)
        mock_server.send_message.assert_called_once()

        # Old token must now be invalid
        st_old, _, _ = self._run_request(
            "POST",
            "/api/verify-email",
            body={"token": old_token},
            headers={"Accept": "application/json"},
        )
        self.assertEqual(st_old, 400)

        # 3. Immediate second request hits rate limit (429 + Retry-After)
        st_429, headers_429, _ = self._run_request(
            "POST",
            "/api/resend-verification",
            body={"email": "resend@example.com"},
            headers={"Accept": "application/json"},
        )
        self.assertEqual(st_429, 429)
        self.assertIn("retry-after", headers_429)

        # 4. Anti-enumeration: non-existent email returns identical generic message without sending mail
        resend_verification_rate_limiter.reset()
        mock_server.send_message.reset_mock()
        st_ghost, _, ghost_data = self._run_request(
            "POST",
            "/api/resend-verification",
            body={"email": "nobody@example.com"},
            headers={"Accept": "application/json"},
        )
        self.assertEqual(st_ghost, 200)
        self.assertEqual(ghost_data["message"], GENERIC_RESEND_MESSAGE)
        mock_server.send_message.assert_not_called()


if __name__ == "__main__":
    unittest.main()
