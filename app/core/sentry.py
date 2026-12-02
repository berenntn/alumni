"""Optional privacy-first Sentry integration for FastAPI.

Design & Privacy Guarantees:
- Completely optional: disabled (no-op) when `SENTRY_DSN` is unset or empty.
- Never sends default PII (`send_default_pii=False`).
- Strips passwords, session cookies, CSRF tokens, verification/reset tokens,
  Authorization headers, SMTP credentials, SECRET_KEY, user objects, and email
  addresses via a recursive `before_send` scrubbing hook.
- Gracefully tolerates missing SDK or malformed DSN without crashing startup.
"""

import logging
import re
from typing import Any, Dict, Optional
import urllib.parse

from app.core.config import Settings, settings

logger = logging.getLogger("app.core.sentry")

REDACTED = "[Filtered]"

SENSITIVE_KEY_SUBSTRINGS = (
    "password",
    "passwd",
    "pwd",
    "secret",
    "token",
    "csrf",
    "cookie",
    "authorization",
    "session",
    "smtp_pass",
    "smtp_user",
    "smtp_username",
    "smtp_password",
    "credential",
    "api_key",
    "apikey",
    "private_key",
    "dsn",
    "email",
    "mail_pass",
)

SENSITIVE_QUERY_PARAMS = {
    "token",
    "csrf_token",
    "csrf-token",
    "password",
    "new_password",
    "confirm_password",
    "session_id",
    "email",
    "api_key",
    "secret",
}

_EMAIL_RE = re.compile(r"[A-Za-z0-9_.+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9-.]+")
_BEARER_RE = re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._\-+/=]+")
_SECRET_ASSIGN_RE = re.compile(
    r"(?i)(password|passwd|secret_key|smtp_password|smtp_username|session_id|csrf_token|token)=([^&\s;,'\"]+)"
)

_sentry_enabled: bool = False


def _is_sensitive_key(key: Any) -> bool:
    key_str = str(key).strip().lower()
    return any(fragment in key_str for fragment in SENSITIVE_KEY_SUBSTRINGS)


def _scrub_url_or_query(raw: str) -> str:
    """Redacts sensitive query parameter values in URLs or raw query strings."""
    if not raw or not isinstance(raw, str):
        return raw

    if "?" in raw:
        base, query = raw.split("?", 1)
        return f"{base}?{_scrub_query_string(query)}"
    if "=" in raw and ("&" in raw or any(p in raw.lower() for p in SENSITIVE_QUERY_PARAMS)):
        return _scrub_query_string(raw)
    return raw


def _scrub_query_string(query: str) -> str:
    pairs = urllib.parse.parse_qsl(query, keep_blank_values=True)
    if not pairs:
        return _scrub_string(query)
    sanitized = []
    for k, v in pairs:
        if k.lower() in SENSITIVE_QUERY_PARAMS or _is_sensitive_key(k):
            sanitized.append((k, REDACTED))
        else:
            sanitized.append((k, _scrub_string(v)))
    return urllib.parse.urlencode(sanitized)


def _scrub_string(value: str) -> str:
    """Redacts inline credentials, Bearer tokens, query secrets, and email addresses."""
    result = value
    # Redact known runtime secrets if they appear verbatim
    for runtime_secret in (
        settings.SECRET_KEY,
        settings.SMTP_PASSWORD,
        settings.SMTP_USERNAME,
        settings.SENTRY_DSN,
    ):
        if runtime_secret and len(runtime_secret) >= 4 and runtime_secret in result:
            result = result.replace(runtime_secret, REDACTED)

    result = _BEARER_RE.sub(rf"\1 {REDACTED}", result)
    result = _SECRET_ASSIGN_RE.sub(rf"\1={REDACTED}", result)
    result = _EMAIL_RE.sub(REDACTED, result)
    return result


def scrub_sensitive_data(value: Any, _depth: int = 0) -> Any:
    """Recursively scrubs sensitive keys and inline secrets from Sentry payloads."""
    if _depth > 10:
        return REDACTED

    if isinstance(value, dict):
        cleaned: Dict[Any, Any] = {}
        for k, v in value.items():
            if _is_sensitive_key(k):
                cleaned[k] = REDACTED
            elif str(k).lower() in ("url", "query_string", "referer", "referrer") and isinstance(v, str):
                cleaned[k] = _scrub_string(_scrub_url_or_query(v))
            else:
                cleaned[k] = scrub_sensitive_data(v, _depth + 1)
        return cleaned

    if isinstance(value, list):
        return [scrub_sensitive_data(item, _depth + 1) for item in value]

    if isinstance(value, tuple):
        return tuple(scrub_sensitive_data(item, _depth + 1) for item in value)

    if isinstance(value, str):
        return _scrub_string(_scrub_url_or_query(value))

    return value


