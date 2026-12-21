from dataclasses import replace
from unittest import IsolatedAsyncioTestCase
import asyncio

from backend.services.admin_passkey_challenges import (
    CHALLENGE_TTL_SECONDS,
    PILOT_ORIGIN,
    PILOT_RP_ID,
    ChallengeContext,
    PilotChallengeStore,
    PilotPolicy,
    PilotUnavailable,
)


class _AtomicBackendFixture:
    def __init__(self):
        self.now = 0
        self.values = {}

    async def set(self, name, value, *, ex, nx):
        assert ex == CHALLENGE_TTL_SECONDS and nx is True
        if name in self.values:
            return None
        self.values[name] = self.now + ex, value
        return True

    async def getdel(self, name):
        await asyncio.sleep(0)
        record = self.values.pop(name, None)
        return record[1].encode("ascii") if record and record[0] > self.now else None


class TestPilotChallengeStore(IsolatedAsyncioTestCase):
    def setUp(self):
        self.ctx = ChallengeContext(42, "admin", PILOT_ORIGIN, "trusted-attempt", "enroll")
        self.backend = _AtomicBackendFixture()
        self.store = PilotChallengeStore(
            self.backend, policy=PilotPolicy(enabled=True, admin_ids=frozenset({42, 43})),
        )

    async def test_default_off_touches_no_storage(self):
        store = PilotChallengeStore(self.backend)
        with self.assertRaises(PilotUnavailable):
            await store.issue(self.ctx)
        self.assertEqual(self.backend.values, {})

    async def test_only_explicitly_allowed_admin_on_canonical_https(self):
        for ctx in (
            replace(self.ctx, user_id=99),
            replace(self.ctx, role="user"),
            replace(self.ctx, origin="https://tradamind.com"),
            replace(self.ctx, origin="https://www.fomoofficer.com"),
            replace(self.ctx, origin="http://fomoofficer.com"),
            replace(self.ctx, origin=""),
        ):
            with self.subTest(ctx=ctx), self.assertRaises(PilotUnavailable):
                await self.store.issue(ctx)
        self.assertEqual(PILOT_RP_ID, "fomoofficer.com")
        self.assertEqual(self.backend.values, {})

    async def test_mismatch_leaves_challenge_for_its_trusted_context(self):
        issued = await self.store.issue(self.ctx)
        self.assertEqual(len(issued.value), 32)
        for ctx in (
            replace(self.ctx, attempt_id="other-attempt"),
            replace(self.ctx, user_id=43),
            replace(self.ctx, purpose="verify"),
        ):
            with self.subTest(ctx=ctx):
                self.assertIsNone(await self.store.consume(ctx, issued.handle))
        self.assertEqual(await self.store.consume(self.ctx, issued.handle), issued.value)

    async def test_one_concurrent_consumer_and_expiry(self):
        issued = await self.store.issue(self.ctx)
        results = await asyncio.gather(
            self.store.consume(self.ctx, issued.handle),
            self.store.consume(self.ctx, issued.handle),
        )
        self.assertCountEqual(results, [issued.value, None])
        expiry = await self.store.issue(self.ctx)
        self.backend.now += CHALLENGE_TTL_SECONDS
        self.assertIsNone(await self.store.consume(self.ctx, expiry.handle))
