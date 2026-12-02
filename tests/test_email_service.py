"""Unit tests for the reusable outbound EmailService and registration mail integration.

All SMTP connections are strictly mocked; no real network calls or emails are ever sent.
"""

import logging
import smtplib
import unittest
from unittest.mock import MagicMock, patch

from app.core.config import Settings
from app.core.database import get_db_session
from app.models.user_db import UserDB
from app.services.email_service import (
    EmailDeliveryError,
    EmailResult,
    EmailService,
    SMTPConfig,
)
from app.services.registration_service import RegistrationService
from app.services.user_service import clear_users


def _make_config(**overrides) -> SMTPConfig:
    """Returns a valid test SMTPConfig with real delivery enabled against mocked SMTP."""
    base = dict(
        host="smtp.test.local",
        port=587,
        username="mailer@test.local",
        password="super-secret-smtp-password-123",
        from_email="noreply@istanbul.edu.tr",
        from_name="İstanbul Üniversitesi Mezun Takip Sistemi",
        use_tls=True,
        use_ssl=False,
        timeout=5,
        enabled=True,
        suppress_send=False,
    )
    base.update(overrides)
    return SMTPConfig(**base)


class TestEmailServiceDelivery(unittest.TestCase):
    """Tests for successful plain-text, HTML, multipart, TLS/SSL, and templated emails."""

    @patch("app.services.email_service.smtplib.SMTP")
    def test_send_plain_text_email_with_starttls_and_auth(self, mock_smtp_cls):
        mock_server = MagicMock()
        mock_smtp_cls.return_value.__enter__.return_value = mock_server

        service = EmailService(config=_make_config())
        result = service.deliver(
            to_email="alumnus@example.com",
            subject="Mezunlar Buluşması",
            text_body="Merhaba, etkinliğimize davetlisiniz.",
        )

        self.assertTrue(result.success)
        self.assertFalse(result.skipped)
        self.assertIsNone(result.error)
        self.assertEqual(result.recipient, "alumnus@example.com")
        self.assertEqual(result.subject, "Mezunlar Buluşması")

        mock_smtp_cls.assert_called_once_with(
            host="smtp.test.local", port=587, timeout=5
        )
        self.assertEqual(mock_server.ehlo.call_count, 2)
        mock_server.starttls.assert_called_once()
        mock_server.login.assert_called_once_with(
            "mailer@test.local", "super-secret-smtp-password-123"
        )
        mock_server.send_message.assert_called_once()

        sent_msg = mock_server.send_message.call_args.args[0]
        kwargs = mock_server.send_message.call_args.kwargs
        self.assertEqual(kwargs["from_addr"], "noreply@istanbul.edu.tr")
        self.assertEqual(kwargs["to_addrs"], ["alumnus@example.com"])
        self.assertEqual(sent_msg["To"], "alumnus@example.com")
        self.assertEqual(sent_msg["Subject"], "Mezunlar Buluşması")
        self.assertEqual(sent_msg.get_content_type(), "text/plain")
        self.assertIn("etkinliğimize davetlisiniz", sent_msg.get_content())

    @patch("app.services.email_service.smtplib.SMTP")
    def test_send_html_only_email(self, mock_smtp_cls):
        mock_server = MagicMock()
        mock_smtp_cls.return_value.__enter__.return_value = mock_server

        service = EmailService(config=_make_config())
        result = service.deliver(
            to_email="alumnus@example.com",
            subject="HTML Duyuru",
            html_body="<h1>Merhaba Mezun</h1><p>Yeni ilanlar yayında.</p>",
        )

        self.assertTrue(result.success)
        sent_msg = mock_server.send_message.call_args.args[0]
        self.assertEqual(sent_msg.get_content_type(), "text/html")
        self.assertIn("<h1>Merhaba Mezun</h1>", sent_msg.get_content())

    @patch("app.services.email_service.smtplib.SMTP")
    def test_send_multipart_plain_and_html_email(self, mock_smtp_cls):
        mock_server = MagicMock()
        mock_smtp_cls.return_value.__enter__.return_value = mock_server

        service = EmailService(config=_make_config())
        result = service.deliver(
            to_email="alumnus@example.com",
            subject="Multipart Test",
            text_body="Düz metin içerik",
            html_body="<p><strong>HTML</strong> içerik</p>",
        )

        self.assertTrue(result.success)
        sent_msg = mock_server.send_message.call_args.args[0]
        self.assertTrue(sent_msg.is_multipart())
        self.assertEqual(sent_msg.get_content_type(), "multipart/alternative")
        parts = {part.get_content_type(): part.get_content() for part in sent_msg.iter_parts()}
        self.assertIn("text/plain", parts)
        self.assertIn("text/html", parts)
        self.assertIn("Düz metin içerik", parts["text/plain"])
        self.assertIn("<strong>HTML</strong>", parts["text/html"])

    @patch("app.services.email_service.smtplib.SMTP_SSL")
    @patch("app.services.email_service.smtplib.SMTP")
    def test_send_email_with_implicit_ssl(self, mock_smtp_cls, mock_smtp_ssl_cls):
        mock_server = MagicMock()
        mock_smtp_ssl_cls.return_value.__enter__.return_value = mock_server

        service = EmailService(config=_make_config(port=465, use_tls=False, use_ssl=True))
        result = service.deliver(
            to_email="alumnus@example.com",
            subject="SSL Test",
            text_body="Güvenli SSL gönderim",
        )

        self.assertTrue(result.success)
        mock_smtp_cls.assert_not_called()
        mock_smtp_ssl_cls.assert_called_once()
        mock_server.starttls.assert_not_called()
        mock_server.login.assert_called_once()
        mock_server.send_message.assert_called_once()

    @patch("app.services.email_service.smtplib.SMTP")
    def test_send_email_without_tls_and_without_auth(self, mock_smtp_cls):
        mock_server = MagicMock()
        mock_smtp_cls.return_value.__enter__.return_value = mock_server

        service = EmailService(
            config=_make_config(
                port=1025,
                username=None,
                password=None,
                use_tls=False,
                use_ssl=False,
            )
        )
        result = service.deliver(
            to_email="dev@example.com",
            subject="Local MailHog Test",
            text_body="Local relay message",
        )

        self.assertTrue(result.success)
        mock_server.starttls.assert_not_called()
        mock_server.login.assert_not_called()
        mock_server.send_message.assert_called_once()

    @patch("app.services.email_service.smtplib.SMTP")
    def test_multiple_recipients_cc_bcc_and_reply_to(self, mock_smtp_cls):
        mock_server = MagicMock()
        mock_smtp_cls.return_value.__enter__.return_value = mock_server

        service = EmailService(config=_make_config())
        result = service.deliver(
            to_email=["one@example.com", "two@example.com"],
            cc="cc@example.com",
            bcc=["secret1@example.com", "secret2@example.com"],
            reply_to="support@istanbul.edu.tr",
            subject="Toplu Bilgilendirme",
            text_body="Merhaba",
        )

        self.assertTrue(result.success)
        sent_msg = mock_server.send_message.call_args.args[0]
        to_addrs = mock_server.send_message.call_args.kwargs["to_addrs"]

        self.assertEqual(sent_msg["To"], "one@example.com, two@example.com")
        self.assertEqual(sent_msg["Cc"], "cc@example.com")
        self.assertEqual(sent_msg["Reply-To"], "support@istanbul.edu.tr")
        # BCC addresses must NEVER appear in message headers
        self.assertIsNone(sent_msg["Bcc"])
        self.assertEqual(
            to_addrs,
            [
                "one@example.com",
                "two@example.com",
                "cc@example.com",
                "secret1@example.com",
                "secret2@example.com",
            ],
        )


