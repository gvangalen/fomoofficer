"""Bound saved decision explanations separately from execution guardrails."""

import re


def bounded_decision_reason(value):
    return (re.sub(r"[\x00-\x1f\x7f]+", " ", value).strip()[:300]
            if isinstance(value, str) and value.strip() else None)
