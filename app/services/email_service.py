"""Reusable outbound mailing service for the Alumni Tracking System.

Provides SMTP-based plain-text, HTML, multipart, and Jinja2-templated email delivery
using Python's standard library (`smtplib`, `email.message.EmailMessage`, `ssl`) and
the project's existing Jinja2 template engine without introducing external dependencies.

Design principles:
- All SMTP settings are read from environment variables via `app.core.config.settings`.
- Credentials are never hardcoded or written to logs.
- Missing or disabled SMTP configuration is handled gracefully (skipped without error)
  so development and test environments run cleanly without an SMTP server.
- Real emails are automatically suppressed when using default settings in test environments.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import formataddr
import logging
import math
from pathlib import Path
import re
import secrets
import smtplib
import ssl
import threading
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

from jinja2 import Environment, FileSystemLoader, TemplateError, select_autoescape

from app.core.config import Settings, settings

logger = logging.getLogger("app.services.email")

BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = BASE_DIR / "templates"

EMAIL_PATTERN = re.compile(r"^[^@\s\r\n]+@[^@\s\r\n]+\.[^@\s\r\n]+$")
MAX_EMAIL_LENGTH = 254


class EmailDeliveryError(Exception):
    """Raised when email delivery fails and the caller explicitly sets raise_on_error=True."""


@dataclass(frozen=True)
class SMTPConfig:
    """Immutable SMTP transport configuration with secret-safe representation."""

    host: Optional[str] = None
    port: Optional[int] = 587
    username: Optional[str] = None
    password: Optional[str] = field(default=None, repr=False)
    from_email: Optional[str] = None
    from_name: str = "İstanbul Üniversitesi Mezun Takip Sistemi"
    use_tls: bool = True
    use_ssl: bool = False
    timeout: int = 10
    enabled: bool = True
    suppress_send: bool = False

    def __repr__(self) -> str:
        masked_pw = "***" if self.password else None
        return (
            f"SMTPConfig(host={self.host!r}, port={self.port!r}, "
            f"username={self.username!r}, password={masked_pw!r}, "
            f"from_email={self.from_email!r}, from_name={self.from_name!r}, "
            f"use_tls={self.use_tls!r}, use_ssl={self.use_ssl!r}, "
            f"timeout={self.timeout!r}, enabled={self.enabled!r}, "
            f"suppress_send={self.suppress_send!r})"
        )

    @property
    def has_valid_port(self) -> bool:
        """Returns True if port is an integer within valid TCP port range (1-65535)."""
        return isinstance(self.port, int) and not isinstance(self.port, bool) and 1 <= self.port <= 65535

    @property
    def is_configured(self) -> bool:
        """Returns True if mailing is enabled and required host/port/sender settings are valid."""
        from_email = (self.from_email or "").strip()
        return bool(
            self.enabled
            and (self.host or "").strip()
            and self.has_valid_port
            and _validate_email_address(from_email)
        )

    @property
    def is_mailtrap_sandbox(self) -> bool:
        """Returns True when configured host points to Mailtrap Email Testing Sandbox."""
        host = (self.host or "").strip().lower()
        return "mailtrap.io" in host and ("sandbox" in host or "smtp.mailtrap.io" in host)

    @property
    def encryption_mode(self) -> str:
        """Returns a human-readable summary of the active TLS/SSL transport mode."""
        if self.use_ssl:
            return "SSL/TLS (Implicit)"
        if self.use_tls:
            return "STARTTLS"
        return "None (Plain)"

    @classmethod
    def from_settings(cls, app_settings: Settings = settings) -> "SMTPConfig":
        """Builds an SMTPConfig instance from application environment settings."""
        return cls(
            host=(app_settings.SMTP_HOST or "").strip() or None,
            port=app_settings.SMTP_PORT,
            username=(app_settings.SMTP_USERNAME or "").strip() or None,
            password=app_settings.SMTP_PASSWORD or None,
            from_email=(app_settings.SMTP_FROM_EMAIL or "").strip() or None,
            from_name=app_settings.SMTP_FROM_NAME,
            use_tls=app_settings.SMTP_USE_TLS,
            use_ssl=app_settings.SMTP_USE_SSL,
            timeout=app_settings.SMTP_TIMEOUT,
            enabled=app_settings.MAIL_ENABLED,
            suppress_send=app_settings.is_testing,
        )


@dataclass(frozen=True)
class EmailResult:
    """Structured result returned by EmailService delivery methods."""

    success: bool
    skipped: bool
    recipient: str
    subject: str
    error: Optional[str] = None


def _normalize_recipients(
    recipients: Optional[Union[str, Sequence[str]]],
) -> List[str]:
    """Normalizes single or multiple recipient addresses into a cleaned list."""
    if recipients is None:
        return []
    if isinstance(recipients, str):
        items = [recipients]
    else:
        items = list(recipients)
    return [addr.strip() for addr in items if isinstance(addr, str) and addr.strip()]


def _validate_email_address(address: str) -> bool:
    """Validates basic email format, length, and rejects CR/LF header injection characters."""
    if not isinstance(address, str):
        return False
    if not address or len(address) > MAX_EMAIL_LENGTH or "\r" in address or "\n" in address:
        return False
    return bool(EMAIL_PATTERN.match(address))


def _create_jinja_env(templates_dir: Path = TEMPLATES_DIR) -> Environment:
    """Creates a Jinja2 Environment with HTML/XML autoescaping enabled."""
    return Environment(
        loader=FileSystemLoader(str(templates_dir)),
        autoescape=select_autoescape(["html", "xml"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )


class EmailService:
    """Reusable SMTP mailing service supporting plain-text, HTML, and Jinja2 templates.

    Can be used directly via class-level helpers (`EmailService.send_email(...)`) using
    environment configuration, or instantiated with a custom `SMTPConfig` for isolated
    testing or multi-provider workflows (`EmailService(config=...).send_email(...)`).
    """

    _default_jinja_env: Optional[Environment] = None

    def __init__(
        self,
        config: Optional[SMTPConfig] = None,
        templates_dir: Optional[Path] = None,
    ) -> None:
        self._config = config
        self._jinja_env = (
            _create_jinja_env(templates_dir)
            if templates_dir is not None
            else self._get_default_jinja_env()
        )

    @classmethod
    def _get_default_jinja_env(cls) -> Environment:
        if cls._default_jinja_env is None:
            cls._default_jinja_env = _create_jinja_env(TEMPLATES_DIR)
        return cls._default_jinja_env

    @property
    def config(self) -> SMTPConfig:
        """Returns explicit SMTPConfig if provided, otherwise loads from global settings."""
        if self._config is not None:
            return self._config
        return SMTPConfig.from_settings(settings)

    def is_configured(self) -> bool:
        """Checks whether this EmailService instance has usable SMTP configuration."""
        return self.config.is_configured

    def render_template(
        self,
        template_name: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Renders a Jinja2 email template with default application metadata."""
        template_context: Dict[str, Any] = {
            "app_name": settings.APP_NAME,
            "app_title_tr": settings.APP_TITLE_TR,
            "app_version": settings.APP_VERSION,
        }
        if context:
            template_context.update(context)

        template = self._jinja_env.get_template(template_name)
        return template.render(**template_context)

    def build_message(
        self,
        to_email: Union[str, Sequence[str]],
        subject: str,
        text_body: Optional[str] = None,
        html_body: Optional[str] = None,
        cc: Optional[Union[str, Sequence[str]]] = None,
        bcc: Optional[Union[str, Sequence[str]]] = None,
        reply_to: Optional[str] = None,
    ) -> tuple[EmailMessage, List[str]]:
        """Builds a standards-compliant EmailMessage (plain-text, HTML, or multipart).

        Returns:
            Tuple of (EmailMessage, all_envelope_recipients).

        Raises:
            ValueError: If recipients, subject, sender, or body content are invalid.
        """
        cfg = self.config
        to_list = _normalize_recipients(to_email)
        cc_list = _normalize_recipients(cc)
        bcc_list = _normalize_recipients(bcc)

        if not to_list:
            raise ValueError("At least one valid recipient email address is required.")

        for addr in to_list + cc_list + bcc_list:
            if not _validate_email_address(addr):
                raise ValueError(f"Invalid recipient email address: {addr!r}")

        if reply_to is not None:
            reply_to = reply_to.strip()
            if not _validate_email_address(reply_to):
                raise ValueError(f"Invalid Reply-To email address: {reply_to!r}")

        clean_subject = (subject or "").strip()
        if not clean_subject:
            raise ValueError("Email subject cannot be empty.")
        if "\r" in clean_subject or "\n" in clean_subject:
            raise ValueError("Email subject cannot contain newline characters.")

        if text_body is None and html_body is None:
            raise ValueError("At least one of text_body or html_body must be provided.")

        from_email = (cfg.from_email or "").strip()
        if not _validate_email_address(from_email):
            raise ValueError("Configured SMTP_FROM_EMAIL is missing or invalid.")

        message = EmailMessage()
        message["Subject"] = clean_subject
        message["From"] = (
            formataddr((cfg.from_name, from_email)) if cfg.from_name else from_email
        )
        message["To"] = ", ".join(to_list)
        if cc_list:
            message["Cc"] = ", ".join(cc_list)
        if reply_to:
            message["Reply-To"] = reply_to

        if text_body is not None and html_body is not None:
            message.set_content(text_body, subtype="plain", charset="utf-8")
            message.add_alternative(html_body, subtype="html", charset="utf-8")
        elif html_body is not None:
            message.set_content(html_body, subtype="html", charset="utf-8")
        else:
            message.set_content(text_body or "", subtype="plain", charset="utf-8")

        all_recipients = to_list + cc_list + bcc_list
        return message, all_recipients

    def deliver(
        self,
        to_email: Union[str, Sequence[str]],
        subject: str,
        text_body: Optional[str] = None,
        html_body: Optional[str] = None,
        cc: Optional[Union[str, Sequence[str]]] = None,
        bcc: Optional[Union[str, Sequence[str]]] = None,
        reply_to: Optional[str] = None,
        raise_on_error: bool = False,
    ) -> EmailResult:
        """Sends an email via SMTP with graceful error handling and logging."""
        cfg = self.config
        to_list = _normalize_recipients(to_email)
        recipient_label = ", ".join(to_list)
        subject_label = (subject or "").strip()

        if not cfg.enabled:
            reason = "Outbound mailing is disabled (MAIL_ENABLED=False)."
            logger.info(
                "Skipping email to '%s' (subject: '%s'): %s",
                recipient_label,
                subject_label,
                reason,
            )
            return EmailResult(
                success=False,
                skipped=True,
                recipient=recipient_label,
                subject=subject_label,
                error=reason,
            )

        if not cfg.is_configured:
            reason = (
                "SMTP configuration is incomplete (SMTP_HOST and SMTP_FROM_EMAIL are required)."
            )
            logger.info(
                "Skipping email to '%s' (subject: '%s'): %s",
                recipient_label,
                subject_label,
                reason,
            )
            return EmailResult(
                success=False,
                skipped=True,
                recipient=recipient_label,
                subject=subject_label,
                error=reason,
            )

        if cfg.suppress_send:
            reason = "Email delivery suppressed in automated test environment."
            logger.info(
                "Skipping email to '%s' (subject: '%s'): %s",
                recipient_label,
                subject_label,
                reason,
            )
            return EmailResult(
                success=False,
                skipped=True,
                recipient=recipient_label,
                subject=subject_label,
                error=reason,
            )

        try:
            message, all_recipients = self.build_message(
                to_email=to_email,
                subject=subject,
                text_body=text_body,
                html_body=html_body,
                cc=cc,
                bcc=bcc,
                reply_to=reply_to,
            )
        except ValueError as exc:
            err_msg = str(exc)
            logger.warning(
                "Invalid email payload for '%s' (subject: '%s'): %s",
                recipient_label,
                subject_label,
                err_msg,
            )
            if raise_on_error:
                raise EmailDeliveryError(err_msg) from exc
            return EmailResult(
                success=False,
                skipped=False,
                recipient=recipient_label,
                subject=subject_label,
                error=err_msg,
            )

        try:
            self._send_via_smtp(cfg, message, all_recipients)
            logger.info(
                "Email sent successfully to '%s' (subject: '%s') via %s:%s",
                recipient_label,
                subject_label,
                cfg.host,
                cfg.port,
            )
            return EmailResult(
                success=True,
                skipped=False,
                recipient=recipient_label,
                subject=subject_label,
                error=None,
            )
        except smtplib.SMTPAuthenticationError as exc:
            err_msg = f"SMTP authentication failed for host {cfg.host}:{cfg.port}."
            logger.error(
                "Email delivery failed to '%s' (subject: '%s'): %s",
                recipient_label,
                subject_label,
                err_msg,
            )
            if raise_on_error:
                raise EmailDeliveryError(err_msg) from exc
            return EmailResult(
                success=False,
                skipped=False,
                recipient=recipient_label,
                subject=subject_label,
                error=err_msg,
            )
        except smtplib.SMTPRecipientsRefused as exc:
            err_msg = f"SMTP server refused recipient(s): {recipient_label}."
            logger.error(
                "Email delivery failed to '%s' (subject: '%s'): %s",
                recipient_label,
                subject_label,
                err_msg,
            )
            if raise_on_error:
                raise EmailDeliveryError(err_msg) from exc
            return EmailResult(
                success=False,
                skipped=False,
                recipient=recipient_label,
                subject=subject_label,
                error=err_msg,
            )
        except (smtplib.SMTPException, TimeoutError, OSError) as exc:
            err_msg = (
                f"SMTP error communicating with {cfg.host}:{cfg.port}: "
                f"{exc.__class__.__name__}"
            )
            logger.error(
                "Email delivery failed to '%s' (subject: '%s'): %s",
                recipient_label,
                subject_label,
                err_msg,
            )
            if raise_on_error:
                raise EmailDeliveryError(err_msg) from exc
            return EmailResult(
                success=False,
                skipped=False,
                recipient=recipient_label,
                subject=subject_label,
                error=err_msg,
            )

    @staticmethod
    def _send_via_smtp(
        cfg: SMTPConfig,
        message: EmailMessage,
        all_recipients: List[str],
    ) -> None:
        """Opens the SMTP or SMTP_SSL connection, negotiates TLS/auth, and transmits."""
        assert cfg.host is not None
        assert cfg.port is not None
        assert cfg.from_email is not None

        if cfg.use_ssl:
            ssl_context = ssl.create_default_context()
            with smtplib.SMTP_SSL(
                host=cfg.host,
                port=cfg.port,
                timeout=cfg.timeout,
                context=ssl_context,
            ) as server:
                if cfg.username:
                    server.login(cfg.username, cfg.password or "")
                server.send_message(
                    message,
                    from_addr=cfg.from_email,
                    to_addrs=all_recipients,
                )
        else:
            with smtplib.SMTP(
                host=cfg.host,
                port=cfg.port,
                timeout=cfg.timeout,
            ) as server:
                server.ehlo()
                if cfg.use_tls:
                    ssl_context = ssl.create_default_context()
                    server.starttls(context=ssl_context)
                    server.ehlo()
                if cfg.username:
                    server.login(cfg.username, cfg.password or "")
                server.send_message(
                    message,
                    from_addr=cfg.from_email,
                    to_addrs=all_recipients,
                )

    def deliver_template(
        self,
        to_email: Union[str, Sequence[str]],
        subject: str,
        html_template: Optional[str] = None,
        text_template: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        cc: Optional[Union[str, Sequence[str]]] = None,
        bcc: Optional[Union[str, Sequence[str]]] = None,
        reply_to: Optional[str] = None,
        raise_on_error: bool = False,
    ) -> EmailResult:
        """Renders Jinja2 HTML and/or plain-text templates and sends the resulting email."""
        to_list = _normalize_recipients(to_email)
        recipient_label = ", ".join(to_list)
        subject_label = (subject or "").strip()

        if not html_template and not text_template:
            err_msg = "At least one of html_template or text_template must be specified."
            if raise_on_error:
                raise EmailDeliveryError(err_msg)
            return EmailResult(
                success=False,
                skipped=False,
                recipient=recipient_label,
                subject=subject_label,
                error=err_msg,
            )

        try:
            text_body = (
                self.render_template(text_template, context)
                if text_template
                else None
            )
            html_body = (
                self.render_template(html_template, context)
                if html_template
                else None
            )
        except TemplateError as exc:
            err_msg = f"Failed to render email template: {exc}"
            logger.error(
                "Email template rendering failed for '%s' (subject: '%s'): %s",
                recipient_label,
                subject_label,
                err_msg,
            )
            if raise_on_error:
                raise EmailDeliveryError(err_msg) from exc
            return EmailResult(
                success=False,
                skipped=False,
                recipient=recipient_label,
                subject=subject_label,
                error=err_msg,
            )

        return self.deliver(
            to_email=to_email,
            subject=subject,
            text_body=text_body,
            html_body=html_body,
            cc=cc,
            bcc=bcc,
            reply_to=reply_to,
            raise_on_error=raise_on_error,
        )

    # -------------------------------------------------------------------------
    # Class-level convenience API (consistent with other app/services/* classes)
    # -------------------------------------------------------------------------
    @classmethod
    def send_email(
        cls,
        to_email: Union[str, Sequence[str]],
        subject: str,
        text_body: Optional[str] = None,
        html_body: Optional[str] = None,
        cc: Optional[Union[str, Sequence[str]]] = None,
        bcc: Optional[Union[str, Sequence[str]]] = None,
        reply_to: Optional[str] = None,
        raise_on_error: bool = False,
        config: Optional[SMTPConfig] = None,
    ) -> EmailResult:
        """Sends a plain-text, HTML, or multipart email using configured SMTP settings."""
        service = cls(config=config)
        return service.deliver(
            to_email=to_email,
            subject=subject,
            text_body=text_body,
            html_body=html_body,
            cc=cc,
            bcc=bcc,
            reply_to=reply_to,
            raise_on_error=raise_on_error,
        )

    @classmethod
    def send_templated_email(
        cls,
        to_email: Union[str, Sequence[str]],
        subject: str,
        html_template: Optional[str] = None,
        text_template: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        cc: Optional[Union[str, Sequence[str]]] = None,
        bcc: Optional[Union[str, Sequence[str]]] = None,
        reply_to: Optional[str] = None,
        raise_on_error: bool = False,
        config: Optional[SMTPConfig] = None,
    ) -> EmailResult:
        """Renders Jinja2 email templates and delivers the email via SMTP."""
        service = cls(config=config)
        return service.deliver_template(
            to_email=to_email,
            subject=subject,
            html_template=html_template,
            text_template=text_template,
            context=context,
            cc=cc,
            bcc=bcc,
            reply_to=reply_to,
            raise_on_error=raise_on_error,
        )

    @classmethod
    def send_welcome_email(
        cls,
        user: Dict[str, Any],
        login_url: Optional[str] = None,
        config: Optional[SMTPConfig] = None,
    ) -> EmailResult:
        """Sends a registration confirmation / welcome email to a newly registered user."""
        user_email = str(user.get("email") or "").strip()
        user_name = str(user.get("name") or "Mezunumuz").strip()
        context = {
            "user_name": user_name,
            "user_email": user_email,
            "department": user.get("department"),
            "graduation_year": user.get("graduation_year"),
            "login_url": login_url,
        }
        return cls.send_templated_email(
            to_email=user_email,
            subject=f"Hoş Geldiniz - {settings.APP_TITLE_TR}",
            html_template="emails/welcome.html",
            text_template="emails/welcome.txt",
            context=context,
            config=config,
        )

    @classmethod
    def send_notification_email(
        cls,
        to_email: Union[str, Sequence[str]],
        subject: str,
        title: str,
        message: str,
        recipient_name: Optional[str] = None,
        action_url: Optional[str] = None,
        action_text: Optional[str] = None,
        config: Optional[SMTPConfig] = None,
    ) -> EmailResult:
        """Sends a generic branded notification email using reusable Jinja2 templates."""
        context = {
            "title": title,
            "message": message,
            "recipient_name": recipient_name,
            "action_url": action_url,
            "action_text": action_text,
        }
        return cls.send_templated_email(
            to_email=to_email,
            subject=subject,
            html_template="emails/notification.html",
            text_template="emails/notification.txt",
            context=context,
            config=config,
        )

    @classmethod
    def send_verification_email(
        cls,
        user: Dict[str, Any],
        verification_url: str,
        expires_minutes: Optional[int] = None,
        config: Optional[SMTPConfig] = None,
    ) -> EmailResult:
        """Sends a single-use email verification link (HTML + plain text) to a user."""
        user_email = str(user.get("email") or "").strip()
        user_name = str(user.get("name") or "Mezunumuz").strip()
        minutes = expires_minutes or settings.EMAIL_VERIFICATION_TOKEN_EXPIRE_MINUTES
        if minutes >= 60 and minutes % 60 == 0:
            expires_label = f"{minutes // 60} saat"
        else:
            expires_label = f"{minutes} dakika"

        context = {
            "user_name": user_name,
            "user_email": user_email,
            "verification_url": verification_url,
            "expires_minutes": minutes,
            "expires_label": expires_label,
        }
        return cls.send_templated_email(
            to_email=user_email,
            subject=f"E-posta Adresinizi Doğrulayın - {settings.APP_TITLE_TR}",
            html_template="emails/verify_email.html",
            text_template="emails/verify_email.txt",
            context=context,
            config=config,
        )

    @classmethod
    def send_password_reset_email(
        cls,
        user: Dict[str, Any],
        reset_url: str,
        expires_minutes: Optional[int] = None,
        config: Optional[SMTPConfig] = None,
    ) -> EmailResult:
        """Sends a single-use password reset link (HTML + plain text). Never emails passwords."""
        user_email = str(user.get("email") or "").strip()
        user_name = str(user.get("name") or "Mezunumuz").strip()
        minutes = expires_minutes or settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES
        if minutes >= 60 and minutes % 60 == 0:
            expires_label = f"{minutes // 60} saat"
        else:
            expires_label = f"{minutes} dakika"

        context = {
            "user_name": user_name,
            "user_email": user_email,
            "reset_url": reset_url,
            "expires_minutes": minutes,
            "expires_label": expires_label,
        }
        return cls.send_templated_email(
            to_email=user_email,
            subject=f"Şifre Sıfırlama Talebi - {settings.APP_TITLE_TR}",
            html_template="emails/password_reset.html",
            text_template="emails/password_reset.txt",
            context=context,
            config=config,
        )

    @staticmethod
    def validate_recipient_email(address: Optional[str]) -> bool:
        """Validates a single recipient email address safely."""
        if not address or not isinstance(address, str):
            return False
        return _validate_email_address(address.strip())

    @classmethod
    def get_safe_status(cls, config: Optional[SMTPConfig] = None) -> Dict[str, Any]:
        """Returns non-sensitive SMTP configuration status for admin diagnostics.

        Guarantees that SMTP_USERNAME, SMTP_PASSWORD, and other secrets are NEVER included.
        """
        cfg = config if config is not None else SMTPConfig.from_settings(settings)
        return {
            "enabled": bool(cfg.enabled),
            "configured": bool(cfg.is_configured),
            "host": cfg.host,
            "port": cfg.port,
            "has_valid_port": bool(cfg.has_valid_port),
            "from_email": cfg.from_email,
            "from_name": cfg.from_name,
            "use_tls": bool(cfg.use_tls),
            "use_ssl": bool(cfg.use_ssl),
            "encryption_mode": cfg.encryption_mode,
            "auth_configured": bool(cfg.username and cfg.password),
            "is_mailtrap_sandbox": bool(cfg.is_mailtrap_sandbox),
            "test_mode_suppressed": bool(cfg.suppress_send),
        }

    @classmethod
    def send_test_email(
        cls,
        to_email: str,
        triggered_by: Optional[str] = None,
        config: Optional[SMTPConfig] = None,
    ) -> Tuple[EmailResult, Dict[str, Any]]:
        """Sends a clearly identifiable admin SMTP test email (HTML + plain text).

        Returns:
            Tuple of (EmailResult, metadata_dict) containing test_id, sent_at_utc, subject,
            recipient, and is_mailtrap_sandbox flag (no credentials or secrets).
        """
        cfg = config if config is not None else SMTPConfig.from_settings(settings)
        clean_recipient = (to_email or "").strip()
        subject = "Alumni Tracking System - Test Email"
        test_id = f"TEST-{secrets.token_hex(4).upper()}"
        sent_at_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

        metadata: Dict[str, Any] = {
            "test_id": test_id,
            "sent_at_utc": sent_at_utc,
            "subject": subject,
            "recipient": clean_recipient,
            "is_mailtrap_sandbox": bool(cfg.is_mailtrap_sandbox),
        }

        context = {
            "subject": subject,
            "test_id": test_id,
            "sent_at_utc": sent_at_utc,
            "recipient_email": clean_recipient,
            "smtp_host": cfg.host,
            "smtp_port": cfg.port,
            "encryption_mode": cfg.encryption_mode,
            "is_mailtrap_sandbox": bool(cfg.is_mailtrap_sandbox),
            "triggered_by": triggered_by,
        }

        result = cls.send_templated_email(
            to_email=clean_recipient,
            subject=subject,
            html_template="emails/test_email.html",
            text_template="emails/test_email.txt",
            context=context,
            config=cfg,
        )
        return result, metadata