class TestEmailTemplates(unittest.TestCase):
    """Tests for Jinja2 email template rendering and autoescaping."""

    @patch("app.services.email_service.smtplib.SMTP")
    def test_send_welcome_email_renders_html_and_text_templates(self, mock_smtp_cls):
        mock_server = MagicMock()
        mock_smtp_cls.return_value.__enter__.return_value = mock_server

        result = EmailService.send_welcome_email(
            user={
                "name": "Ayşe Yılmaz",
                "email": "ayse@example.com",
                "department": "Bilgisayar Mühendisliği",
                "graduation_year": 2024,
            },
            login_url="https://alumni.istanbul.edu.tr/login",
            config=_make_config(),
        )

        self.assertTrue(result.success)
        sent_msg = mock_server.send_message.call_args.args[0]
        self.assertTrue(sent_msg.is_multipart())
        parts = {part.get_content_type(): part.get_content() for part in sent_msg.iter_parts()}

        self.assertIn("Ayşe Yılmaz", parts["text/plain"])
        self.assertIn("Bilgisayar Mühendisliği", parts["text/plain"])
        self.assertIn("2024", parts["text/plain"])
        self.assertIn("https://alumni.istanbul.edu.tr/login", parts["text/plain"])

        self.assertIn("Ayşe Yılmaz", parts["text/html"])
        self.assertIn("Bilgisayar Mühendisliği", parts["text/html"])
        self.assertIn("#0f2744", parts["text/html"])

    @patch("app.services.email_service.smtplib.SMTP")
    def test_send_notification_email_escapes_html_in_html_template(self, mock_smtp_cls):
        mock_server = MagicMock()
        mock_smtp_cls.return_value.__enter__.return_value = mock_server

        result = EmailService.send_notification_email(
            to_email="student@example.com",
            subject="Yeni Duyuru",
            title="Kariyer Günü <script>alert(1)</script>",
            message="Etkinlik detayları portalda yayınlandı.",
            recipient_name="<b>Ali</b>",
            action_url="https://alumni.istanbul.edu.tr/announcements",
            action_text="Duyuruyu Gör",
            config=_make_config(),
        )

        self.assertTrue(result.success)
        sent_msg = mock_server.send_message.call_args.args[0]
        parts = {part.get_content_type(): part.get_content() for part in sent_msg.iter_parts()}

        self.assertNotIn("<script>alert(1)</script>", parts["text/html"])
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", parts["text/html"])
        self.assertIn("&lt;b&gt;Ali&lt;/b&gt;", parts["text/html"])
        self.assertIn("Duyuruyu Gör", parts["text/html"])

    def test_missing_template_handled_gracefully(self):
        service = EmailService(config=_make_config())
        result = service.deliver_template(
            to_email="user@example.com",
            subject="Test",
            html_template="emails/does_not_exist.html",
        )
        self.assertFalse(result.success)
        self.assertFalse(result.skipped)
        self.assertIn("Failed to render email template", result.error or "")


