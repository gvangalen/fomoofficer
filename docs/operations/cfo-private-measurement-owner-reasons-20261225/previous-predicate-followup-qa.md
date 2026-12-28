# Read-only owner admission follow-up — 2026-12-25

No new consent, question, login, logout, protected workflow, fixture access or write.

The prior visible UI result was `OWNER_NOT_ELIGIBLE`. In the deployed source, `_ordinary_sid` failures map to `SESSION_UNAVAILABLE`; denied `session_active` invokes `consent_denial_reason`. That fixed reason maps several owner properties and protected exclusion membership to the same `OWNER_NOT_ELIGIBLE` value. The ordinary `/api/auth/me` browser read later confirmed role=user, active=true, reserved test email domain, and successful ordinary session validation. It does not record every predicate at the earlier consent instant.

No existing permitted, non-sealed QA admission artifact for this unarmed consent exposes the exact failed predicate. A lease was not observed, so the encrypted run/export path could not supply evidence for it. Protected exclusion/binding/manifest material was not inspected. Exact cause within the fixed class remains unknown; excluded-owner membership is not asserted. Same-account reauthentication availability remains unknown and was not tested.
