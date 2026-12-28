# Security source review — 3b66d62e68782ea97e39aa32d55cb6831a9984e6

## Verdict: NOT CLEARED

The two `bcdde955a` blanket-ban bypasses now reject as intended, and benign per-order wording still passes. The new numeric-comparison exception has a separate source-authority gap: it treats amounts in different currencies as comparable by numeric value alone. This is a read-only source finding, not an auth or execution-permission change.

## P2 finding: currency is discarded in the size proof

`fixed_execution_amount_scope_gap` (`finn_v2_coach_source_fallback.py`, comparison branch around lines 1986–2005) parses `symbol_amount` or `code_amount` with `specific_amount`, converts only the numeric portion to `Decimal`, and checks that the later written number matches the unique stored base amount. It does not check the stored strategy currency or either amount's currency. Thus the supposed *verified* exception can publish a false equality or difference without a conversion source.

Public pure-function repro with completed linked strategy `execution_mode='fixed'`, `base_amount=10`, `currency='EUR'`:

```text
Het vaste bedrag is €10 per uitvoering. Een extra aankoop van 10 USDT is gelijk aan het vaste bedrag van €10 per uitvoering.
=> fixed_execution_amount_scope_gap: None

Het vaste bedrag is €10 per uitvoering. Een extra aankoop van $15 wijkt af van het vaste bedrag van €10 per uitvoering.
=> fixed_execution_amount_scope_gap: None
```

The safe exception should require both claimed units and the saved strategy unit to match exactly, or leave the answer unverified. A numerical equality across EUR and USDT does not establish an equal execution size.

## Checks performed

- Confirmed clean pinned HEAD and `git diff --check`; reviewed the only changed product file and targeted tests from `bcdde955a`.
- Replayed both previously reported blanket-ban sentences: now return `fixed_execution_amount_extended_to_total_rule`. Benign per-order description and direct negation still return `None`.
- Reproduced the currency mismatch with the public `evidence()` fixture using the repository-compatible local Python. No product edits, provider, protected fixture, production, DB, or shared runtime operations.
- Build's 36 focused and 2622 broader test counts are parent-provided evidence, not tests I independently reran.
