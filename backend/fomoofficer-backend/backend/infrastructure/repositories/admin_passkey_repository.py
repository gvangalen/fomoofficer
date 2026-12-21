"""Transaction-scoped PostgreSQL storage for the dormant admin passkey pilot."""

import secrets

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.services.admin_passkey_assertion import ActiveCredential
from backend.services.admin_passkey_enrollment import RegisteredCredential


class AdminPasskeyRepository:
    """The future route owns commit/rollback and must recheck account/session."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_or_create_subject_handle(self, user_id: int) -> bytes:
        # Primary-key conflict preserves the original handle even when two
        # requests attempt first enrollment at the same time.
        await self.db.execute(
            text("""
                INSERT INTO auth_admin_passkey_subjects (user_id, user_handle)
                VALUES (:user_id, :handle)
                ON CONFLICT (user_id) DO NOTHING
            """),
            {"user_id": user_id, "handle": secrets.token_bytes(32)},
        )
        result = await self.db.execute(
            text("SELECT user_handle FROM auth_admin_passkey_subjects WHERE user_id = :user_id"),
            {"user_id": user_id},
        )
        return bytes(result.scalar_one())

    async def active_ids(self, user_id: int) -> list[bytes]:
        result = await self.db.execute(
            text("""
                SELECT credential_id FROM auth_admin_passkey_credentials
                WHERE user_id = :user_id AND revoked_at IS NULL
            """),
            {"user_id": user_id},
        )
        return [bytes(value) for value in result.scalars()]

    async def insert_new(self, user_id: int, credential: RegisteredCredential) -> None:
        # Intentionally no UPDATE/upsert: an existing ID may not be reassigned
        # or reactivated. The caller handles uniqueness/rollback generically.
        await self.db.execute(
            text("""
                INSERT INTO auth_admin_passkey_credentials (
                    credential_id, user_id, public_key, sign_count, device_type, backed_up
                ) VALUES (
                    :credential_id, :user_id, :public_key, :sign_count, :device_type, :backed_up
                )
            """),
            {
                "credential_id": credential.credential_id,
                "user_id": user_id,
                "public_key": credential.public_key,
                "sign_count": credential.sign_count,
                "device_type": credential.device_type,
                "backed_up": credential.backed_up,
            },
        )

    async def get_subject_handle(self, user_id: int) -> bytes | None:
        result = await self.db.execute(
            text("SELECT user_handle FROM auth_admin_passkey_subjects WHERE user_id = :user_id"),
            {"user_id": user_id},
        )
        value = result.scalar_one_or_none()
        return bytes(value) if value is not None else None

    async def get_active_credential(self, user_id: int, credential_id: bytes) -> ActiveCredential | None:
        result = await self.db.execute(
            text("""
                SELECT public_key, sign_count FROM auth_admin_passkey_credentials
                WHERE user_id = :user_id AND credential_id = :credential_id AND revoked_at IS NULL
                FOR UPDATE
            """),
            {"user_id": user_id, "credential_id": credential_id},
        )
        row = result.mappings().one_or_none()
        return ActiveCredential(bytes(row["public_key"]), row["sign_count"]) if row else None

    async def update_assertion_state(
        self, user_id: int, credential_id: bytes, *,
        old_count: int, new_count: int, device_type: str, backed_up: bool,
    ) -> bool:
        result = await self.db.execute(
            text("""
                UPDATE auth_admin_passkey_credentials
                SET sign_count = :new_count, device_type = :device_type, backed_up = :backed_up
                WHERE user_id = :user_id AND credential_id = :credential_id AND revoked_at IS NULL
                  AND sign_count = :old_count
            """),
            {
                "user_id": user_id, "credential_id": credential_id, "old_count": old_count,
                "new_count": new_count, "device_type": device_type, "backed_up": backed_up,
            },
        )
        return result.rowcount == 1
