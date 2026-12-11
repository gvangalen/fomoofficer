# Admin passkey pilot: challenge boundary only

This draft adds a server-side challenge policy and short-lived, one-use store. It is not reachable from any application endpoint. There are no enrolled passkeys, login changes, production flags, session grants, or claims of extra-factor enforcement. Existing password login, native clients, and password reset are unchanged.

- The only permitted browser origin is `https://fomoofficer.com`, with stable RP ID `fomoofficer.com`. Redirects and existing auth/mail origin helpers do not widen this policy. No legacy, preview, or native origin is implicitly admitted.
- A future caller must obtain account, role, attempt ID and ceremony from server-side context. Explicit admin allowlisting is necessary, but not a substitute for deliberate, fresh authenticated enrollment. Fail closed when Redis is unavailable or cannot provide atomic `GETDEL` (Redis 6.2+); do not introduce a non-atomic fallback or an in-memory production fallback.
- This module does not interpret authenticator responses. The next endpoint PR must pin and use a maintained implementation such as [Duo py_webauthn](https://duo-labs.github.io/py_webauthn/), with exact RP/origin/challenge verification, required user verification, credential ownership and persistence, and correct counter and backup-state updates. Do not write custom signature verification.

## Activation acceptance, not covered here

1. Confirm production Redis semantics in isolated staging and test transaction boundaries for enrollment and assertion. Bind the challenge to a fresh server-created attempt. Rate limit, generic failure and audit events must not expose challenges, tokens, private data or secrets.
2. Offer deliberate enrollment only to the selected, authenticated admins after recent reauthentication. Keep the existing password path and no additional claims in the opt-in pilot. Test registrations and assertions on physical platforms with a platform authenticator and a roaming security key, including abort/retry.
3. Before any enforced extra factor, require two enrolled authenticators and a reviewed recovery path. Neither password reset, refresh nor an existing session should silently satisfy extra-factor verification. Do not permit a recovery shortcut via email OTP. Native app work is separate: signed builds and associated domains first.
4. Verify the default-off behavior and rollback through the production-shaped web/mobile sign-in entry points without modifying actual accounts or calling an exchange.
