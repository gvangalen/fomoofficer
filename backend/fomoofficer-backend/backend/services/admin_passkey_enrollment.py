"""Isolated admin enrollment workflow. This module has no HTTP or login integration."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Protocol

from webauthn import generate_registration_options, options_to_json, verify_registration_response
from webauthn.helpers.structs import (
    AttestationConveyancePreference,
    AuthenticatorSelectionCriteria,
    PublicKeyCredentialDescriptor,
    ResidentKeyRequirement,
    UserVerificationRequirement,
)

from backend.services.admin_passkey_challenges import (
    CHALLENGE_TTL_SECONDS,
    PILOT_ORIGIN,
    PILOT_RP_ID,
    ChallengeContext,
    PilotChallengeStore,
    PilotUnavailable,
)


MAX_PASSWORD_REAUTH_AGE = timedelta(minutes=5)


@dataclass(frozen=True)
class EnrollmentIdentity:
    """Get these values from server-side account/session and password reauth."""

    challenge_context: ChallengeContext
    webauthn_user_handle: bytes
    account_label: str
    password_verified_at: datetime


@dataclass(frozen=True)
class RegisteredCredential:
    credential_id: bytes
    public_key: bytes
    sign_count: int
    device_type: str
    backed_up: bool


class CredentialRepository(Protocol):
    async def active_ids(self, user_id: int) -> Sequence[bytes]: ...

    async def insert_new(self, user_id: int, credential: RegisteredCredential) -> None:
        """Insert once; globally unique credential ID; never overwrite/reassign."""


@dataclass(frozen=True)
class EnrollmentOptions:
    challenge_handle: str
    options_json: str


class AdminPasskeyEnrollment:
    def __init__(self, challenges: PilotChallengeStore, credentials: CredentialRepository):
        self._challenges = challenges
        self._credentials = credentials

    @staticmethod
    def _context(identity: EnrollmentIdentity) -> ChallengeContext:
        verified = identity.password_verified_at
        ctx = identity.challenge_context
        if (
            ctx.purpose != "enroll"
            or verified.utcoffset() is None
            or not 1 <= len(identity.webauthn_user_handle) <= 64
            or not identity.account_label
        ):
            raise PilotUnavailable("Passkey enrollment is unavailable")
        age = datetime.now(timezone.utc) - verified
        if not timedelta(0) <= age <= MAX_PASSWORD_REAUTH_AGE:
            raise PilotUnavailable("Passkey enrollment is unavailable")
        return ctx

    async def begin(self, identity: EnrollmentIdentity) -> EnrollmentOptions:
        ctx = self._context(identity)
        challenge = await self._challenges.issue(ctx)
        active = await self._credentials.active_ids(ctx.user_id)
        options = generate_registration_options(
            rp_id=PILOT_RP_ID,
            rp_name="FOMO Officer",
            user_id=identity.webauthn_user_handle,
            user_name=identity.account_label,
            challenge=challenge.value,
            timeout=CHALLENGE_TTL_SECONDS * 1000,
            attestation=AttestationConveyancePreference.NONE,
            authenticator_selection=AuthenticatorSelectionCriteria(
                resident_key=ResidentKeyRequirement.REQUIRED,
                user_verification=UserVerificationRequirement.REQUIRED,
            ),
            exclude_credentials=[PublicKeyCredentialDescriptor(id=value) for value in active],
        )
        return EnrollmentOptions(challenge.handle, options_to_json(options))

    async def finish(
        self,
        identity: EnrollmentIdentity,
        *,
        challenge_handle: str,
        credential: Mapping[str, Any],
    ) -> RegisteredCredential:
        ctx = self._context(identity)
        challenge = await self._challenges.consume(ctx, challenge_handle)
        if challenge is None:
            raise PilotUnavailable("Passkey enrollment is unavailable")
        verification = verify_registration_response(
            credential=dict(credential),
            expected_challenge=challenge,
            expected_rp_id=PILOT_RP_ID,
            expected_origin=PILOT_ORIGIN,
            require_user_presence=True,
            require_user_verification=True,
        )
        stored = RegisteredCredential(
            credential_id=verification.credential_id,
            public_key=verification.credential_public_key,
            sign_count=verification.sign_count,
            device_type=verification.credential_device_type.value,
            backed_up=verification.credential_backed_up,
        )
        await self._credentials.insert_new(ctx.user_id, stored)
        return stored
