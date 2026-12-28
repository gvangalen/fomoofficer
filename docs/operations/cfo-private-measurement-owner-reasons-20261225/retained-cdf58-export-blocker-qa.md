# Frozen frontend export QA

Pin `cdf58eb48d2c6b41e074806cbdf6c97bf4861f39`, read-only review against `4231f7329d16b156809b43d0f4ab5cd8440f1e34`.

**BLOCKER — tracked production export contains local API fallback.** The new shared bundle `frontend/fomoofficer-web/out/_next/static/chunks/8111-871396846813a8c4.js` embeds `http://localhost:8000` as its non-production-domain API-base fallback. The prior tracked bundle used `https://fomoofficer.com` at this branch. Production-domain routing still uses `window.location.origin`, but the frozen export violates the requested no-local-origin boundary and could target a local backend on a nonrecognized host. Rebuild under the canonical production public API base and review a new immutable pin.

Positive bounded checks: all four new owner reason strings and the fixed `diagnostic_consent_denied` marker are present once in the new bundle. All 61 HTML/TXT exported pages reference the new shared chunk and none references the old one; every parsed HTML JS asset reference resolves. `__tm_recover` appears twice per sampled HTML page in both prior and new exports, so it is pre-existing. No `127.0.0.1`, `PRIVATE_ID_` or sample test email was found in the changed export files. The product source remains the previously reviewed 4231 classification delta; this report does not clear the export or release.

No live/UI/consent call or source edit was made.
