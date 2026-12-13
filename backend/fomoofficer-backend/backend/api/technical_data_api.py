import logging
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Depends, Request, Query

from sqlalchemy.ext.asyncio import AsyncSession
from backend.infrastructure.database import get_db
from backend.utils.auth_utils import get_current_user

from backend.schemas.technical_data_schema import (
    TechnicalDataResponse,
    TechnicalIndicatorConfig,
    TechnicalIndicatorRuleResponse,
    TechnicalIndicatorHistoryResponse,
    TechnicalIndicatorPreferenceResponse,
    TechnicalIndicatorPreferenceUpdate,
    TechnicalIndicatorPreferenceItem,
)
from backend.services.technical_data_service import TechnicalDataService
from backend.infrastructure.repositories.technical_data_repository import TechnicalDataRepository
from backend.services.asset_catalog_service import AssetCatalogService
from backend.services.indicator_score_refresh_service import queue_indicator_score_refresh
from backend.domain.exact_market_technical import calculate_exact_market_technical

logger = logging.getLogger(__name__)

router = APIRouter()
logger.info("🚀 technical_data_api.py geladen — asynchrone Clean Architecture.")


# ===============================================================
# 📄 GET — ALLE TECHNISCHE DATA
# ===============================================================
@router.get("/technical_data", response_model=List[TechnicalDataResponse])
async def get_technical_data(
    symbol: str = Query(...),
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    try:
        user_id = current_user["id"]
        repo = TechnicalDataRepository(session)
        rows = await repo.get_latest_for_user(user_id, symbol=symbol)
        return [
            TechnicalDataResponse(
                indicator=r.indicator,
                waarde=float(r.value) if r.value is not None else 0.0,
                score=float(r.score) if r.score is not None else 0.0,
                advies=r.advies or "–",
                uitleg=r.uitleg or "–",
                timestamp=r.timestamp
            )
            for r in rows
        ]
    except Exception as e:
        logger.error(f"❌ Technical API error (get_technical_data): {e}")
        return []


# ===============================================================
# ➕ POST — Technische indicator toevoegen (ONBOARDING)
# ===============================================================
@router.post("/technical_data")
async def add_technical_indicator(
    request: Request,
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    logger.info("📐 [add] Technische indicator toevoegen via Service...")
    data = await request.json()
    user_id = current_user["id"]
    name_raw = data.get("indicator")
    symbol = data.get("symbol") or "BTC"

    if not name_raw:
        raise HTTPException(400, "❌ 'indicator' is verplicht.")

    service = TechnicalDataService(session)
    try:
        # Dit voert validation, external call, duplicate checking en scoring uit
        result = await service.add_technical_indicator(name_raw, user_id, symbol=symbol)
        # Commit manually if auto-commit not configured in router middleware properly
        await session.commit()
        queue_indicator_score_refresh(int(user_id), symbol)
        if str(name_raw or "").strip().lower() == "rsi":
            try:
                from backend.celery_task.celery_app import celery_app
                celery_app.send_task(
                    "backend.celery_task.indicator_history_task.bootstrap_indicator_histories",
                    kwargs={"user_id": int(user_id), "symbol": str(symbol).upper(),
                            "category": "technical", "indicator": "rsi"},
                )
            except Exception:
                logger.warning("RSI history queued for periodic retry", exc_info=True)
        return result

    except ValueError as ve:
        # Expected business logic errors
        if str(ve) == "indicator_score_rules_unavailable":
            raise HTTPException(422, "Voor deze indicator ontbreekt een scoreregel. Kies eerst een eigen scoreregel.")
        if "al toegevoegd" in str(ve):
            raise HTTPException(409, str(ve))
        elif "niet gevonden" in str(ve):
            raise HTTPException(404, str(ve))
        else:
            raise HTTPException(500, str(ve))
    except Exception as e:
        logger.error(f"❌ [add_technical_indicator] {e}", exc_info=True)
        await session.rollback()
        raise HTTPException(status_code=500, detail=f"Fout bij toevoegen indicator: {e}")


# ===============================================================
# 📅 DAY — fallback
# ===============================================================
@router.get("/technical_data/day", response_model=List[TechnicalDataResponse])
async def get_latest_day_data(
    symbol: str = "BTC",
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    try:
        user_id = current_user["id"]
        repo = TechnicalDataRepository(session)
        rows = await repo.get_day_data(user_id, symbol=symbol)
        
        return [
            TechnicalDataResponse(
                indicator=r.indicator,
                waarde=float(r.value) if r.value is not None else 0.0,
                score=float(r.score) if r.score is not None else 0.0,
                advies=r.advies or "–",
                uitleg=r.uitleg or "–",
                timestamp=r.timestamp
            )
            for r in rows
        ]
    except Exception as e:
        logger.error(f"❌ Technical API error (get_latest_day_data): {e}")
        return []


# ===============================================================
# WEEK / MONTH / QUARTER
# ===============================================================
@router.get("/technical_data/week", response_model=List[TechnicalDataResponse])
async def get_technical_week_data(
    symbol: str = "BTC",
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    try:
        user_id = current_user["id"]
        repo = TechnicalDataRepository(session)
        rows = await repo.get_week_data(user_id, symbol=symbol)
        return [
            TechnicalDataResponse(
                indicator=r.indicator,
                waarde=float(r.value) if r.value is not None else 0.0,
                score=float(r.score) if r.score is not None else 0.0,
                advies=r.advies or "–",
                uitleg=r.uitleg or "–",
                timestamp=r.timestamp
            )
            for r in rows
        ]
    except Exception as e:
        logger.error(f"❌ Technical API error (get_technical_week_data): {e}")
        return []


@router.get("/technical_data/month", response_model=List[TechnicalDataResponse])
async def get_technical_month_data(
    symbol: str = "BTC",
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    try:
        user_id = current_user["id"]
        repo = TechnicalDataRepository(session)
        rows = await repo.get_month_data(user_id, symbol=symbol)
        return [
            TechnicalDataResponse(
                indicator=r.indicator,
                waarde=float(r.value) if r.value is not None else 0.0,
                score=float(r.score) if r.score is not None else 0.0,
                advies=r.advies or "–",
                uitleg=r.uitleg or "–",
                timestamp=r.timestamp
            )
            for r in rows
        ]
    except Exception as e:
        logger.error(f"❌ Technical API error (get_technical_month_data): {e}")
        return []


@router.get("/technical_data/quarter", response_model=List[TechnicalDataResponse])
async def get_technical_quarter_data(
    symbol: str = "BTC",
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    try:
        user_id = current_user["id"]
        repo = TechnicalDataRepository(session)
        rows = await repo.get_quarter_data(user_id, symbol=symbol)
        return [
            TechnicalDataResponse(
                indicator=r.indicator,
                waarde=float(r.value) if r.value is not None else 0.0,
                score=float(r.score) if r.score is not None else 0.0,
                advies=r.advies or "–",
                uitleg=r.uitleg or "–",
                timestamp=r.timestamp
            )
            for r in rows
        ]
    except Exception as e:
        logger.error(f"❌ Technical API error (get_technical_quarter_data): {e}")
        return []


# ===============================================================
# DELETE
# ===============================================================
@router.delete("/technical_data/{indicator}")
async def delete_technical_indicator(
    indicator: str,
    symbol: str = Query(...),
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    user_id = current_user["id"]
    service = TechnicalDataService(session)
    deleted = await service.delete_indicator(indicator, user_id, symbol=symbol)
    await session.commit()
    queue_indicator_score_refresh(int(user_id), symbol)

    return {
        "message": f"Indicator '{indicator}' verwijderd.",
        "deleted_rows": deleted
    }


# ===============================================================
# DROPDOWN LIST
# ===============================================================
@router.get("/technical/indicators", response_model=List[TechnicalIndicatorConfig])
async def get_all_indicators(session: AsyncSession = Depends(get_db)):
    service = TechnicalDataService(session)
    return await service.get_all_indicators()


# ===============================================================
# SCORING RULES OPHALEN
# ===============================================================
@router.get("/technical_indicator_rules/{indicator_name}", response_model=List[TechnicalIndicatorRuleResponse])
async def get_rules_for_indicator(
    indicator_name: str,
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    user_id = current_user["id"]
    repo = TechnicalDataRepository(session)
    rows = await repo.get_rules_for_indicator(indicator_name, user_id)
    return rows

# ===============================================================
# 📈 HISTORY OPHALEN (Sparklines)
# ===============================================================
@router.get("/technical/history/{indicator_name}", response_model=List[TechnicalIndicatorHistoryResponse])
async def get_indicator_history(
    indicator_name: str,
    symbol: str = "BTC",
    limit: int = Query(30, ge=1, le=500),
    market_id: Optional[int] = Query(None, ge=1),
    hours: Optional[int] = Query(None, ge=1, le=2160),
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    user_id = current_user["id"]
    repo = TechnicalDataRepository(session)
    normalized_symbol = symbol.upper()
    normalized_indicator = indicator_name.lower()
    rows = await repo.get_indicator_history(
        indicator_name, user_id, symbol=normalized_symbol, limit=limit,
        market_id=market_id, hours=hours,
    )
    candle_prices = (
        await repo.get_candle_prices_for_history(market_id, rows[0].source_observed_at, rows[-1].source_observed_at)
        if market_id is not None and rows and normalized_indicator in {"ma_50", "ma_200"}
        else {}
    )
    stored = [
        TechnicalIndicatorHistoryResponse(
            value=float(r.value),
            timestamp=r.source_observed_at,
            reference_price=(candle_prices.get(r.source_observed_at.date()) / float(r.value)
                             if candle_prices.get(r.source_observed_at.date()) and float(r.value) > 0 else None),
        )
        for r in rows
    ]
    if market_id is None or hours is None or normalized_indicator not in {
        "rsi", "ma_50", "ma_200", "ema_20_gap_pct", "ema_50_gap_pct",
        "macd_hist_pct", "atr_pct", "adx",
    }:
        return stored

    candles = await repo.get_completed_candles_for_history(market_id, normalized_symbol, hours)
    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=hours)
    by_day = {point.timestamp.date(): point for point in stored}
    for index, candle in enumerate(candles):
        observed_at = candle["observed_at"]
        if observed_at < cutoff:
            continue
        value = calculate_exact_market_technical(candles[:index + 1]).get(normalized_indicator)
        if value is None:
            continue
        by_day[observed_at.date()] = TechnicalIndicatorHistoryResponse(
            value=value,
            timestamp=observed_at,
            reference_price=(float(candle["close"]) / value
                             if normalized_indicator in {"ma_50", "ma_200"} and value > 0 else None),
        )
    return sorted(by_day.values(), key=lambda point: point.timestamp)[-limit:]


@router.get("/indicator/history/{category}/{indicator_name}", response_model=List[TechnicalIndicatorHistoryResponse])
async def get_market_or_macro_indicator_history(
    category: str,
    indicator_name: str,
    symbol: str = Query(..., min_length=1),
    market_id: Optional[int] = Query(None, ge=1),
    hours: int = Query(168, ge=1, le=2160),
    limit: int = Query(500, ge=1, le=500),
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    if category not in {"market", "macro"}:
        raise HTTPException(404, "indicator_category_not_found")
    rows = await TechnicalDataRepository(session).get_non_technical_history(
        category, indicator_name.strip().lower(), current_user["id"],
        symbol.strip().upper(), market_id, hours, limit,
    )
    return [TechnicalIndicatorHistoryResponse(**row) for row in rows]


@router.get("/technical/preferences", response_model=TechnicalIndicatorPreferenceResponse)
async def get_technical_preferences(
    symbol: str = Query(...),
    asset_class: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    user_id = current_user["id"]
    service = TechnicalDataService(session)
    resolved = await service.resolve_effective_preferences(
        user_id,
        symbol=symbol,
        asset_class=asset_class,
    )

    return TechnicalIndicatorPreferenceResponse(
        scope=resolved["scope"],
        symbol=resolved["symbol"],
        asset_class=resolved["asset_class"],
        indicators=[
            TechnicalIndicatorPreferenceItem(
                indicator=row.indicator,
                priority=int(row.priority or 100),
            )
            for row in resolved["rows"]
        ],
    )


@router.put("/technical/preferences", response_model=TechnicalIndicatorPreferenceResponse)
async def put_technical_preferences(
    payload: TechnicalIndicatorPreferenceUpdate,
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    user_id = current_user["id"]
    repo = TechnicalDataRepository(session)

    normalized_symbol = str(payload.symbol or "").strip().upper() or None
    if normalized_symbol is None:
        raise HTTPException(status_code=400, detail="symbol is required for personal indicator preferences")
    asset_class = str(payload.asset_class or "").strip().lower() or None
    if normalized_symbol and not asset_class:
        asset = await AssetCatalogService(session).get_asset(normalized_symbol)
        asset_class = asset.get("asset_class")

    normalized_items = []
    for item in payload.indicators:
        indicator = str(item.indicator or "").strip().lower()
        if not indicator:
            continue
        normalized_items.append((indicator, int(item.priority or 100)))

    await repo.replace_scope_configs(
        user_id,
        normalized_items,
        symbol=normalized_symbol,
        asset_class=asset_class,
    )
    await session.commit()
    queue_indicator_score_refresh(int(user_id), normalized_symbol)

    if "rsi" in {name for name, _ in normalized_items}:
        try:
            from backend.celery_task.celery_app import celery_app
            celery_app.send_task(
                "backend.celery_task.indicator_history_task.bootstrap_indicator_histories",
                kwargs={"user_id": int(user_id), "symbol": normalized_symbol,
                        "category": "technical", "indicator": "rsi"},
            )
        except Exception:
            logger.warning("RSI history queued for periodic retry", exc_info=True)

    rows = await repo.list_scope_configs(
        user_id,
        symbol=normalized_symbol,
        asset_class=asset_class,
    )
    return TechnicalIndicatorPreferenceResponse(
        scope="symbol_override" if normalized_symbol else ("asset_class_override" if asset_class else "default"),
        symbol=normalized_symbol,
        asset_class=asset_class,
        indicators=[
            TechnicalIndicatorPreferenceItem(
                indicator=row.indicator,
                priority=int(row.priority or 100),
            )
            for row in rows
        ],
    )


@router.post("/technical/preferences/sync")
async def sync_technical_preferences_for_symbol(
    symbol: str = Query(...),
    reset_existing: bool = Query(False),
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    user_id = current_user["id"]
    service = TechnicalDataService(session)
    result = await service.sync_effective_indicators(user_id, symbol, reset_existing=reset_existing)
    await session.commit()
    return result


@router.post("/technical/preferences/bootstrap", response_model=TechnicalIndicatorPreferenceResponse)
async def bootstrap_technical_preferences(
    symbol: str = Query(...),
    asset_class: Optional[str] = Query(None),
    scope: str = Query("symbol"),
    preset: str = Query("recommended"),
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    user_id = current_user["id"]
    service = TechnicalDataService(session)

    try:
        result = await service.bootstrap_preferences(
            user_id,
            symbol=symbol,
            asset_class=asset_class,
            scope=scope,
            preset=preset,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    await session.commit()
    return TechnicalIndicatorPreferenceResponse(
        scope=result["scope"],
        symbol=result["symbol"],
        asset_class=result["asset_class"],
        indicators=[
            TechnicalIndicatorPreferenceItem(
                indicator=row.indicator,
                priority=int(row.priority or 100),
            )
            for row in result["rows"]
        ],
    )
