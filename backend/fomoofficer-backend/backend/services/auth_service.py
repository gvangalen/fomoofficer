import logging
import asyncio
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from backend.infrastructure.repositories.user_repository import UserRepository
from backend.services.locale_config import DEFAULT_LOCALE, resolve_locale as resolve_supported_locale
from backend.utils.account_email import render_account_email
from backend.utils.email_utils import send_email
from backend.utils.auth_utils import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_token,
)
from backend.schemas.auth_schema import (
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResendVerificationRequest,
    ResetPasswordRequest,
    UserOut,
    VerifyEmailRequest,
)

logger = logging.getLogger(__name__)
PASSWORD_RESET_EXPIRE_MINUTES = int(os.getenv("PASSWORD_RESET_EXPIRE_MINUTES", "60"))
EMAIL_VERIFICATION_EXPIRE_HOURS = 24
PASSWORD_RESET_BASE_URL = os.getenv("PASSWORD_RESET_BASE_URL") or os.getenv(
    "FRONTEND_URL", "http://localhost:3000"
).split(",")[0].strip().rstrip("/")
PASSWORD_RESET_COPY = {
    "nl": {
        "subject": "Reset je Fomo Officer-wachtwoord",
        "body": (
            "Je hebt een verzoek gedaan om je wachtwoord te resetten.\n\n"
            "Open deze link om een nieuw wachtwoord in te stellen:\n{reset_url}\n\n"
            "Deze link verloopt over {minutes} minuten en kan maar één keer worden gebruikt.\n"
            "Heb je dit niet aangevraagd? Dan kun je deze mail negeren."
        ),
    },
    "en": {
        "subject": "Reset your Fomo Officer password",
        "body": (
            "You requested a password reset.\n\n"
            "Open this link to set a new password:\n{reset_url}\n\n"
            "This link expires in {minutes} minutes and can only be used once.\n"
            "If you did not request this, you can ignore this email."
        ),
    },
    "de": {
        "subject": "Setze dein Fomo-Officer-Passwort zurück",
        "body": (
            "Du hast ein Zurücksetzen deines Passworts angefordert.\n\n"
            "Öffne diesen Link, um ein neues Passwort festzulegen:\n{reset_url}\n\n"
            "Dieser Link läuft in {minutes} Minuten ab und kann nur einmal verwendet werden.\n"
            "Wenn du das nicht angefordert hast, kannst du diese E-Mail ignorieren."
        ),
    },
}
EMAIL_VERIFICATION_COPY = {
    "nl": ("Bevestig je Fomo Officer-account", "Open deze link, kies zelf je wachtwoord en bevestig je e-mailadres:\n{url}\n\nDe link is 24 uur geldig en werkt één keer. Heb je geen account aangevraagd? Negeer deze mail."),
    "en": ("Verify your Fomo Officer account", "Open this link, choose your own password and confirm your email address:\n{url}\n\nThe link is valid for 24 hours and works once. If you did not sign up, ignore this email."),
    "de": ("Bestätige dein Fomo-Officer-Konto", "Öffne diesen Link, wähle selbst ein Passwort und bestätige deine E-Mail-Adresse:\n{url}\n\nDer Link ist 24 Stunden gültig und funktioniert einmalig. Wenn du dich nicht registriert hast, ignoriere diese E-Mail."),
}