class TestEmailMissingConfigAndSuppression(unittest.TestCase):
    """Tests ensuring app operates cleanly without SMTP config and suppresses real sends in tests."""

    @patch("app.services.email_service.smtplib.SMTP")
    def test_missing_smtp_host_skips_gracefully(self, mock_smtp_cls):
        service = EmailService(config=_make_config(host=None))
        self.assertFalse(service.is_configured())

        result = service.deliver(
            to_email="user@example.com",
            subject="Test",
            text_body="Body",
        )

        self.assertFalse(result.success)
        self.assertTrue(result.skipped)
        self.assertIn("incomplete", (result.error or "").lower())
        mock_smtp_cls.assert_not_called()

    @patch("app.services.email_service.smtplib.SMTP")
    def test_missing_from_email_skips_gracefully(self, mock_smtp_cls):
        service = EmailService(config=_make_config(from_email=None))
        self.assertFalse(service.is_configured())

        result = service.deliver(
            to_email="user@example.com",
            subject="Test",
            text_body="Body",
        )

        self.assertFalse(result.success)
        self.assertTrue(result.skipped)
        mock_smtp_cls.assert_not_called()

    @patch("app.services.email_service.smtplib.SMTP")
    def test_mail_disabled_skips_gracefully(self, mock_smtp_cls):
        service = EmailService(config=_make_config(enabled=False))
        self.assertFalse(service.is_configured())

        result = service.deliver(
            to_email="user@example.com",
            subject="Test",
            text_body="Body",
        )

        self.assertFalse(result.success)
        self.assertTrue(result.skipped)
        self.assertIn("disabled", (result.error or "").lower())
        mock_smtp_cls.assert_not_called()

    @patch("app.services.email_service.smtplib.SMTP")
    def test_default_settings_suppress_real_emails_in_unittest(self, mock_smtp_cls):
        configured_settings = Settings(
            _env_file=None,
            APP_ENV="test",
            SMTP_HOST="smtp.real.example.com",
            SMTP_FROM_EMAIL="noreply@example.com",
            MAIL_ENABLED=True,
        )
        cfg = SMTPConfig.from_settings(configured_settings)
        self.assertTrue(cfg.suppress_send)

        service = EmailService(config=cfg)
        result = service.deliver(
            to_email="realuser@example.com",
            subject="Should not send",
            text_body="Test body",
        )

        self.assertFalse(result.success)
        self.assertTrue(result.skipped)
        mock_smtp_cls.assert_not_called()


