"""Explicit user attestation for one fully closed imported exchange position."""

from uuid import UUID

from pydantic import BaseModel, StrictInt, conlist


class ExchangeTradeReviewCreate(BaseModel):
    fill_ids: conlist(StrictInt, min_length=2, max_length=500)
    closure_confirmed: bool
    same_account_confirmed: bool = False
    idempotency_key: UUID
