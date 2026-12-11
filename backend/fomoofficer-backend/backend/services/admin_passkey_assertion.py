"""Verify passkey presence for one synthetic staging confirmation, not a login."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from webauthn import generate_authentication_options, options_to_json, verify_authentication_response
from webauthn.helpers import parse_authentication_credential_json
from webauthn.helpers.structs import PublicKeyCredentialDescriptor, UserVerificationRequirement

from backend.services.admin_passkey_challenges import (
    CHALLENGE_TTL_SECONDS,
    ChallengeContext, PilotChallengeStore, PilotUnavailable,
)


@dataclass(frozen=True)
class ActiveCredential:
    public_key: bytes
    sign_count: int


class AssertionRepository(Protocol):
    async def active_ids(self, user_id: int) -> Sequence[bytes]: ...

    async def get_active_credential(self, user_id: int, credential_id: bytes) -> ActiveCredential | None: ...

    async def update_assertion_state(
        self, user_id: int, credential_id: bytes, *,
        old_count: int, new_count: int, device_type: str, backed_up: bool,
    ) -> bool: ...


@dataclass(frozen=True)
class AssertionOptions:
    challenge_handle: str
    options_json: str


class AdminPasskeyConfirmation:
    def __init__(self, challenges: PilotChallengeStore, credentials: AssertionRepository):
        self._challenges = challenges
        self._credentials = credentials

    async def begin(self, ctx: ChallengeContext) -> AssertionOptions:
        if ctx.purpose != "verify":
            raise PilotUnavailable("Passkey confirmation unavailable")
        challenge = await self._challenges.issue(ctx)
        active = await self._credentials.active_ids(ctx.user_id)
        if not active:
            raise PilotUnavailable("Passkey confirmation unavailable")
        options = generate_authentication_options(
            rp_id=self._challenges.rp_id,
            challenge=challenge.value,
            timeout=CHALLENGE_TTL_SECONDS * 1000,
            allow_credentials=[PublicKeyCredentialDescriptor(id=value) for value in active],
            user_verification=UserVerificationRequirement.REQUIRED,
        )
        return AssertionOptions(challenge.handle, options_to_json(options))

    async def finish(
        self, ctx: ChallengeContext, *, user_handle: bytes, challenge_handle: str, credential: Mapping[str, Any],
    ) -> None:
        if ctx.purpose != "verify":
            raise PilotUnavailable("Passkey confirmation unavailable")
        challenge = await self._challenges.consume(ctx, challenge_handle)
        if challenge is None:
            raise PilotUnavailable("Passkey confirmation unavailable")
        asserted = parse_authentication_credential_json(dict(credential))
        if asserted.response.user_handle is not None and asserted.response.user_handle != user_handle:
            raise PilotUnavailable("Passkey confirmation unavailable")
        stored = await self._credentials.get_active_credential(ctx.user_id, asserted.raw_id)
        if stored is None:
            raise PilotUnavailable("Passkey confirmation unavailable")
        verification = verify_authentication_response(
            credential=asserted,
            expected_challenge=challenge,
            expected_rp_id=self._challenges.rp_id,
            expected_origin=self._challenges.origin,
            credential_public_key=stored.public_key,
            credential_current_sign_count=stored.sign_count,
            require_user_verification=True,
        )
        if verification.credential_id != asserted.raw_id or not verification.user_verified:
            raise PilotUnavailable("Passkey confirmation unavailable")
        updated = await self._credentials.update_assertion_state(
            ctx.user_id,
            asserted.raw_id,
            old_count=stored.sign_count,
            new_count=verification.new_sign_count,
            device_type=verification.credential_device_type.value,
            backed_up=verification.credential_backed_up,
        )
        if not updated:
            raise PilotUnavailable("Passkey confirmation unavailable")