class TestEmailErrorsAndSecurity(unittest.TestCase):
    """Tests for SMTP error handling, secret redaction, and payload validation."""

    def test_smtp_config_repr_masks_password(self):
        cfg = _make_config(password="TopSecretPassword!99")
        rendered = repr(cfg)
        self.assertNotIn("TopSecretPassword!99", rendered)
        self.assertIn("password='***'", rendered)

    @patch("app.services.email_service.smtplib.SMTP")
    def test_smtp_auth_error_handled_gracefully_without_leaking_password(self, mock_smtp_cls):
        mock_server = MagicMock()
        mock_server.login.side_effect = smtplib.SMTPAuthenticationError(
            535, b"5.7.8 Username and Password not accepted"
        )
        mock_smtp_cls.return_value.__enter__.return_value = mock_server

        secret_pw = "UltraSecretPassword#2026"
        service = EmailService(config=_make_config(password=secret_pw))

        with self.assertLogs("app.services.email", level=logging.ERROR) as log_cm:
            result = service.deliver(
                to_email="alumnus@example.com",
                subject="Auth Error Test",
                text_body="Hello",
            )

        self.assertFalse(result.success)
        self.assertFalse(result.skipped)
        self.assertIn("authentication failed", (result.error or "").lower())
        joined_logs = "\n".join(log_cm.output)
        self.assertNotIn(secret_pw, joined_logs)
        self.assertNotIn(secret_pw, result.error or "")

    @patch("app.services.email_service.smtplib.SMTP")
    def test_smtp_connection_failure_handled_gracefully(self, mock_smtp_cls):
        mock_smtp_cls.side_effect = smtplib.SMTPConnectError(421, b"Service unavailable")

        service = EmailService(config=_make_config())
        with self.assertLogs("app.services.email", level=logging.ERROR):
            result = service.deliver(
                to_email="alumnus@example.com",
                subject="Connect Error Test",
                text_body="Hello",
            )

        self.assertFalse(result.success)
        self.assertFalse(result.skipped)
        self.assertIn("SMTPConnectError", result.error or "")

    @patch("app.services.email_service.smtplib.SMTP")
    def test_smtp_recipients_refused_handled_gracefully(self, mock_smtp_cls):
        mock_server = MagicMock()
        mock_server.send_message.side_effect = smtplib.SMTPRecipientsRefused(
            {"bad@example.com": (550, b"User unknown")}
        )
        mock_smtp_cls.return_value.__enter__.return_value = mock_server

        service = EmailService(config=_make_config())
        with self.assertLogs("app.services.email", level=logging.ERROR):
            result = service.deliver(
                to_email="bad@example.com",
                subject="Refused Test",
                text_body="Hello",
            )

        self.assertFalse(result.success)
        self.assertFalse(result.skipped)
        self.assertIn("refused", (result.error or "").lower())

    @patch("app.services.email_service.smtplib.SMTP")
    def test_smtp_timeout_raises_when_raise_on_error_is_true(self, mock_smtp_cls):
        mock_smtp_cls.side_effect = TimeoutError("timed out")

        service = EmailService(config=_make_config())
        with self.assertRaises(EmailDeliveryError):
            service.deliver(
                to_email="alumnus@example.com",
                subject="Timeout Test",
                text_body="Hello",
                raise_on_error=True,
            )

    @patch("app.services.email_service.smtplib.SMTP")
    def test_invalid_inputs_rejected_without_opening_smtp(self, mock_smtp_cls):
        service = EmailService(config=_make_config())

        res_bad_email = service.deliver(
            to_email="not-an-email",
            subject="Valid Subject",
            text_body="Body",
        )
        self.assertFalse(res_bad_email.success)

        res_header_injection = service.deliver(
            to_email="valid@example.com",
            subject="Subject\r\nBcc: attacker@evil.com",
            text_body="Body",
        )
        self.assertFalse(res_header_injection.success)

        res_no_body = service.deliver(
            to_email="valid@example.com",
            subject="No Body",
        )
        self.assertFalse(res_no_body.success)

        mock_smtp_cls.assert_not_called()