class AuthService:
    def __init__(self, repository: UserRepository):
        self.repository = repository

    @staticmethod
    def _user_out(user) -> UserOut:
        return UserOut(
            id=user.id,
            email=user.email,
            role=user.role,
            is_active=user.is_active,
            deletion_requested_at=(getattr(user, "deletion_requested_at", None).isoformat()
                                   if getattr(user, "deletion_requested_at", None) else None),
            first_name=user.first_name,
            last_name=user.last_name,
            ai_plan=user.ai_plan,
            ai_requests_limit_day=user.ai_requests_limit_day,
            ai_requests_used_day=user.ai_requests_used_day,
            ai_preferences=user.ai_preferences or {},
        )

    @staticmethod
    def _db_utc_now() -> datetime:
        return datetime.now(timezone.utc).replace(tzinfo=None)

    @classmethod
    def _refresh_expiry(cls) -> datetime:
        from backend.utils.auth_utils import REFRESH_TOKEN_EXPIRE_DAYS

        return cls._db_utc_now() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)

    @classmethod
    def _password_reset_expiry(cls) -> datetime:
        return cls._db_utc_now() + timedelta(minutes=PASSWORD_RESET_EXPIRE_MINUTES)

    @staticmethod
    def _password_reset_copy(locale: str) -> dict:
        normalized = resolve_supported_locale(locale)
        return PASSWORD_RESET_COPY.get(normalized) or PASSWORD_RESET_COPY[DEFAULT_LOCALE]

    async def _issue_refresh_session(self, user, *, rotating=None, login_time=None) -> tuple[str, str]:
        refresh_jti = str(uuid.uuid4())
        refresh_payload = {"sub": str(user.id), "role": user.role, "jti": refresh_jti}
        refresh_token = create_refresh_token(refresh_payload)
        await self.repository.create_refresh_session(
            user_id=user.id,
            jti=refresh_jti,
            token_hash=hash_token(refresh_token),
            expires_at=self._refresh_expiry(),
            rotating=rotating, login_time=login_time,
        )
        return refresh_token, refresh_jti

    async def register_user(self, data: RegisterRequest, *, base_url: str | None = None) -> None:
        existing = await self.repository.get_by_email(data.email)
        if existing:
            if existing.email_verified_at is None and existing.email_verification_blocked_at is None:
                await self._safe_send_email_verification(existing, resolve_supported_locale(data.locale), base_url=base_url)
            return

        locale = resolve_supported_locale(data.locale)
        # A requester must never choose the password for someone else's email.
        unusable_password = hash_password(secrets.token_urlsafe(32))

        new_user = await self.repository.create_user(
            email=data.email,
            password_hash=unusable_password,
            role="user",
            first_name=data.first_name,
            last_name=data.last_name,
            ai_preferences={"locale": locale},
            require_email_verification=True,
        )

        await self._safe_send_email_verification(new_user, locale, base_url=base_url)

    async def _safe_send_email_verification(self, user, locale: str, *, base_url: str | None = None) -> None:
        try:
            await self._send_email_verification(user, locale, base_url=base_url)
        except Exception:
            # Keep the pending account and any older links usable for retry.
            logger.exception("Email verification delivery failed")

    async def _send_email_verification(self, user, locale: str, *, base_url: str | None = None) -> None:
        now = self._db_utc_now()
        raw_token = secrets.token_urlsafe(32)
        await self.repository.create_email_verification_token(
            user_id=user.id,
            token_hash=hash_token(raw_token),
            expires_at=now + timedelta(hours=EMAIL_VERIFICATION_EXPIRE_HOURS),
        )
        origin = (base_url or PASSWORD_RESET_BASE_URL).rstrip("/")
        # Fragment tokens never reach the static web server or its request logs.
        url = f"{origin}/verify-email#token={raw_token}"
        subject, body = EMAIL_VERIFICATION_COPY.get(locale, EMAIL_VERIFICATION_COPY[DEFAULT_LOCALE])
        text = body.format(url=url)
        html = render_account_email(kind="verify", locale=locale, subject=subject, body=text, action_url=url)
        await asyncio.to_thread(send_email, subject, text, user.email, html_body=html)

    async def resend_email_verification(self, data: ResendVerificationRequest, *, base_url: str | None = None) -> None:
        user = await self.repository.get_by_email(data.email)
        if not user or user.email_verified_at is not None or user.email_verification_blocked_at is not None:
            return
        await self._safe_send_email_verification(user, resolve_supported_locale(data.locale), base_url=base_url)

    async def verify_email(self, data: VerifyEmailRequest) -> bool:
        if (not data.token or len(data.token) > 256
                or len(data.password) < 8 or len(data.password.encode("utf-8")) > 72):
            return False
        return await self.repository.verify_email_token(
            hash_token(data.token), hash_password(data.password), self._db_utc_now()
        )

    async def login_user(self, data: LoginRequest):
        user = await self.repository.get_by_email(data.email)
        
        if not user:
            logger.warning(f"❌ Login mislukt: Gebruiker {data.email} niet gevonden in de database.")
            raise ValueError("Onjuiste inloggegevens")
            
        if not user.is_active or user.email_verified_at is None:
            logger.warning(f"❌ Login mislukt: Gebruiker {data.email} is niet actief.")
            raise ValueError("Onjuiste inloggegevens")

        if not verify_password(data.password, user.password_hash):
            logger.warning(f"❌ Login mislukt: Wachtwoord matcht niet voor {data.email}.")
            raise ValueError("Onjuiste inloggegevens")

        # Credentials validated for a previous account state cannot create
        # a privileged session across an intervening role/password change.
        login_state = (user.role, user.password_hash, user.email)
        user = await self.repository.get_by_id_for_update(user.id)
        if (not user or not user.is_active or user.email_verified_at is None
                or login_state != (user.role, user.password_hash, user.email)):
            raise ValueError("Onjuiste inloggegevens")
        payload = {"sub": str(user.id), "role": user.role}
        # Bind the successful password login and its precise session in one commit.
        login_time = self._db_utc_now()
        await self.repository.update_last_login(user.id, login_time)
        refresh_token, session_id = await self._issue_refresh_session(user, login_time=login_time)
        access_token = create_access_token({**payload, "sid": session_id})

        requested_locale = resolve_supported_locale(getattr(data, "locale", None))
        current_locale = resolve_supported_locale((user.ai_preferences or {}).get("locale"))
        if requested_locale != current_locale:
            user = await self.repository.update_ai_preferences(user.id, {"locale": requested_locale}) or user

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "user": self._user_out(user)
        }

    async def request_password_reset(
        self, data: ForgotPasswordRequest, *, base_url: str | None = None
    ) -> None:
        locale = resolve_supported_locale(data.locale)
        user = await self.repository.get_by_email(data.email)
        if not user or not user.is_active:
            return

        reset_identity = (user.role, user.email, user.password_hash)
        user = await self.repository.get_by_id_for_update(user.id)
        if (not user or not user.is_active
                or reset_identity != (user.role, user.email, user.password_hash)):
            return
        raw_token = secrets.token_urlsafe(32)
        expires_at = self._password_reset_expiry()

        await self.repository.revoke_password_reset_tokens_for_user(
            user.id,
            reason="replaced",
            revoked_at=self._db_utc_now(), commit=False,
        )
        await self.repository.create_password_reset_token(
            user_id=user.id,
            token_hash=hash_token(raw_token),
            expires_at=expires_at,
            locale=locale,
        )

        reset_origin = (base_url or PASSWORD_RESET_BASE_URL).rstrip("/")
        reset_url = f"{reset_origin}/reset-password?token={raw_token}"
        copy = self._password_reset_copy(locale)
        body = copy["body"].format(
            reset_url=reset_url,
            minutes=PASSWORD_RESET_EXPIRE_MINUTES,
        )
        html = render_account_email(
            kind="reset", locale=locale, subject=copy["subject"], body=body, action_url=reset_url
        )
        send_email(copy["subject"], body, user.email, html_body=html)

    async def validate_password_reset_token(self, raw_token: str) -> bool:
        if not raw_token:
            return False

        token = await self.repository.get_password_reset_token(hash_token(raw_token))
        if not token:
            return False
        if token.used_at is not None or token.revoked_at is not None:
            return False

        expires_at = token.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        return expires_at > datetime.now(timezone.utc)

    async def reset_password(self, data: ResetPasswordRequest) -> None:
        if not data.password or len(data.password) < 8:
            raise ValueError("Wachtwoord voldoet niet aan minimumlengte")

        token = await self.repository.get_password_reset_token(hash_token(data.token))
        if not token or token.used_at is not None or token.revoked_at is not None:
            raise ValueError("Reset token ongeldig")

        # Role changes cancel pending resets. Re-read under the same user
        # lock before accepting a link fetched before the role transaction.
        user = await self.repository.get_by_id_for_update(token.user_id)
        token = await self.repository.get_password_reset_token(hash_token(data.token))
        if not token or token.used_at is not None or token.revoked_at is not None:
            raise ValueError("Reset token ongeldig")
        if not user or not user.is_active or user.id != token.user_id:
            raise ValueError("Gebruiker niet gevonden")

        expires_at = token.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= datetime.now(timezone.utc):
            raise ValueError("Reset token verlopen")

        # Password, revocations and single-use consumption commit together.
        now = self._db_utc_now()
        await self.repository.update_password_hash(user.id, hash_password(data.password))
        await self.repository.revoke_all_refresh_sessions_for_user(
            user.id,
            reason="password_reset",
            revoked_at=now,
        )
        await self.repository.revoke_password_reset_tokens_for_user(
            user.id,
            reason="password_reset",
            revoked_at=now,
            exclude_token_id=token.id, commit=False,
        )
        await self.repository.consume_password_reset_token(token, used_at=now)

    async def get_me(self, user_id: int) -> UserOut:
        user = await self.repository.get_by_id(user_id)
        if not user:
            raise ValueError("Gebruiker niet gevonden")
        return self._user_out(user)

    async def request_account_deletion(self, user_id: int, password: str) -> datetime:
        if not password or len(password) > 1024:
            raise ValueError("invalid_password")
        user = await self.repository.get_by_id_for_update(user_id)
        if not user or not user.is_active or user.role != "user":
            raise ValueError("account_not_eligible")
        if not verify_password(password, user.password_hash):
            raise ValueError("invalid_password")
        if user.deletion_requested_at is None:
            user.deletion_requested_at = self._db_utc_now()
            await self.repository.db.commit()
        return user.deletion_requested_at

    async def refresh_access_token(self, refresh_token: str) -> dict:
        try:
            payload = decode_token(refresh_token)
        except ValueError:
            raise ValueError("Refresh token ongeldig")

        if payload.get("type") != "refresh":
            raise ValueError("Verkeerd token type")

        user_id = int(payload["sub"])
        refresh_jti = payload.get("jti")
        if not refresh_jti:
            raise ValueError("Refresh token mist sessie-id")

        # Serialize rotation and role changes on the same user row.
        user = await self.repository.get_by_id_for_update(user_id)
        session = await self.repository.get_refresh_session(refresh_jti)
        if not session:
            raise ValueError("Refresh token niet geautoriseerd")

        if session.user_id != user_id:
            raise ValueError("Refresh token hoort niet bij deze gebruiker")

        if session.token_hash != hash_token(refresh_token):
            raise ValueError("Refresh token mismatch")

        now = datetime.now(timezone.utc)
        if session.revoked_at is not None or session.rotated_at is not None:
            raise ValueError("Refresh token is ingetrokken")

        expires_at = session.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= now:
            raise ValueError("Refresh token verlopen")

        if not user or not user.is_active or user.email_verified_at is None:
            raise ValueError("Gebruiker niet gevonden of niet actief")

        new_refresh_token, new_refresh_jti = await self._issue_refresh_session(user, rotating=session)

        return {
            "access_token": create_access_token({"sub": str(user.id), "role": user.role, "sid": new_refresh_jti}),
            "refresh_token": new_refresh_token,
        }

    async def revoke_refresh_token(self, refresh_token: str, *, reason: str = "logout") -> bool:
        try:
            payload = decode_token(refresh_token, verify_exp=False)
        except ValueError:
            return False

        if payload.get("type") != "refresh":
            return False

        refresh_jti = payload.get("jti")
        if not refresh_jti:
            return False

        session = await self.repository.get_refresh_session(refresh_jti)
        if not session:
            return False

        if session.token_hash != hash_token(refresh_token):
            return False

        if session.revoked_at is not None:
            return True

        await self.repository.revoke_refresh_session(
            session,
            reason=reason,
            revoked_at=self._db_utc_now(),
        )
        return True

    async def revoke_access_token(self, access_token: str) -> bool:
        """Logout also revokes a session when only its access credential remains."""
        try:
            payload = decode_token(access_token, verify_exp=False)
        except ValueError:
            return False
        if payload.get("type") != "access" or not payload.get("sid"):
            return False
        session = await self.repository.get_refresh_session(payload["sid"])
        if not session or str(session.user_id) != str(payload.get("sub")):
            return False
        if session.revoked_at is None:
            await self.repository.revoke_refresh_session(
                session, reason="logout", revoked_at=self._db_utc_now(),
            )
        return True