def sentry_before_send(
    event: Dict[str, Any],
    hint: Optional[Dict[str, Any]] = None,
) -> Optional[Dict[str, Any]]:
    """Sentry `before_send` hook enforcing strict PII and credential redaction."""
    if not isinstance(event, dict):
        return event

    # 1. Strip user PII completely (IP, email, username, id)
    event.pop("user", None)

    # 2. Scrub HTTP request payload, headers, cookies, query strings, and env
    request_data = event.get("request")
    if isinstance(request_data, dict):
        request_data.pop("cookies", None)
        if "headers" in request_data:
            request_data["headers"] = scrub_sensitive_data(request_data["headers"])
        if "data" in request_data:
            request_data["data"] = scrub_sensitive_data(request_data["data"])
        if "env" in request_data:
            request_data["env"] = scrub_sensitive_data(request_data["env"])
        if isinstance(request_data.get("query_string"), str):
            request_data["query_string"] = _scrub_string(
                _scrub_query_string(request_data["query_string"])
            )
        if isinstance(request_data.get("url"), str):
            request_data["url"] = _scrub_string(_scrub_url_or_query(request_data["url"]))

    # 3. Scrub extra, contexts, tags, and breadcrumbs
    for section in ("extra", "contexts", "tags", "breadcrumbs"):
        if section in event:
            event[section] = scrub_sensitive_data(event[section])

    # 4. Scrub stacktrace local frame variables & exception messages
    exception_section = event.get("exception")
    if isinstance(exception_section, dict) and isinstance(exception_section.get("values"), list):
        for exc_val in exception_section["values"]:
            if not isinstance(exc_val, dict):
                continue
            if isinstance(exc_val.get("value"), str):
                exc_val["value"] = _scrub_string(exc_val["value"])
            stacktrace = exc_val.get("stacktrace")
            if isinstance(stacktrace, dict) and isinstance(stacktrace.get("frames"), list):
                for frame in stacktrace["frames"]:
                    if isinstance(frame, dict) and isinstance(frame.get("vars"), dict):
                        frame["vars"] = scrub_sensitive_data(frame["vars"])

    # 5. Scrub top-level message/logentry if present
    if isinstance(event.get("message"), str):
        event["message"] = _scrub_string(event["message"])
    if isinstance(event.get("logentry"), dict):
        event["logentry"] = scrub_sensitive_data(event["logentry"])

    return event


def init_sentry(
    app_settings: Settings = settings,
    *,
    force: bool = False,
) -> bool:
    """Initializes Sentry SDK for FastAPI when SENTRY_DSN is configured.

    Returns:
        True if Sentry was initialized, False if disabled or unavailable.
    """
    global _sentry_enabled

    dsn = (app_settings.SENTRY_DSN or "").strip()
    if not dsn:
        _sentry_enabled = False
        return False

    if app_settings.is_testing and not force:
        _sentry_enabled = False
        return False

    try:
        import sentry_sdk
        from sentry_sdk.integrations.fastapi import FastApiIntegration
        from sentry_sdk.integrations.starlette import StarletteIntegration
    except ImportError:
        logger.warning(
            "SENTRY_DSN is configured, but 'sentry-sdk' is not installed. Skipping Sentry initialization."
        )
        _sentry_enabled = False
        return False

    environment = app_settings.SENTRY_ENVIRONMENT or app_settings.APP_ENV
    release = app_settings.SENTRY_RELEASE or f"alumni-tracking-system@{app_settings.APP_VERSION}"

    try:
        sentry_sdk.init(
            dsn=dsn,
            environment=environment,
            release=release,
            traces_sample_rate=app_settings.SENTRY_TRACES_SAMPLE_RATE,
            send_default_pii=False,
            before_send=sentry_before_send,
            integrations=[
                StarletteIntegration(),
                FastApiIntegration(),
            ],
        )
        _sentry_enabled = True
        logger.info(
            "Sentry error monitoring initialized (environment=%s, send_default_pii=False).",
            environment,
        )
        return True
    except Exception as exc:
        _sentry_enabled = False
        logger.warning(
            "Failed to initialize Sentry (%s); application will continue without Sentry.",
            exc.__class__.__name__,
        )
        return False


def is_sentry_enabled() -> bool:
    """Returns True if Sentry was successfully initialized."""
    return _sentry_enabled


def capture_exception_safely(exc: Exception) -> None:
    """Forwards an unhandled exception to Sentry if enabled (never raises)."""
    if not _sentry_enabled:
        return
    try:
        import sentry_sdk

        sentry_sdk.capture_exception(exc)
    except Exception:
        pass


__all__ = [
    "REDACTED",
    "capture_exception_safely",
    "init_sentry",
    "is_sentry_enabled",
    "scrub_sensitive_data",
    "sentry_before_send",
]
