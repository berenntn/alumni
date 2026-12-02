"""Unit tests for Stage 3 — Optional Privacy-First Sentry Integration.

Covers:
- Disabled by default when SENTRY_DSN is unset/empty (never calls sentry_sdk.init)
- Suppressed in test mode unless explicitly forced
- Initialization passes send_default_pii=False, FastApiIntegration, StarletteIntegration, and before_send
- Strict before_send scrubbing: strips user PII, cookies, Authorization headers, passwords,
  CSRF tokens, session tokens, query-string verification/reset tokens, SMTP credentials,
  SECRET_KEY, email addresses, and local frame variables
- Graceful handling of malformed Sentry config values
"""

import json
import unittest
from unittest.mock import patch

import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.starlette import StarletteIntegration

from app.core.config import Settings, settings
from app.core.sentry import (
    REDACTED,
    capture_exception_safely,
    init_sentry,
    is_sentry_enabled,
    sentry_before_send,
)


class TestSentryIntegration(unittest.TestCase):
    """Tests for optional Sentry initialization and strict PII/secret scrubbing."""

    def tearDown(self):
        # Ensure module global state is reset to disabled after every test
        init_sentry(Settings(_env_file=None, SENTRY_DSN=None))

    def test_sentry_disabled_when_dsn_unset_or_blank(self):
        with patch.object(sentry_sdk, "init") as mock_init:
            cfg_none = Settings(_env_file=None, SENTRY_DSN=None, APP_ENV="production", SECRET_KEY="x" * 40)
            self.assertFalse(init_sentry(cfg_none, force=True))
            self.assertFalse(is_sentry_enabled())

            cfg_blank = Settings(_env_file=None, SENTRY_DSN="   ", APP_ENV="production", SECRET_KEY="x" * 40)
            self.assertFalse(init_sentry(cfg_blank, force=True))
            self.assertFalse(is_sentry_enabled())
            mock_init.assert_not_called()

    def test_sentry_suppressed_by_default_in_test_environment(self):
        with patch.object(sentry_sdk, "init") as mock_init:
            cfg_test = Settings(
                _env_file=None,
                APP_ENV="test",
                SENTRY_DSN="https://public@o0.ingest.sentry.io/0",
            )
            self.assertFalse(init_sentry(cfg_test))
            self.assertFalse(is_sentry_enabled())
            mock_init.assert_not_called()

    def test_sentry_initializes_with_send_default_pii_false_and_fastapi_integrations(self):
        with patch.object(sentry_sdk, "init") as mock_init:
            cfg = Settings(
                _env_file=None,
                APP_ENV="staging",
                SENTRY_DSN="https://public@o0.ingest.sentry.io/123456",
                SENTRY_ENVIRONMENT="staging",
                SENTRY_TRACES_SAMPLE_RATE=0.25,
                SENTRY_RELEASE="alumni-tracking-system@1.2.3",
            )
            initialized = init_sentry(cfg, force=True)

            self.assertTrue(initialized)
            self.assertTrue(is_sentry_enabled())
            mock_init.assert_called_once()

            kwargs = mock_init.call_args.kwargs
            self.assertEqual(kwargs["dsn"], "https://public@o0.ingest.sentry.io/123456")
            self.assertEqual(kwargs["environment"], "staging")
            self.assertEqual(kwargs["release"], "alumni-tracking-system@1.2.3")
            self.assertEqual(kwargs["traces_sample_rate"], 0.25)
            self.assertFalse(kwargs["send_default_pii"])
            self.assertIs(kwargs["before_send"], sentry_before_send)

            integration_types = {type(i) for i in kwargs["integrations"]}
            self.assertIn(FastApiIntegration, integration_types)
            self.assertIn(StarletteIntegration, integration_types)

    def test_invalid_traces_sample_rate_falls_back_safely(self):
        cfg = Settings(_env_file=None, SENTRY_TRACES_SAMPLE_RATE="not-a-float")
        self.assertEqual(cfg.SENTRY_TRACES_SAMPLE_RATE, 0.0)

        cfg_oob = Settings(_env_file=None, SENTRY_TRACES_SAMPLE_RATE="5.0")
        self.assertEqual(cfg_oob.SENTRY_TRACES_SAMPLE_RATE, 0.0)

    def test_before_send_scrubs_passwords_tokens_cookies_smtp_credentials_and_pii(self):
        secret_session = "raw_session_id_999888777.sig123"
        secret_csrf = "csrf_nonce.1700000000.hmacsig"
        secret_reset_token = "reset_token_secret_abc123xyz789"
        secret_password = "MyUltraSecretPassword!99"
        secret_smtp_pw = "mailtrap_live_smtp_pass_888"
        secret_smtp_user = "mailtrap_live_smtp_user_777"
        user_email = "sensitive.alumnus@istanbul.edu.tr"

        raw_event = {
            "user": {
                "id": "42",
                "email": user_email,
                "ip_address": "203.0.113.10",
                "username": "sensitive_user",
            },
            "request": {
                "url": f"http://localhost:8000/reset-password?token={secret_reset_token}&next=/login",
                "query_string": f"token={secret_reset_token}&email={user_email}",
                "cookies": {"session_id": secret_session},
                "headers": {
                    "Authorization": f"Bearer {secret_session}",
                    "Cookie": f"session_id={secret_session}",
                    "X-CSRF-Token": secret_csrf,
                    "User-Agent": "Mozilla/5.0",
                },
                "data": {
                    "email": user_email,
                    "password": secret_password,
                    "new_password": secret_password,
                    "confirm_password": secret_password,
                    "csrf_token": secret_csrf,
                    "safe_field": "kept_value",
                },
            },
            "extra": {
                "smtp_password": secret_smtp_pw,
                "smtp_username": secret_smtp_user,
                "secret_key": settings.SECRET_KEY,
                "note": f"Failed for {user_email} with Authorization: Bearer {secret_session}",
            },
            "breadcrumbs": {
                "values": [
                    {
                        "message": f"GET /verify-email?token={secret_reset_token}",
                        "data": {"password": secret_password},
                    }
                ]
            },
            "exception": {
                "values": [
                    {
                        "type": "RuntimeError",
                        "value": f"Crash with secret={settings.SECRET_KEY} for {user_email}",
                        "stacktrace": {
                            "frames": [
                                {
                                    "filename": "app/services/email_service.py",
                                    "vars": {
                                        "password": secret_password,
                                        "smtp_password": secret_smtp_pw,
                                        "smtp_username": secret_smtp_user,
                                        "session_token": secret_session,
                                        "safe_count": 3,
                                    },
                                }
                            ]
                        },
                    }
                ]
            },
        }

        cleaned = sentry_before_send(raw_event, hint={})
        self.assertIsNotNone(cleaned)
        self.assertNotIn("user", cleaned)
        self.assertNotIn("cookies", cleaned["request"])
        self.assertEqual(cleaned["request"]["data"]["safe_field"], "kept_value")
        self.assertEqual(cleaned["request"]["headers"]["User-Agent"], "Mozilla/5.0")
        self.assertEqual(cleaned["request"]["data"]["password"], REDACTED)
        self.assertEqual(cleaned["request"]["headers"]["X-CSRF-Token"], REDACTED)
        self.assertEqual(cleaned["exception"]["values"][0]["stacktrace"]["frames"][0]["vars"]["safe_count"], 3)

        serialized = json.dumps(cleaned)
        for forbidden in (
            secret_session,
            secret_csrf,
            secret_reset_token,
            secret_password,
            secret_smtp_pw,
            secret_smtp_user,
            user_email,
            settings.SECRET_KEY,
        ):
            self.assertNotIn(forbidden, serialized, f"Sensitive value leaked into Sentry payload: {forbidden}")

    def test_capture_exception_safely_only_captures_when_enabled(self):
        with patch.object(sentry_sdk, "capture_exception") as mock_capture:
            # Disabled -> no-op
            init_sentry(Settings(_env_file=None, SENTRY_DSN=None))
            capture_exception_safely(RuntimeError("test"))
            mock_capture.assert_not_called()

            # Enabled -> forwards exception
            with patch.object(sentry_sdk, "init"):
                init_sentry(
                    Settings(_env_file=None, SENTRY_DSN="https://public@o0.ingest.sentry.io/1"),
                    force=True,
                )
            err = RuntimeError("boom")
            capture_exception_safely(err)
            mock_capture.assert_called_once_with(err)


if __name__ == "__main__":
    unittest.main()
