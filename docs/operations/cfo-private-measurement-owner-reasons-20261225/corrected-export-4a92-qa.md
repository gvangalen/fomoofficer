# Corrected frozen frontend export QA

Pin `4a92b458b3627baef4ecc958ccb31ae101097397`, compared with blocked predecessor `cdf58eb48d2c6b41e074806cbdf6c97bf4861f39`.

**Scoped CLEAR for the corrected export.** Application and client source bytes are unchanged. The new shared bundle replaces the previous `NEXT_PUBLIC_API_BASE_URL || http://localhost:8000` fallback with literal `https://fomoofficer.com`; the common prefix and suffix show this is the only changed bundle region. No changed export file contains `http://localhost:8000`, `127.0.0.1`, the sample private-ID marker or test email.

All eight fixed consent reason strings occur once in the new shared bundle, as does the exact diagnostic consent marker. All 61 exported HTML/TXT pages refer to the new shared chunk and none to the blocked chunk. Every parsed HTML JavaScript asset reference resolves. The sampled `__tm_recover` HTML references are present at the same count in the prior export and are not introduced by this correction. The consent raw-body suppression and diagnostic-only UI restriction are inherited from unchanged, previously reviewed source/bundle code.

The blocked cdf58 report remains retained. This is artifact/source clearance only: no live UI consent, protected workflow or production acceptance was performed.
