"""Unit and integration tests for Mailtrap SMTP configuration and Admin Panel Email Test feature.

All SMTP connections are strictly mocked; no real emails are ever sent.
"""

import asyncio
from datetime import datetime
import json
import logging
import smtplib
from typing import Any, Dict, Optional, Tuple
import unittest
from unittest.mock import MagicMock, patch
import urllib.parse

from app.core.config import Settings, settings
from app.core.database import get_db_session
from app.core.security import hash_password
from app.main import app
from app.models.user_db import UserDB
from app.services.email_service import (
    EmailService,
    EmailTestRateLimiter,
    SMTPConfig,
    email_test_rate_limiter,
)
from app.services.session_service import SessionService, clear_sessions
from app.services.user_service import UserService, clear_users


def _mailtrap_config(**overrides) -> SMTPConfig:
    """Returns a mocked Mailtrap Email Testing (Sandbox) SMTPConfig with test suppression off."""
    base = dict(
        host="sandbox.smtp.mailtrap.io",
        port=2525,
        username="mailtrap_sandbox_user_secret_991",
        password="mailtrap_sandbox_pass_secret_772",
        from_email="noreply@example.com",
        from_name="İstanbul Üniversitesi Mezun Takip Sistemi",
        use_tls=True,
        use_ssl=False,
        timeout=10,
        enabled=True,
        suppress_send=False,
    )
    base.update(overrides)
    return SMTPConfig(**base)


class TestMailtrapConfigResilience(unittest.TestCase):
    """Tests ensuring missing or malformed SMTP env vars never crash app startup."""

    def test_invalid_or_blank_smtp_values_do_not_crash_settings(self):
        cfg_settings = Settings(
            _env_file=None,
            SMTP_HOST="sandbox.smtp.mailtrap.io",
            SMTP_PORT="not-a-number",
            SMTP_TIMEOUT="invalid",
            SMTP_USE_TLS="",
            SMTP_USE_SSL="invalid-bool",
            MAIL_ENABLED="",
            SMTP_FROM_EMAIL="noreply@example.com",
        )
        self.assertIsNone(cfg_settings.SMTP_PORT)
        self.assertEqual(cfg_settings.SMTP_TIMEOUT, 10)
        self.assertTrue(cfg_settings.SMTP_USE_TLS)
        self.assertFalse(cfg_settings.SMTP_USE_SSL)
        self.assertTrue(cfg_settings.MAIL_ENABLED)
        self.assertFalse(cfg_settings.is_mail_configured)

    def test_out_of_range_smtp_port_marks_config_incomplete(self):
        cfg_settings = Settings(
            _env_file=None,
            SMTP_HOST="sandbox.smtp.mailtrap.io",
            SMTP_PORT="99999",
            SMTP_FROM_EMAIL="noreply@example.com",
        )
        self.assertIsNone(cfg_settings.SMTP_PORT)
        self.assertFalse(cfg_settings.is_mail_configured)

    def test_mailtrap_sandbox_detection_and_safe_status(self):
        cfg = _mailtrap_config()
        self.assertTrue(cfg.is_configured)
        self.assertTrue(cfg.is_mailtrap_sandbox)
        self.assertEqual(cfg.encryption_mode, "STARTTLS")

        status = EmailService.get_safe_status(config=cfg)
        self.assertTrue(status["enabled"])
        self.assertTrue(status["configured"])
        self.assertEqual(status["host"], "sandbox.smtp.mailtrap.io")
        self.assertEqual(status["port"], 2525)
        self.assertTrue(status["use_tls"])
        self.assertFalse(status["use_ssl"])
        self.assertTrue(status["auth_configured"])
        self.assertTrue(status["is_mailtrap_sandbox"])

        serialized = json.dumps(status)
        self.assertNotIn("mailtrap_sandbox_user_secret_991", serialized)
        self.assertNotIn("mailtrap_sandbox_pass_secret_772", serialized)