class TestRegistrationEmailIntegration(unittest.TestCase):
    """Tests verifying non-blocking registration verification email behavior."""

    def setUp(self):
        clear_users()
        with get_db_session() as db:
            db.query(UserDB).delete()

    def tearDown(self):
        clear_users()
        with get_db_session() as db:
            db.query(UserDB).delete()

    @patch("app.services.email_verification_service.EmailService.send_verification_email")
    def test_registration_triggers_verification_email(self, mock_send_verification):
        mock_send_verification.return_value = EmailResult(
            success=True,
            skipped=False,
            recipient="new.alumnus@example.com",
            subject="E-posta Adresinizi Doğrulayın",
        )

        user = RegistrationService.register_user(
            name="Zeynep Kaya",
            email="new.alumnus@example.com",
            department="Endüstri Mühendisliği",
            graduation_year=2023,
            password="StrongPassword1!",
            confirm_password="StrongPassword1!",
        )

        self.assertEqual(user["email"], "new.alumnus@example.com")
        self.assertEqual(user["role"], "alumnus")
        self.assertFalse(user["is_verified"])
        mock_send_verification.assert_called_once()
        called_user = mock_send_verification.call_args.kwargs["user"]
        verification_url = mock_send_verification.call_args.kwargs["verification_url"]
        self.assertEqual(called_user["email"], "new.alumnus@example.com")
        self.assertIn("/verify-email?token=", verification_url)
        self.assertNotIn("password", called_user)
        self.assertNotIn("hashed_password", called_user)

    @patch("app.services.email_verification_service.EmailService.send_verification_email")
    def test_registration_still_succeeds_if_verification_email_raises(self, mock_send_verification):
        mock_send_verification.side_effect = RuntimeError("SMTP transport crashed")

        with self.assertLogs("app.services.registration", level=logging.ERROR):
            user = RegistrationService.register_user(
                name="Mehmet Demir",
                email="mehmet.demir@example.com",
                department="İşletme",
                graduation_year=2021,
                password="StrongPassword1!",
                confirm_password="StrongPassword1!",
            )

        self.assertEqual(user["email"], "mehmet.demir@example.com")
        self.assertEqual(user["role"], "alumnus")
        self.assertFalse(user["is_verified"])


if __name__ == "__main__":
    unittest.main()
