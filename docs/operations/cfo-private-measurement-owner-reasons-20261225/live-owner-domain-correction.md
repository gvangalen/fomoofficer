# Same-owner domain classification correction

From the already observed ordinary account UI, the displayed email belongs to category **B**: `example.com` (a reserved documentation domain). It is **not** an address under the `.example`, `.invalid` or `.test` top-level domains accepted by the source `TEST_ADDRESS` predicate. Earlier QA notes that called it a `.example` or eligible test-domain address were imprecise and are superseded on that point.

No new browser navigation, consent, account change, protected data access or test was performed for this correction. The exact email and raw persisted database value were not copied or disclosed.
