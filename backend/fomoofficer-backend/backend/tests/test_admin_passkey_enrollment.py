from dataclasses import replace
from datetime import datetime, timedelta, timezone
from importlib.util import find_spec
import json
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, skipUnless
from unittest.mock import patch

from backend.services.admin_passkey_challenges import (
    PILOT_ORIGIN, PILOT_RP_ID, ChallengeContext, PilotChallengeStore, PilotPolicy, PilotUnavailable,
)


class _Store:
    def __init__(self):
        self.items = {}

    async def set(self, name, value, *, ex, nx):
        assert ex == 120 and nx is True
        if name in self.items:
            return None
        self.items[name] = value
        return True

    async def getdel(self, name):
        return self.items.pop(name, None)


class _Credentials:
    def __init__(self):
        self.rows = {}

    async def active_ids(self, user_id):
        return [key for key, row in self.rows.items() if row[0] == user_id]

    async def insert_new(self, user_id, credential):
        if credential.credential_id in self.rows:
            raise ValueError("fixture duplicate")
        self.rows[credential.credential_id] = (user_id, credential)


@skipUnless(find_spec("webauthn"), "Requires the isolated passkey-pilot dependencies")
class TestAdminPasskeyEnrollment(IsolatedAsyncioTestCase):
    def setUp(self):
        from backend.services import admin_passkey_enrollment as enrollment
        self.enrollment = enrollment
        self.backend = _Store()
        self.creds = _Credentials()
        context = ChallengeContext(42, "admin", PILOT_ORIGIN, "trusted-attempt", "enroll")
        self.identity = enrollment.EnrollmentIdentity(
            context, b"opaque-stable-test-user-handle", "pilot-test", datetime.now(timezone.utc),
        )
        self.service = enrollment.AdminPasskeyEnrollment(
            PilotChallengeStore(
                self.backend, policy=PilotPolicy(enabled=True, admin_ids=frozenset({42})),
            ),
            self.creds,
        )

    async def test_real_library_emits_canonical_resident_uv_required_options(self):
        result = await self.service.begin(self.identity)
        opts = json.loads(result.options_json)
        self.assertEqual(opts["rp"]["id"], PILOT_RP_ID)
        self.assertEqual(opts["authenticatorSelection"]["userVerification"], "required")
        self.assertEqual(opts["authenticatorSelection"]["residentKey"], "required")
        self.assertEqual(opts["attestation"], "none")
        self.assertTrue(opts["challenge"])

    async def test_stale_or_future_reauth_and_other_ceremony_refused(self):
        for identity in (
            replace(self.identity, password_verified_at=datetime.now(timezone.utc) - timedelta(minutes=6)),
            replace(self.identity, password_verified_at=datetime.now(timezone.utc) + timedelta(minutes=1)),
            replace(self.identity, challenge_context=replace(self.identity.challenge_context, purpose="verify")),
        ):
            with self.subTest(identity=identity), self.assertRaises(PilotUnavailable):
                await self.service.begin(identity)
        self.assertEqual(self.backend.items, {})

    async def test_actual_library_rejects_missing_credential_and_never_stores_it(self):
        from webauthn.helpers.exceptions import InvalidJSONStructure
        result = await self.service.begin(self.identity)
        with self.assertRaises(InvalidJSONStructure):
            await self.service.finish(self.identity, challenge_handle=result.challenge_handle, credential={})
        self.assertEqual(self.creds.rows, {})
        with self.assertRaises(PilotUnavailable):
            await self.service.finish(self.identity, challenge_handle=result.challenge_handle, credential={})

    async def test_only_verified_result_is_saved_for_server_identity(self):
        from webauthn import base64url_to_bytes
        verification = SimpleNamespace(
            credential_id=b"fixture-id", credential_public_key=b"fixture-public-key", sign_count=2,
            credential_device_type=SimpleNamespace(value="single_device"), credential_backed_up=False,
        )
        result = await self.service.begin(self.identity)
        options = json.loads(result.options_json)
        with patch.object(self.enrollment, "verify_registration_response", return_value=verification) as verifier:
            saved = await self.service.finish(
                self.identity, challenge_handle=result.challenge_handle, credential={"fixture": True},
            )
        verifier.assert_called_once_with(
            credential={"fixture": True}, expected_challenge=base64url_to_bytes(options["challenge"]),
            expected_rp_id=PILOT_RP_ID, expected_origin=PILOT_ORIGIN,
            require_user_presence=True, require_user_verification=True,
        )
        self.assertEqual(self.creds.rows, {b"fixture-id": (42, saved)})
        self.assertEqual(saved, self.enrollment.RegisteredCredential(
            b"fixture-id", b"fixture-public-key", 2, "single_device", False,
        ))
