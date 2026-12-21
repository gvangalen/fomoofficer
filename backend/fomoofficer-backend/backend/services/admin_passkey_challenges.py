"""Isolated challenge storage for a potential admin-only WebAuthn pilot.

Not connected to login, enrollment, recovery, or any production route.
"""

import hashlib
import json
import re
import secrets
from dataclasses import dataclass
from typing import Literal, Protocol


PILOT_RP_ID = "fomoofficer.com"
PILOT_ORIGIN = "https://fomoofficer.com"
CHALLENGE_TTL_SECONDS = 120
ChallengePurpose = Literal["enroll", "verify"]
_HANDLE_PATTERN = re.compile(r"[A-Za-z0-9_-]{32}")


class PilotUnavailable(ValueError):
    """The pilot cannot start or finish in this context."""


@dataclass(frozen=True)
class PilotPolicy:
    enabled: bool = False
    admin_ids: frozenset[int] = frozenset()
    origin: str = PILOT_ORIGIN
    rp_id: str = PILOT_RP_ID

    def authorize(self, *, user_id: int, role: str, origin: str) -> None:
        # Role and ID must originate in the authenticated server-side account,
        # not in the request body or a stale claim. Don't normalize legacy origins.
        if (
            self.enabled is not True
            or role != "admin"
            or user_id not in self.admin_ids
            or origin != self.origin
        ):
            raise PilotUnavailable("Passkey pilot is unavailable")


@dataclass(frozen=True)
class ChallengeContext:
    """Trusted account and per-attempt context, not client-selected identity."""

    user_id: int
    role: str
    origin: str
    attempt_id: str
    purpose: ChallengePurpose


@dataclass(frozen=True)
class IssuedChallenge:
    handle: str
    value: bytes


class ChallengeBackend(Protocol):
    async def set(self, name: str, value: str, *, ex: int, nx: bool) -> bool | None: ...

    async def getdel(self, name: str) -> str | bytes | None: ...


class PilotChallengeStore:
    """Use Redis SET NX EX and GETDEL (Redis >= 6.2), never read then delete."""

    def __init__(self, backend: ChallengeBackend, *, policy: PilotPolicy = PilotPolicy()):
        self._backend = backend
        self._policy = policy

    def _authorize(self, ctx: ChallengeContext) -> None:
        self._policy.authorize(user_id=ctx.user_id, role=ctx.role, origin=ctx.origin)
        if not ctx.attempt_id or ctx.purpose not in ("enroll", "verify"):
            raise PilotUnavailable("Passkey pilot is unavailable")

    @property
    def origin(self) -> str:
        return self._policy.origin

    @property
    def rp_id(self) -> str:
        return self._policy.rp_id

    def _key(self, ctx: ChallengeContext, handle: str) -> str:
        # Include every binding in the lookup key so a lookup in another
        # context cannot consume the legitimate attempt's challenge.
        elements = [self.rp_id, ctx.origin, ctx.user_id, ctx.attempt_id, ctx.purpose, handle]
        encoded = json.dumps(elements, separators=(",", ":")).encode("utf-8")
        return "fomo:admin-passkey:challenge:v1:" + hashlib.sha256(encoded).hexdigest()

    async def issue(self, ctx: ChallengeContext) -> IssuedChallenge:
        self._authorize(ctx)
        handle = secrets.token_urlsafe(24)
        value = secrets.token_bytes(32)
        created = await self._backend.set(
            self._key(ctx, handle), value.hex(), ex=CHALLENGE_TTL_SECONDS, nx=True,
        )
        if not created:
            raise PilotUnavailable("Passkey challenge is unavailable")
        return IssuedChallenge(handle, value)

    async def consume(self, ctx: ChallengeContext, handle: str) -> bytes | None:
        self._authorize(ctx)
        if not _HANDLE_PATTERN.fullmatch(handle):
            return None
        value = await self._backend.getdel(self._key(ctx, handle))
        if value is None:
            return None
        try:
            challenge = bytes.fromhex(value.decode("ascii") if isinstance(value, bytes) else value)
        except (UnicodeError, ValueError):
            return None
        return challenge if len(challenge) == 32 else None
