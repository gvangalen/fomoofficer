"""Owner-scoped preview → inert snapshot → separate one-plan confirmation.

A snapshot has no FK to a mutable source, no executable ID and no bot. Both
the editor and a confirmed CFO proposal use the same prepare/store methods.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import math
from uuid import UUID, uuid4

from fastapi import HTTPException
from pydantic import BaseModel, Field, StrictBool, StrictStr, validator
from sqlalchemy import text

from backend.services.plan_guard import PlanWrite, require_plan_write
from backend.services.setup_service import SetupService
from backend.services.trading_market_service import TradingMarketService
from backend.services.trading_plan_service import TradingPlanService


class StrictInput(BaseModel):
    class Config:
        extra = "forbid"
        allow_inf_nan = False


class CopyIntent(StrictInput):
    source_plan_id: int = Field(gt=0, strict=True)
    destination: StrictStr = Field(min_length=2, max_length=18)
    amount_eur: float | None = Field(default=None, gt=0)
    variant_name: StrictStr | None = Field(default=None, max_length=80)

    @validator("amount_eur", pre=True)
    def amount(cls, value):
        if value is not None and type(value) not in (int, float):
            raise ValueError("Vul een bedrag in euro in.")
        return value


class CopyApproval(StrictInput):
    intent: CopyIntent
    draft_ref: UUID
    proof: str = Field(pattern=r"^[a-f0-9]{64}$")
    separate: StrictBool = False


class AmountReview(StrictInput):
    amount_eur: float = Field(gt=0, strict=True)
    rule_hash: StrictStr = Field(pattern=r"^[a-f0-9]{64}$")


class CopyConfirmation(StrictInput):
    amount_eur: float = Field(gt=0, strict=True)
    day: int | None = Field(default=None, ge=1, le=31, strict=True)
    entry: float | None = Field(default=None, gt=0, strict=True)
    stop_loss: float | None = Field(default=None, gt=0, strict=True)
    targets: list[float] | None = Field(default=None, max_length=12)
    price_currency: StrictStr | None = None
    confirm_exact_amount: StrictBool = False
    reviewed_amount: AmountReview | None = None

    @validator("amount_eur", "entry", "stop_loss", pre=True)
    def only_numbers(cls, value):
        if value is not None and type(value) not in (int, float):
            raise ValueError("Controleer het bedrag of de koers.")
        return value

    @validator("targets", pre=True)
    def valid_targets(cls, value):
        if value is not None and (not isinstance(value, list) or any(
                type(t) not in (float, int) or not math.isfinite(t) or t <= 0 for t in value)):
            raise ValueError("Controleer de koersdoelen.")
        return value


def encode(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))


def digest(value):
    return hashlib.sha256(encode(value).encode()).hexdigest()


def seal(owner, ref, intent, document):
    from backend.utils.auth_utils import SECRET_KEY
    message = encode(["plan-copy-v1", owner, str(ref), intent, document])
    return hmac.digest(SECRET_KEY.encode(), message.encode(), "sha256").hex()


def independent_curve(curve):
    # Copy only the mathematical description. A referenced or asset-specific
    # rule cannot be silently approximated by a fixed investment.
    if isinstance(curve, dict):
        curve = {key: value for key, value in curve.items() if key != "name"}
    if not isinstance(curve, dict) or not isinstance(curve.get("input"), str) or curve.get("input") not in {"market_score", "benchmark_score"} or set(curve) - {
        "input", "weights_policy", "interpolation", "min_multiplier", "max_multiplier", "points",
    }:
        raise HTTPException(422, "Controleer eerst de bedragscurve van het bronplan.")
    if (curve.get("interpolation") not in ("step", "linear")
            or curve.get("weights_policy") not in (None, "current_user_preferences", "current_market_benchmark_weights")
            or (curve["input"] == "benchmark_score" and not curve.get("weights_policy"))):
        raise HTTPException(422, "Deze weging of interpolatie kan niet onafhankelijk worden gekopieerd.")
    low, high = curve.get("min_multiplier", 0.1), curve.get("max_multiplier", 3.0)
    if (any(type(x) not in (float, int) or not math.isfinite(x) for x in (low, high))
            or not 0.05 <= low <= high <= 3):
        raise HTTPException(422, "Controleer de onder- en bovengrens van de curve.")
    points = curve.get("points")
    if (not isinstance(points, list) or not 2 <= len(points) <= 100
            or any(not isinstance(p, dict) or set(p) != {"x", "y"} or
                   any(type(v) not in (int, float) or not math.isfinite(v) for v in p.values())
                   or not 0 <= p["x"] <= 100 or not low <= p["y"] <= high for p in points)
            or any(a["x"] >= b["x"] for a, b in zip(points, points[1:]))):
        raise HTTPException(422, "Controleer de scorepunten van dit plan.")
    return {**curve, "min_multiplier": low, "max_multiplier": high,
            "points": [dict(p) for p in points]}


def project(source, symbol, quote, name, amount):
    setup, rules = source["setup"], source["strategy"]
    base = {key: setup[key] for key in (
        "setup_type", "timeframe", "min_macro_score", "max_macro_score",
        "min_technical_score", "max_technical_score", "min_market_score", "max_market_score",
        "min_benchmark_score", "max_benchmark_score",
    ) if setup.get(key) is not None}
    base.update(name=name, symbol=symbol)
    if quote:
        base["quote_currency"] = quote
    missing = [] if amount is not None else ["Bedrag in EUR"]
    if base["setup_type"] == "dca":
        frequency = setup.get("dca_frequency")
        trigger = setup.get("dca_trigger_mode")
        if frequency not in ("daily", "weekly", "monthly") or trigger not in ("calendar", "benchmark"):
            raise HTTPException(422, "Controleer het ritme van het bronplan.")
        base.update(dca_frequency=frequency, dca_trigger_mode=trigger)
        if trigger == "calendar" and frequency != "daily":
            key = "dca_day" if frequency == "weekly" else "dca_month_day"
            value = setup.get(key)
            if value is None:
                missing.append("Koopdag")
            elif not str(value).isdigit() and frequency == "monthly":
                raise HTTPException(422, "Ongeldige koopdag.")
            else:
                normalizer = SetupService(None)
                base[key] = (normalizer._normalize_dca_day(value) if frequency == "weekly"
                             else normalizer._normalize_dca_month_day(value))
    elif base["setup_type"] in ("trade", "position"):
        missing.extend(["Instap", "Stop-loss", "Koersdoelen", "Koersvaluta"])
    else:
        raise HTTPException(422, "Onbekend plantype.")
    child = {"name": name, "execution_mode": rules["execution_mode"], "base_amount": amount}
    if base["setup_type"] == "dca":
        missing.append("Bevestiging bedragregel")
    if child["execution_mode"] == "custom":
        child.update(decision_curve=independent_curve(rules["decision_curve"]),
                     decision_curve_name=name)
    elif child["execution_mode"] != "fixed":
        raise HTTPException(422, "Controleer de uitvoeringswijze van de bron.")
    if base["setup_type"] == "dca" and child["execution_mode"] == "custom":
        from backend.domain.finn_dca_plan_contract import is_confirmed_dca_amount_rule

        if not is_confirmed_dca_amount_rule({**child, "setup_type": "dca", "base_amount": 100.0,
                                             "dca_amount_semantics": "planned_exact"}):
            raise HTTPException(422, "Deze curve valt buiten de ondersteunde DCA-zones.")
    return {"setup": base, "strategy": child, "missing": missing}


class PlanCopyService:
    def __init__(self, session):
        self.db = session
        self.plans = TradingPlanService(session)
        self.markets = TradingMarketService(session)

    async def from_chat(self, uid, inputs, run_id):
        """Read the exact source once. The sealed review carries its ID on execute."""
        from uuid import uuid5, NAMESPACE_URL

        require_plan_write(PlanWrite.COPY, uid)
        label = inputs["source_plan"].strip()
        match = [plan for plan in await self.plans.inventory(uid)
                 if (f"#{plan['plan_id']}" == label if label.startswith("#")
                     else plan["setup"]["name"].strip().casefold() == label.casefold())]
        if len(match) != 1:
            raise ValueError("copy_exact_source_required")
        intent = CopyIntent(source_plan_id=match[0]["plan_id"], destination=inputs["destination"])
        ref = uuid5(NAMESPACE_URL, encode(["copy-plan", uid, run_id, inputs, intent.source_plan_id]))
        try:
            return await self.preview(uid, intent, ref=ref)
        except HTTPException as error:
            raise ValueError("copy_plan_review_unavailable") from error

    async def pending(self, uid: int):
        require_plan_write(PlanWrite.COPY, uid)
        rows = await self.db.execute(text("""
            SELECT draft_ref::text AS draft_ref, document FROM plan_copy_drafts
             WHERE user_id=:uid AND confirmed_plan_id IS NULL AND discarded_at IS NULL
             ORDER BY created_at DESC, draft_ref
        """), {"uid": uid})
        return [dict(row) for row in rows.mappings()]

    async def _market(self, symbol, quote):
        result = await self.db.execute(text("""
            SELECT asset_class, quote_currency, id FROM asset_catalog
            WHERE symbol=:symbol AND is_active IS TRUE
        """), {"symbol": symbol})
        rows = result.mappings().all()
        if len(rows) != 1 or rows[0]["asset_class"] in (None, "unknown"):
            raise HTTPException(422, "Kies één actieve asset uit de catalogus.")
        asset = rows[0]
        if asset["asset_class"] != "crypto":
            if quote:
                raise HTTPException(422, "Gebruik voor deze asset alleen de ticker.")
            return {"catalog_id": asset["id"], "currency": str(asset["quote_currency"] or "").strip().upper() or None}
        if quote not in {"EUR", "USDT"}:
            raise HTTPException(422, "Geef het volledige handelspaar op, bijvoorbeeld ETH/EUR.")
        options = await self.markets.inspect_crypto_quotes(symbol, (quote,))
        if len(options) != 1 or options[0].get("pair") != f"{symbol}/{quote}" or options[0].get("status") != "available":
            raise HTTPException(422, "Het gekozen handelspaar kan nu niet worden bevestigd.")
        return {"catalog_id": asset["id"], "currency": quote, "venue": options[0]["venue"]}

    async def preview(self, uid: int, intent: CopyIntent, *, ref=None, lock=False):
        require_plan_write(PlanWrite.COPY, uid)
        params = {"uid": uid, "pid": intent.source_plan_id}
        if lock:
            for table, field in (("setups", "id"), ("strategies", "setup_id")):
                await self.db.execute(text(
                    f"SELECT id FROM {table} WHERE user_id=:uid AND {field}=:pid FOR SHARE"
                ), params)
        plans = await self.plans.inventory(uid)
        source = next((p for p in plans if p["plan_id"] == intent.source_plan_id), None)
        if not source or source["state"] != "paired":
            raise HTTPException(409, "Kies een volledig bevestigd eigen plan.")
        setup, rules = source["setup"], source["strategy"]
        symbol, separator, quote = intent.destination.strip().upper().partition("/")
        if (not symbol.isascii() or not 2 <= len(symbol) <= 10 or not symbol.replace("-", "").isalnum()
                or symbol == setup["symbol"].upper() or (separator and not quote)):
            raise HTTPException(422, "Kies een andere doelasset.")
        market = await self._market(symbol, quote)
        if setup["setup_type"] != "dca" and market["currency"] not in {"EUR", "USD", "USDT"}:
            raise HTTPException(422, "De koersvaluta van de doelasset is niet bevestigd.")
        bots = (await self.db.execute(text("""
            SELECT id, is_active, is_live FROM bot_configs WHERE user_id=:uid AND strategy_id=:sid
            ORDER BY id
        """), {"uid": uid, "sid": source["strategy_id"]})).mappings().all()
        pending = await self.pending(uid)
        existing = [{"plan_id": p["plan_id"], "name": p["setup"]["name"],
                     "market": p["setup"].get("trading_pair") or symbol} for p in plans
                    if p["setup"]["symbol"].upper() == symbol]
        existing.extend({"draft_ref": p["draft_ref"], "name": p["document"]["setup"]["name"],
                         "market": p["document"]["destination"]} for p in pending
                        if p["document"]["setup"]["symbol"] == symbol)
        names = {p["setup"]["name"].strip().casefold() for p in plans}
        names.update(p["strategy"]["name"].strip().casefold() for p in plans
                     if p["strategy"] and p["strategy"].get("name"))
        names.update(p["document"]["setup"]["name"].casefold() for p in pending)
        root = f"{symbol} · {setup['name']}"[:72].strip()
        name = (intent.variant_name or root).strip()
        if not name or any(ord(c) < 32 for c in name):
            raise HTTPException(422, "Kies een herkenbare plannaam.")
        if intent.variant_name and name.casefold() in names:
            raise HTTPException(409, "Deze plannaam bestaat al.")
        index = 1
        while name.casefold() in names:
            index += 1
            name = f"{root} ({index})"
        try:
            doc = project(source, symbol, quote, name, intent.amount_eur)
        except (ValueError, TypeError) as exc:
            raise HTTPException(422, "Controleer eerst de voorwaarden van het bronplan.") from exc
        doc.update(
            source={"plan_id": source["plan_id"], "revision": source["revision"],
                    "strategy_id": source["strategy_id"], "name": setup["name"],
                    "market": setup["trading_pair"] or setup["symbol"],
                    "amount_eur": rules["base_amount"], "bots": [dict(b) for b in bots]},
            exact_amount_review=setup["setup_type"] == "dca",
            market=market, destination=symbol + ("/" + quote if quote else ""),
            existing=existing, executable=False,
        )
        from fastapi.encoders import jsonable_encoder
        doc = jsonable_encoder(doc)
        if doc["exact_amount_review"]:
            # The draft may have no amount yet. Commit the reviewed rule,
            # including all weights, limits and points, separately from its base.
            doc["rule_hash"] = digest(["exact-dca-v1", doc["setup"], doc["strategy"]])
        ref = ref or uuid4()
        return {"intent": intent.model_dump(), "draft_ref": str(ref),
                "proof": seal(uid, ref, intent.model_dump(), doc), "document": doc}

    async def _serialize(self, uid):
        await self.db.execute(text("SELECT pg_advisory_xact_lock(927326, :uid)"), {"uid": uid})

    async def _draft(self, uid, ref, *, lock=False):
        return (await self.db.execute(text("""
            SELECT * FROM plan_copy_drafts WHERE user_id=:uid AND draft_ref=:ref
        """ + (" FOR UPDATE" if lock else "")), {"uid": uid, "ref": ref})).mappings().one_or_none()

    async def store(self, uid: int, approval: CopyApproval):
        require_plan_write(PlanWrite.COPY, uid)
        await self._serialize(uid)
        ref = approval.draft_ref
        fingerprint = digest(approval.model_dump(exclude={"draft_ref"}))
        saved = await self._draft(uid, ref)
        if saved:
            if saved.get("discarded_at"):
                raise HTTPException(409, "Dit concept is geannuleerd. Start een nieuwe kopie.")
            if saved["review_hash"] != fingerprint:
                raise HTTPException(409, "Deze bevestiging hoort bij een andere kopie.")
            return {"draft_ref": str(ref), "document": saved["document"]}
        preview = await self.preview(uid, approval.intent, ref=ref, lock=True)
        if not hmac.compare_digest(preview["proof"], approval.proof):
            raise HTTPException(409, "Bron of doel is gewijzigd. Bekijk het voorbeeld opnieuw.")
        doc = preview["document"]
        if doc["existing"] and not approval.separate:
            raise HTTPException(409, "Open het bestaande plan of kies bewust een aparte variant.")
        await self.db.execute(text("""
            INSERT INTO plan_copy_drafts(user_id, draft_ref, review_hash, document)
            VALUES (:uid, :ref, :fingerprint, CAST(:doc AS jsonb))
        """), {"uid": uid, "ref": ref, "fingerprint": fingerprint, "doc": encode(doc)})
        return {"draft_ref": str(ref), "document": doc}

    async def discard(self, uid: int, ref: UUID):
        """Discard exactly one owner draft. Keep its replay key, never delete an actual plan."""
        require_plan_write(PlanWrite.COPY, uid)
        await self._serialize(uid)
        row = await self._draft(uid, ref, lock=True)
        if not row:
            raise HTTPException(404, "Concept niet gevonden.")
        if row["confirmed_plan_id"] is not None:
            raise HTTPException(409, "Deze kopie is al bevestigd.")
        if not row["discarded_at"]:
            await self.db.execute(text("""
                UPDATE plan_copy_drafts SET discarded_at=now(), document='{}'::jsonb
                WHERE user_id=:uid AND draft_ref=:ref AND confirmed_plan_id IS NULL
            """), {"uid": uid, "ref": ref})
        await self.db.commit()
        return {"discarded": True}

    async def confirm(self, uid: int, ref: UUID, fields: CopyConfirmation):
        require_plan_write(PlanWrite.COPY, uid)
        await self._serialize(uid)
        row = await self._draft(uid, ref, lock=True)
        if not row or row.get("discarded_at"):
            raise HTTPException(404, "Concept niet gevonden.")
        fingerprint = digest(fields.model_dump())
        if row["confirmed_plan_id"]:
            if row["confirmation_hash"] != fingerprint:
                raise HTTPException(409, "Dit concept is al bevestigd.")
            return {"plan_id": row["confirmed_plan_id"], "strategy_id": row["confirmed_strategy_id"]}
        require_plan_write(PlanWrite.DRAFT, uid)
        doc = row["document"]
        setup, strategy = dict(doc["setup"]), dict(doc["strategy"])
        if strategy["base_amount"] is not None and fields.amount_eur != strategy["base_amount"]:
            raise HTTPException(422, "Bevestig het vastgelegde bedrag.")
        strategy["base_amount"] = fields.amount_eur
        if await self._market(setup["symbol"], setup.get("quote_currency")) != doc["market"]:
            raise HTTPException(409, "Controleer de doelmarkt opnieuw.")
        if any(p["setup"]["name"].strip().casefold() == setup["name"].casefold()
               for p in await self.plans.inventory(uid)):
            raise HTTPException(409, "Deze plannaam is inmiddels bezet.")
        if fields.day is not None:
            if "Koopdag" not in doc["missing"]:
                raise HTTPException(422, "De koopdag ligt al vast.")
            key = "dca_day" if setup["dca_frequency"] == "weekly" else "dca_month_day"
            if key == "dca_day" and fields.day > 7:
                raise HTTPException(422, "Kies een weekdag van 1 t/m 7.")
            setup[key] = fields.day
        if "Koopdag" in doc["missing"] and fields.day is None:
            raise HTTPException(422, "Kies eerst de koopdag.")
        if setup["setup_type"] != "dca":
            if fields.price_currency not in {"EUR","USD","USDT"} or fields.price_currency != doc["market"]["currency"]:
                raise HTTPException(422, "Controleer de koersvaluta van de doelasset.")
            if not fields.entry or not fields.stop_loss or not fields.targets:
                raise HTTPException(422, "Vul de nieuwe marktniveaus in.")
            strategy.update(entry=fields.entry, stop_loss=fields.stop_loss, targets=fields.targets,
                            price_currency=fields.price_currency, price_currency_confirmed=True)
        elif any(x is not None for x in (fields.entry, fields.stop_loss, fields.targets, fields.price_currency)):
            raise HTTPException(422, "DCA heeft geen koersniveaus.")
        if setup["setup_type"] == "dca":
            receipt = fields.reviewed_amount
            if (not fields.confirm_exact_amount or receipt is None
                    or fields.amount_eur != receipt.amount_eur
                    or not hmac.compare_digest(receipt.rule_hash, doc.get("rule_hash", ""))):
                raise HTTPException(422, "Bevestig de nieuwe DCA-bedragregel.")
            strategy["dca_amount_semantics"] = "planned_exact"
        elif fields.confirm_exact_amount or fields.reviewed_amount is not None:
            raise HTTPException(422, "Dit is geen DCA-plan.")
        plan = await self.plans.create(uid, setup, strategy, commit=False)
        await self.db.execute(text("""
            UPDATE plan_copy_drafts SET confirmed_plan_id=:pid, confirmed_strategy_id=:sid,
                confirmation_hash=:hash WHERE user_id=:uid AND draft_ref=:ref
        """), {"uid": uid, "ref": ref, "pid": plan["plan_id"], "sid": plan["strategy_id"], "hash": fingerprint})
        await self.db.commit()
        await self.plans.after_create(uid, plan["strategy"])
        return {"plan_id": plan["plan_id"], "strategy_id": plan["strategy_id"]}
