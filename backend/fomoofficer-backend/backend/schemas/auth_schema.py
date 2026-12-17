from pydantic import BaseModel, EmailStr
from typing import Optional, Dict, Any

class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    locale: Optional[str] = None

class RefreshRequest(BaseModel):
    refresh_token: str

class RegisterRequest(BaseModel):
    first_name: str
    last_name: Optional[str] = None
    email: EmailStr
    locale: Optional[str] = None


class VerifyEmailRequest(BaseModel):
    token: str
    password: str


class ResendVerificationRequest(BaseModel):
    email: EmailStr
    locale: Optional[str] = None


class ForgotPasswordRequest(BaseModel):
    email: EmailStr
    locale: Optional[str] = None


class ResetPasswordRequest(BaseModel):
    token: str
    password: str

class AccountDeletionRequest(BaseModel):
    password: str
    confirmation: str


class PasswordResetValidationOut(BaseModel):
    valid: bool

class UserOut(BaseModel):
    id: int
    email: EmailStr
    role: str
    is_active: bool
    deletion_requested_at: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    ai_plan: Optional[str] = None
    ai_requests_limit_day: Optional[int] = None
    ai_requests_used_day: Optional[int] = None
    ai_preferences: Optional[Dict[str, Any]] = None