class EmailTestRateLimiter:
    """Thread-safe per-admin rate limiter protecting the admin email test endpoint.

    Enforces:
    - Minimum cooldown between consecutive test sends (default: settings.EMAIL_TEST_COOLDOWN_SECONDS).
    - Maximum number of sends within a rolling time window (default: 5 sends per 5 minutes).
    """

    def __init__(
        self,
        cooldown_seconds: Optional[int] = None,
        max_per_window: int = 5,
        window_seconds: int = 300,
    ) -> None:
        self._cooldown_seconds = cooldown_seconds
        self._max_per_window = max_per_window
        self._window_seconds = window_seconds
        self._history: Dict[str, List[float]] = {}
        self._lock = threading.Lock()

    @property
    def cooldown_seconds(self) -> int:
        if self._cooldown_seconds is not None:
            return self._cooldown_seconds
        return settings.EMAIL_TEST_COOLDOWN_SECONDS

    def check_and_record(
        self,
        key: Union[int, str],
        now: Optional[float] = None,
    ) -> Tuple[bool, int]:
        """Checks whether a test send is permitted and records the attempt if allowed.

        Args:
            key: Unique caller identifier (e.g., admin user ID).
            now: Optional monotonic/epoch timestamp override (useful for deterministic testing).

        Returns:
            Tuple of (allowed: bool, retry_after_seconds: int).
        """
        bucket_key = str(key)
        current_time = now if now is not None else time.monotonic()
        cooldown = max(0, self.cooldown_seconds)

        with self._lock:
            timestamps = [
                ts
                for ts in self._history.get(bucket_key, [])
                if (current_time - ts) < self._window_seconds
            ]

            if timestamps and cooldown > 0:
                elapsed_since_last = current_time - timestamps[-1]
                if elapsed_since_last < cooldown:
                    retry_after = max(1, math.ceil(cooldown - elapsed_since_last))
                    self._history[bucket_key] = timestamps
                    return False, retry_after

            if len(timestamps) >= self._max_per_window:
                oldest = timestamps[0]
                retry_after = max(1, math.ceil(self._window_seconds - (current_time - oldest)))
                self._history[bucket_key] = timestamps
                return False, retry_after

            timestamps.append(current_time)
            self._history[bucket_key] = timestamps
            return True, 0

    def reset(self) -> None:
        """Clears all recorded rate-limit state (primarily for test isolation)."""
        with self._lock:
            self._history.clear()


email_test_rate_limiter = EmailTestRateLimiter()

# Standalone function aliases for direct import
send_email = EmailService.send_email
send_templated_email = EmailService.send_templated_email
send_welcome_email = EmailService.send_welcome_email
send_notification_email = EmailService.send_notification_email
send_verification_email = EmailService.send_verification_email
send_password_reset_email = EmailService.send_password_reset_email
send_test_email = EmailService.send_test_email

__all__ = [
    "EmailDeliveryError",
    "EmailResult",
    "EmailService",
    "EmailTestRateLimiter",
    "SMTPConfig",
    "email_test_rate_limiter",
    "send_email",
    "send_notification_email",
    "send_password_reset_email",
    "send_templated_email",
    "send_test_email",
    "send_verification_email",
    "send_welcome_email",
]
