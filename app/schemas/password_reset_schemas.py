"""Pydantic schemas for Forgot Password and Reset Password requests."""

import re
from pydantic import BaseModel, Field, field_validator, model_validator

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")


class ForgotPasswordRequest(BaseModel):
    """Request schema for initiating a password reset email."""

    email: str = Field(..., description="Kayıtlı e-posta adresi", examples=["ayse@alumni.istanbul.edu.tr"])

    @field_validator("email")
    @classmethod
    def validate_email_format(cls, v: str) -> str:
        cleaned = v.strip().lower() if isinstance(v, str) else ""
        if not cleaned or not EMAIL_REGEX.match(cleaned):
            raise ValueError("Lütfen geçerli bir e-posta adresi giriniz.")
        return cleaned


class ResetPasswordRequest(BaseModel):
    """Request schema for setting a new password using a single-use reset token."""

    token: str = Field(..., min_length=16, description="Tek kullanımlık şifre sıfırlama belirteci")
    new_password: str = Field(..., min_length=8, description="En az 8 karakterli yeni şifre")
    confirm_password: str = Field(..., min_length=8, description="Yeni şifre tekrarı")

    @field_validator("token")
    @classmethod
    def validate_token_not_blank(cls, v: str) -> str:
        cleaned = v.strip() if isinstance(v, str) else ""
        if len(cleaned) < 16:
            raise ValueError("Şifre sıfırlama bağlantısı geçersiz veya eksik.")
        return cleaned

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v: str) -> str:
        if not isinstance(v, str) or len(v) < 8:
            raise ValueError("Yeni şifre en az 8 karakter olmalıdır.")
        return v

    @model_validator(mode="after")
    def verify_passwords_match(self) -> "ResetPasswordRequest":
        if self.new_password != self.confirm_password:
            raise ValueError("Şifreler birbiriyle eşleşmiyor.")
        return self


__all__ = [
    "ForgotPasswordRequest",
    "ResetPasswordRequest",
]