class TestAdminEmailTestFeature(unittest.TestCase):
    """End-to-end ASGI tests for /admin/email-test security, CSRF, SMTP, and rate limiting."""

    def setUp(self):
        clear_users()
        clear_sessions()
        email_test_rate_limiter.reset()
        with get_db_session() as db:
            db.query(UserDB).delete()

    def tearDown(self):
        clear_users()
        clear_sessions()
        email_test_rate_limiter.reset()
        with get_db_session() as db:
            db.query(UserDB).delete()

    def _create_user(
        self,
        name: str,
        email: str,
        role: str,
    ) -> Dict[str, Any]:
        hashed = hash_password("SecurePass123!")
        with get_db_session() as db:
            user = UserDB(
                name=name,
                email=email.strip().lower(),
                department="Bilgisayar Mühendisliği",
                graduation_year=2022,
                hashed_password=hashed,
                role=role,
                created_at=datetime.utcnow(),
            )
            db.add(user)
            db.flush()
            user_data = {
                "id": user.id,
                "user_id": user.id,
                "name": user.name,
                "email": user.email,
                "department": user.department,
                "graduation_year": user.graduation_year,
                "role": user.role,
            }

        UserService.create_user(
            id=user_data["id"],
            name=user_data["name"],
            email=user_data["email"],
            department=user_data["department"],
            graduation_year=user_data["graduation_year"],
            role=user_data["role"],
        )
        return user_data

    def _login(self, user_data: Dict[str, Any]) -> Tuple[str, Dict[str, str], str]:
        token = SessionService.create_session(user_data)
        session_info = SessionService.get_session(token)
        csrf_token = session_info.get("csrf_token", "") if session_info else ""
        return token, {settings.SESSION_COOKIE_NAME: token}, csrf_token

    @staticmethod
    def _run_request(
        method: str,
        path: str,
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
                "query_string": b"",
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

    # -------------------------------------------------------------------------
    # 1. Access Control (Admin allowed, Unauthenticated & Non-Admin rejected)
    # -------------------------------------------------------------------------
    @patch("app.services.email_service.smtplib.SMTP")
    @patch("app.services.email_service.SMTPConfig.from_settings")
    def test_admin_can_view_email_test_page_without_sending_email(
        self, mock_from_settings, mock_smtp_cls
    ):
        mock_from_settings.return_value = _mailtrap_config()
        admin = self._create_user("Admin User", "admin@example.com", "admin")
        _, cookies, _ = self._login(admin)

        status_code, _, html = self._run_request(
            "GET",
            "/admin/email-test",
            headers={"Accept": "text/html"},
            cookies=cookies,
        )

        self.assertEqual(status_code, 200)
        self.assertIn("E-posta / SMTP Testi", html)
        self.assertIn("sandbox.smtp.mailtrap.io", html)
        self.assertIn("2525", html)
        self.assertIn("STARTTLS", html)
        self.assertIn("Mailtrap Email Testing (Sandbox)", html)
        self.assertIn("Send Test Email", html)
        # Must NEVER send an email automatically on GET
        mock_smtp_cls.assert_not_called()

    def test_unauthenticated_access_rejected(self):
        status_get_html, headers_get, _ = self._run_request(
            "GET", "/admin/email-test", headers={"Accept": "text/html"}
        )
        self.assertEqual(status_get_html, 303)
        self.assertIn("/login", headers_get.get("location", ""))

        status_get_json, _, _ = self._run_request(
            "GET", "/admin/email-test", headers={"Accept": "application/json"}
        )
        self.assertEqual(status_get_json, 401)

        status_post_json, _, _ = self._run_request(
            "POST",
            "/admin/email-test",
            body={"recipient_email": "someone@example.com"},
            headers={"Accept": "application/json"},
        )
        self.assertEqual(status_post_json, 401)

    @patch("app.services.email_service.smtplib.SMTP")
    def test_non_admin_roles_rejected_on_get_and_post(self, mock_smtp_cls):
        for role in ("alumnus", "student", "academician"):
            user = self._create_user(f"User {role}", f"{role}@example.com", role)
            _, cookies, csrf = self._login(user)

            st_get, _, _ = self._run_request(
                "GET",
                "/admin/email-test",
                headers={"Accept": "text/html"},
                cookies=cookies,
            )
            self.assertEqual(st_get, 403, f"Role {role} should be forbidden on GET")

            st_post, _, _ = self._run_request(
                "POST",
                "/admin/email-test",
                body={"recipient_email": "target@example.com", "csrf_token": csrf},
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Accept": "text/html",
                },
                cookies=cookies,
            )
            self.assertEqual(st_post, 403, f"Role {role} should be forbidden on POST")

        mock_smtp_cls.assert_not_called()

    # -------------------------------------------------------------------------
    # 2. CSRF Validation
    # -------------------------------------------------------------------------
    @patch("app.services.email_service.smtplib.SMTP")
    def test_csrf_validation_rejects_missing_or_invalid_token(self, mock_smtp_cls):
        admin = self._create_user("Admin User", "admin@example.com", "admin")
        _, cookies, _ = self._login(admin)

        st_missing, _, _ = self._run_request(
            "POST",
            "/admin/email-test",
            body={"recipient_email": "target@example.com"},
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Accept": "text/html",
            },
            cookies=cookies,
        )
        self.assertEqual(st_missing, 403)

        st_wrong, _, _ = self._run_request(
            "POST",
            "/admin/email-test",
            body={"recipient_email": "target@example.com", "csrf_token": "wrong-token"},
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Accept": "text/html",
            },
            cookies=cookies,
        )
        self.assertEqual(st_wrong, 403)
        mock_smtp_cls.assert_not_called()

    # -------------------------------------------------------------------------
    # 3. Successful Mocked Mailtrap Test Email Send
    # -------------------------------------------------------------------------
    @patch("app.services.email_service.smtplib.SMTP")
    @patch("app.services.email_service.SMTPConfig.from_settings")
    def test_admin_sends_mocked_mailtrap_test_email_successfully(
        self, mock_from_settings, mock_smtp_cls
    ):
        mock_from_settings.return_value = _mailtrap_config()
        mock_server = MagicMock()
        mock_smtp_cls.return_value.__enter__.return_value = mock_server

        admin = self._create_user("Admin User", "admin@example.com", "admin")
        _, cookies, csrf = self._login(admin)

        status_code, _, html = self._run_request(
            "POST",
            "/admin/email-test",
            body={
                "recipient_email": "sandbox-recipient@example.com",
                "csrf_token": csrf,
            },
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Accept": "text/html",
            },
            cookies=cookies,
        )

        self.assertEqual(status_code, 200)
        self.assertIn("Gönderim Başarılı", html)
        self.assertIn("Mailtrap Sandbox", html)
        self.assertIn("Alumni Tracking System - Test Email", html)
        self.assertIn("TEST-", html)
        self.assertIn("UTC", html)

        mock_smtp_cls.assert_called_once_with(
            host="sandbox.smtp.mailtrap.io", port=2525, timeout=10
        )
        mock_server.starttls.assert_called_once()
        mock_server.login.assert_called_once_with(
            "mailtrap_sandbox_user_secret_991",
            "mailtrap_sandbox_pass_secret_772",
        )
        mock_server.send_message.assert_called_once()

        sent_msg = mock_server.send_message.call_args.args[0]
        self.assertEqual(sent_msg["Subject"], "Alumni Tracking System - Test Email")
        self.assertEqual(sent_msg["To"], "sandbox-recipient@example.com")
        self.assertTrue(sent_msg.is_multipart())
        parts = {part.get_content_type(): part.get_content() for part in sent_msg.iter_parts()}
        self.assertIn("text/plain", parts)
        self.assertIn("text/html", parts)
        self.assertIn("TEST-", parts["text/plain"])
        self.assertIn("UTC", parts["text/plain"])
        self.assertIn("TEST-", parts["text/html"])
        self.assertIn("UTC", parts["text/html"])

    # -------------------------------------------------------------------------
    # 4. Missing SMTP Configuration (Safely Skipped)
    # -------------------------------------------------------------------------
    @patch("app.services.email_service.smtplib.SMTP")
    @patch("app.services.email_service.SMTPConfig.from_settings")
    def test_missing_smtp_configuration_skips_cleanly(
        self, mock_from_settings, mock_smtp_cls
    ):
        mock_from_settings.return_value = SMTPConfig(
            host=None,
            port=587,
            from_email=None,
            enabled=True,
            suppress_send=False,
        )
        admin = self._create_user("Admin User", "admin@example.com", "admin")
        _, cookies, csrf = self._login(admin)

        status_code, _, data = self._run_request(
            "POST",
            "/admin/email-test",
            body={"recipient_email": "target@example.com", "csrf_token": csrf},
            headers={"Accept": "application/json", "X-CSRF-Token": csrf},
            cookies=cookies,
        )

        self.assertEqual(status_code, 200)
        self.assertEqual(data["status"], "skipped")
        self.assertTrue(data["delivery_result"]["skipped"])
        self.assertFalse(data["smtp_status"]["configured"])
        mock_smtp_cls.assert_not_called()

    # -------------------------------------------------------------------------
    # 5. SMTP Connection & Authentication Failures
    # -------------------------------------------------------------------------
    @patch("app.services.email_service.smtplib.SMTP")
    @patch("app.services.email_service.SMTPConfig.from_settings")
    def test_smtp_connection_failure_reported_safely(
        self, mock_from_settings, mock_smtp_cls
    ):
        mock_from_settings.return_value = _mailtrap_config()
        mock_smtp_cls.side_effect = smtplib.SMTPConnectError(421, b"Cannot connect to SMTP")

        admin = self._create_user("Admin User", "admin@example.com", "admin")
        _, cookies, csrf = self._login(admin)

        with self.assertLogs("app.services.email", level=logging.ERROR) as log_cm:
            status_code, _, data = self._run_request(
                "POST",
                "/admin/email-test",
                body={"recipient_email": "target@example.com"},
                headers={"Accept": "application/json", "X-CSRF-Token": csrf},
                cookies=cookies,
            )

        self.assertEqual(status_code, 502)
        self.assertEqual(data["status"], "error")
        self.assertEqual(data["delivery_result"]["state"], "failed")
        self.assertIn("SMTPConnectError", data["message"])

        serialized = json.dumps(data) + "\n" + "\n".join(log_cm.output)
        self.assertNotIn("mailtrap_sandbox_pass_secret_772", serialized)
        self.assertNotIn("mailtrap_sandbox_user_secret_991", serialized)

    # -------------------------------------------------------------------------
    # 6. Invalid Recipient Addresses
    # -------------------------------------------------------------------------
    @patch("app.services.email_service.smtplib.SMTP")
    @patch("app.services.email_service.SMTPConfig.from_settings")
    def test_invalid_recipient_rejected_without_sending_or_rate_limiting(
        self, mock_from_settings, mock_smtp_cls
    ):
        mock_from_settings.return_value = _mailtrap_config()
        mock_server = MagicMock()
        mock_smtp_cls.return_value.__enter__.return_value = mock_server

        admin = self._create_user("Admin User", "admin@example.com", "admin")
        _, cookies, csrf = self._login(admin)

        for bad_email in ("", "not-an-email", "missing-domain@", "bad@example.com\r\nBcc:evil@x.com"):
            status_code, _, html = self._run_request(
                "POST",
                "/admin/email-test",
                body={"recipient_email": bad_email, "csrf_token": csrf},
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Accept": "text/html",
                },
                cookies=cookies,
            )
            self.assertEqual(status_code, 400, f"Expected 400 for invalid email {bad_email!r}")
            self.assertIn("geçerli bir alıcı e-posta adresi", html)

        mock_smtp_cls.assert_not_called()

        # Subsequent valid send should STILL succeed because invalid inputs did not consume quota
        st_valid, _, _ = self._run_request(
            "POST",
            "/admin/email-test",
            body={"recipient_email": "valid@example.com", "csrf_token": csrf},
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Accept": "text/html",
            },
            cookies=cookies,
        )
        self.assertEqual(st_valid, 200)
        mock_server.send_message.assert_called_once()

    # -------------------------------------------------------------------------
    # 7. Rate Limiting / Repeated-Send Protection
    # -------------------------------------------------------------------------
    @patch("app.services.email_service.smtplib.SMTP")
    @patch("app.services.email_service.SMTPConfig.from_settings")
    def test_rate_limiting_blocks_repeated_rapid_sends(
        self, mock_from_settings, mock_smtp_cls
    ):
        mock_from_settings.return_value = _mailtrap_config()
        mock_server = MagicMock()
        mock_smtp_cls.return_value.__enter__.return_value = mock_server

        admin = self._create_user("Admin User", "admin@example.com", "admin")
        _, cookies, csrf = self._login(admin)

        # First send succeeds
        st1, _, data1 = self._run_request(
            "POST",
            "/admin/email-test",
            body={"recipient_email": "first@example.com"},
            headers={"Accept": "application/json", "X-CSRF-Token": csrf},
            cookies=cookies,
        )
        self.assertEqual(st1, 200)
        self.assertEqual(data1["status"], "success")

        # Immediate second send is rate-limited (429)
        st2, headers2, data2 = self._run_request(
            "POST",
            "/admin/email-test",
            body={"recipient_email": "second@example.com"},
            headers={"Accept": "application/json", "X-CSRF-Token": csrf},
            cookies=cookies,
        )
        self.assertEqual(st2, 429)
        self.assertIn("retry-after", headers2)
        self.assertEqual(data2["delivery_result"]["state"], "rate_limited")
        self.assertEqual(mock_server.send_message.call_count, 1)

    def test_rate_limiter_rolling_window_cap(self):
        limiter = EmailTestRateLimiter(cooldown_seconds=5, max_per_window=3, window_seconds=60)
        self.assertEqual(limiter.check_and_record("admin-1", now=100.0), (True, 0))
        # Within cooldown -> blocked
        allowed, retry = limiter.check_and_record("admin-1", now=102.0)
        self.assertFalse(allowed)
        self.assertEqual(retry, 3)

        # After cooldown -> allowed up to max_per_window
        self.assertEqual(limiter.check_and_record("admin-1", now=106.0), (True, 0))
        self.assertEqual(limiter.check_and_record("admin-1", now=112.0), (True, 0))

        # 4th attempt within 60s window -> blocked even past 5s cooldown
        allowed_cap, retry_cap = limiter.check_and_record("admin-1", now=120.0)
        self.assertFalse(allowed_cap)
        self.assertGreater(retry_cap, 0)

        # Once oldest timestamp ages out of 60s window -> allowed again
        self.assertEqual(limiter.check_and_record("admin-1", now=161.0), (True, 0))

    # -------------------------------------------------------------------------
    # 8. Secret Masking in Admin Interface (HTML & JSON)
    # -------------------------------------------------------------------------
    @patch("app.services.email_service.smtplib.SMTP")
    @patch("app.services.email_service.SMTPConfig.from_settings")
    def test_secrets_are_never_exposed_in_admin_html_or_json(
        self, mock_from_settings, mock_smtp_cls
    ):
        cfg = _mailtrap_config()
        mock_from_settings.return_value = cfg
        mock_server = MagicMock()
        mock_smtp_cls.return_value.__enter__.return_value = mock_server

        admin = self._create_user("Admin User", "admin@example.com", "admin")
        _, cookies, csrf = self._login(admin)

        _, _, get_html = self._run_request(
            "GET",
            "/admin/email-test",
            headers={"Accept": "text/html"},
            cookies=cookies,
        )
        _, _, get_json = self._run_request(
            "GET",
            "/admin/email-test",
            headers={"Accept": "application/json"},
            cookies=cookies,
        )
        _, _, post_html = self._run_request(
            "POST",
            "/admin/email-test",
            body={"recipient_email": "audit@example.com", "csrf_token": csrf},
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Accept": "text/html",
            },
            cookies=cookies,
        )

        combined = f"{get_html}\n{json.dumps(get_json)}\n{post_html}"
        self.assertNotIn("mailtrap_sandbox_user_secret_991", combined)
        self.assertNotIn("mailtrap_sandbox_pass_secret_772", combined)
        self.assertNotIn(settings.SECRET_KEY, combined)

    # -------------------------------------------------------------------------
    # 9. Form Structure, Immediate Logging & Bounded Non-Blocking Timeout
    # -------------------------------------------------------------------------
    @patch("app.services.email_service.SMTPConfig.from_settings")
    def test_email_test_form_renders_valid_action_method_csrf_and_submit(
        self, mock_from_settings
    ):
        mock_from_settings.return_value = _mailtrap_config()
        admin = self._create_user("Admin User", "admin@example.com", "admin")
        _, cookies, csrf = self._login(admin)

        status_code, _, html = self._run_request(
            "GET",
            "/admin/email-test",
            headers={"Accept": "text/html"},
            cookies=cookies,
        )

        self.assertEqual(status_code, 200)
        self.assertIn('action="/admin/email-test"', html)
        self.assertIn('method="POST"', html)
        self.assertIn(f'name="csrf_token" value="{csrf}"', html)
        self.assertIn('name="recipient_email"', html)
        self.assertIn('type="submit"', html)
        self.assertIn('id="emailTestForm"', html)

    @patch("app.api.admin_routes._get_email_test_overall_timeout", return_value=0.05)
    @patch("app.services.email_service.smtplib.SMTP")
    @patch("app.services.email_service.SMTPConfig.from_settings")
    def test_slow_smtp_is_bounded_by_overall_timeout_and_hints_port_587(
        self, mock_from_settings, mock_smtp_cls, _mock_timeout
    ):
        import time as _time

        mock_from_settings.return_value = _mailtrap_config(port=2525)

        def _slow_connect(*args, **kwargs):
            _time.sleep(0.25)
            raise smtplib.SMTPConnectError(421, b"Timed out")

        mock_smtp_cls.side_effect = _slow_connect

        admin = self._create_user("Admin User", "admin@example.com", "admin")
        _, cookies, csrf = self._login(admin)

        with self.assertLogs("app.api.admin", level=logging.INFO) as log_cm:
            status_code, _, html = self._run_request(
                "POST",
                "/admin/email-test",
                body={"recipient_email": "timeout-test@example.com", "csrf_token": csrf},
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Accept": "text/html",
                },
                cookies=cookies,
            )

        self.assertEqual(status_code, 200)
        self.assertIn("Gönderim Başarısız", html)
        self.assertIn("TimeoutError", html)
        self.assertIn("SMTP_PORT=587", html)

        combined_logs = "\n".join(log_cm.output)
        self.assertIn("POST /admin/email-test received", combined_logs)
        self.assertNotIn(csrf, combined_logs)
        self.assertNotIn("mailtrap_sandbox_pass_secret_772", combined_logs)
        self.assertNotIn("mailtrap_sandbox_user_secret_991", combined_logs)

    @patch("app.services.email_service.smtplib.SMTP")
    @patch("app.services.email_service.SMTPConfig.from_settings")
    def test_post_email_test_does_not_block_async_event_loop(
        self, mock_from_settings, mock_smtp_cls
    ):
        import time as _time

        mock_from_settings.return_value = _mailtrap_config()
        mock_server = MagicMock()

        def _delayed_smtp(*args, **kwargs):
            _time.sleep(0.15)
            cm = MagicMock()
            cm.__enter__.return_value = mock_server
            return cm

        mock_smtp_cls.side_effect = _delayed_smtp

        admin = self._create_user("Admin User", "admin@example.com", "admin")
        _, cookies, csrf = self._login(admin)

        async def _run_concurrent():
            body_bytes = urllib.parse.urlencode(
                {"recipient_email": "concurrent@example.com", "csrf_token": csrf}
            ).encode("utf-8")

            async def _call_asgi(method: str, path: str, body: bytes = b"", headers=None):
                req_headers = {k.lower(): v for k, v in (headers or {}).items()}
                req_headers.setdefault("host", "testserver")
                req_headers["content-length"] = str(len(body))
                scope = {
                    "type": "http",
                    "asgi": {"version": "3.0"},
                    "http_version": "1.1",
                    "method": method,
                    "path": path,
                    "raw_path": path.encode("latin-1"),
                    "query_string": b"",
                    "headers": [
                        (k.encode("latin-1"), v.encode("latin-1"))
                        for k, v in req_headers.items()
                    ],
                }
                sent = False

                async def receive():
                    nonlocal sent
                    if not sent:
                        sent = True
                        return {"type": "http.request", "body": body, "more_body": False}
                    return {"type": "http.request", "body": b"", "more_body": False}

                st = [200]

                async def send(msg):
                    if msg["type"] == "http.response.start":
                        st[0] = msg["status"]

                await app(scope, receive, send)
                return st[0]

            post_task = asyncio.create_task(
                _call_asgi(
                    "POST",
                    "/admin/email-test",
                    body=body_bytes,
                    headers={
                        "Content-Type": "application/x-www-form-urlencoded",
                        "Accept": "text/html",
                        "Cookie": f"{settings.SESSION_COOKIE_NAME}={cookies[settings.SESSION_COOKIE_NAME]}",
                    },
                )
            )
            await asyncio.sleep(0.02)
            t0 = _time.perf_counter()
            health_status = await _call_asgi("GET", "/api/health")
            health_elapsed = _time.perf_counter() - t0
            post_status = await post_task
            return post_status, health_status, health_elapsed

        loop = asyncio.new_event_loop()
        try:
            post_status, health_status, health_elapsed = loop.run_until_complete(_run_concurrent())
        finally:
            loop.close()

        self.assertEqual(post_status, 200)
        self.assertEqual(health_status, 200)
        # /api/health must complete quickly even while SMTP thread sleeps 150ms
        self.assertLess(health_elapsed, 0.12)


if __name__ == "__main__":
    unittest.main()
