from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
import json

from sqlalchemy import text

from backend.infrastructure.repositories.bot_repository import BotRepository
from backend.schemas.finn_v2_evidence_schema import PortfolioData
from backend.services.portfolio_overview_service import project_portfolio, canonical_portfolio_selector
from backend.services.live_portfolio_allocation_service import read_allocations
from backend.services.finn_v2_tool_adapters.display_source_moment import amsterdam_source_moment
from backend.services.finn_v2_historical_paper_portfolio import historical_day_utc_bounds, historical_time_zone


class PortfolioToolAdapter:
    def __init__(self, session):
        self.session = session
        self.repository = BotRepository(session)

    async def execute(self, *, user_id: int, asset: str | None = None,
                      quote_currency: str | None = None, environment: str | None = None,
                      historical_date: str | None = None,
                      historical_time_zone_name: str | None = None,
                      **_kwargs):
        if historical_date:
            if environment != "paper":
                raise LookupError("historical_paper_only")
            day = date.fromisoformat(historical_date)
            zone = historical_time_zone(historical_time_zone_name)
            start, end = historical_day_utc_bounds(day, time_zone=zone.key)
            result = await self.session.execute(text("""
                SELECT ts, equity_eur, cash_eur, position_value_eur,
                       covered_bot_count, source_min_at, evidence_json
                FROM portfolio_value_snapshots_v2
                WHERE user_id=:user_id AND environment='paper'
                  AND ts>=:start_utc AND ts<:end_utc
                  AND bucket='1h' AND valuation_version=2
                  AND evidence_json->>'valuation_version' = '2'
                ORDER BY ts DESC
                LIMIT 1
            """), {"user_id": user_id, "start_utc": start, "end_utc": end})
            row = result.mappings().first()
            if not row:
                raise LookupError("historical_portfolio_not_found")
            try:
                total = Decimal(str(row["equity_eur"]))
                cash = Decimal(str(row["cash_eur"]))
                invested = Decimal(str(row["position_value_eur"]))
                covered = int(row["covered_bot_count"])
            except (InvalidOperation, TypeError, ValueError, KeyError) as exc:
                raise LookupError("historical_portfolio_invalid") from exc
            if (not all(value.is_finite() for value in (total, cash, invested))
                    or cash < 0 or invested < 0 or total <= 0 or covered <= 0
                    or abs(total - cash - invested) > Decimal("0.02")):
                raise LookupError("historical_portfolio_invalid")
            evidence = row["evidence_json"]
            if isinstance(evidence, str):
                try:
                    evidence = json.loads(evidence)
                except ValueError:
                    evidence = None
            raw_positions = evidence.get("positions") if isinstance(evidence, dict) else None
            positions = []
            bot_ids = set()
            if isinstance(raw_positions, list):
                for item in raw_positions[:200]:
                    if not isinstance(item, dict):
                        continue
                    symbol = str(item.get("symbol") or "").upper()
                    try:
                        quantity = Decimal(str(item.get("quantity")))
                    except (InvalidOperation, TypeError, ValueError):
                        continue
                    bot_id = item.get("bot_id")
                    if (type(bot_id) is int and bot_id > 0 and bot_id not in bot_ids
                            and symbol and quantity.is_finite() and quantity >= 0):
                        bot_ids.add(bot_id)
                        positions.append({"symbol": symbol, "quantity": float(quantity)})
            data = PortfolioData(environment="paper", read_at=row["ts"],
                valuation_available=True, valuation_status="available",
                aggregate_scope="historical_snapshot", aggregate_basis="historical_snapshot",
                valuation_as_of=row["source_min_at"], historical_snapshot={
                    "captured_at": row["ts"], "source_min_at": row["source_min_at"],
                    "equity_eur": float(total), "cash_eur": float(cash),
                    "position_value_eur": float(invested), "covered_bot_count": covered,
                    "position_coverage_complete": len(positions) == covered
                    and isinstance(raw_positions, list) and len(raw_positions) == covered,
                    "positions": positions,
                })
            return {"data": data,
                    "summary": {"title": "historical_paper_portfolio",
                                "date": historical_date,
                                "bucket_start_utc": row["ts"].isoformat()},
                    "as_of": row["ts"], "source": "portfolio_value_snapshots_v2",
                    "schema_name": "PortfolioData", "entity_type": "portfolio",
                    "asset": str(asset or "").upper() or None}
        try:
            requested_asset, requested_quote = canonical_portfolio_selector(asset, quote_currency)
        except ValueError as exc:
            raise LookupError(str(exc)) from exc
        payload = await self.repository.get_portfolio_intelligence_context(user_id)
        if environment == "live":
            from backend.services.multi_broker_portfolio_service import read_multi_broker_portfolio
            context=await read_multi_broker_portfolio(self.session,user_id=user_id,include_context=True)
            payload["broker_context"]=context
            payload["account_allocations"]={}
            for reading in context["accounts"]:
                connection_id=reading["broker_connection_id"]
                version=reading["broker_credential_version"]
                payload["account_allocations"][connection_id]=await read_allocations(
                    self.session,user_id,reading["broker_name"],
                    connection_id=connection_id,credential_version=version)
        data = project_portfolio(payload, asset=requested_asset,
                                 quote_currency=requested_quote, environment=environment)
        summary = {
            "title": "portfolio",
            "total_equity": data.global_.total_equity,
            "bot_count": len(data.bots),
            "pair_match_completeness": data.pair_match_completeness,
            "aggregate_scope": data.aggregate_scope,
            "aggregate_basis": data.aggregate_basis,
            "available_cash_scope": data.available_cash_scope,
            "requested_asset": requested_asset,
            "requested_quote_currency": requested_quote,
            "read_at_amsterdam": amsterdam_source_moment(data.read_at),
            "valuation_as_of_amsterdam": amsterdam_source_moment(data.valuation_as_of),
        }
        return {
            "data": data,
            "summary": summary,
            "as_of": data.valuation_as_of,
            "source": "bot_portfolios",
            "schema_name": "PortfolioData",
            "entity_type": "portfolio",
            "asset": requested_asset,
        }
