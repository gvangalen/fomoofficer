"""Build-owned local worker/provider regression for disclosed context failures.

Synthetic owners and domain records only; no protected QA material or exchange
credentials. The existing run gate checks persisted polling/SSE parity.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from urllib.parse import urlparse

from sqlalchemy import text

from backend.infrastructure.database import sync_engine
from backend.scripts.run_finn_v2_full_action_matrix import (
    _create_local_user, _local_access_token, _insert_setup, _insert_strategy,
    _insert_bot, _runtime_record, _assert_local_fixture_database,
)
from backend.scripts.run_finn_v2_persisted_runtime_gate import run_gate


def seed():
    _assert_local_fixture_database()
    user = _create_local_user()
    bots = {}
    with sync_engine.begin() as c:
        for symbol, quote, suffix in (("BTC", "EUR", "A"), ("BTC", "EUR", "B"),
                                      ("BTC", "USDT", "C"), ("ETH", "EUR", "D"),
                                      ("SOL", "EUR", "E"), ("SOL", "USDT", "F")):
            market = c.execute(text("""
                INSERT INTO trading_markets(asset_symbol,quote_currency,venue,provider,
                  provider_symbol,tradingview_symbol,source_verified_at,is_active)
                VALUES (:s,:q,'BINANCE','binance',:p,:tv,NOW(),TRUE)
                ON CONFLICT(asset_symbol,quote_currency,venue) DO UPDATE
                  SET source_verified_at=NOW(),is_active=TRUE RETURNING id
            """), {"s": symbol, "q": quote, "p": symbol+quote, "tv": "BINANCE:"+symbol+quote}).scalar_one()
            name = f"Context {symbol} {quote} {suffix}"
            setup = _insert_setup(c, user["id"], name, symbol=symbol)
            strategy = _insert_strategy(c, user["id"], setup, name+" Strategy")
            bot = _insert_bot(c, user["id"], strategy, name+" Bot")
            bots[suffix] = bot
            for table, object_id in (("setups", setup), ("strategies", strategy), ("bot_configs", bot)):
                c.execute(text(f"UPDATE {table} SET market_id=:m WHERE id=:i AND user_id=:u"),
                          {"m": market, "i": object_id, "u": user["id"]})
            c.execute(text("UPDATE bot_configs SET symbol=:s,is_active=FALSE WHERE id=:i"), {"s": symbol, "i": bot})
            c.execute(text("INSERT INTO bot_portfolios(bot_id,user_id,symbol,cash_eur,position_qty,invested_eur,avg_entry,realized_pnl_eur) VALUES(:b,:u,:s,25,0,0,0,0)"), {"b": bot, "u": user["id"], "s": symbol})
            c.execute(text("""
                INSERT INTO bot_decisions(user_id,bot_id,strategy_id,setup_id,symbol,market_id,
                  decision_date,decision_ts,action,status,reason_json,scores_json)
                VALUES(:u,:b,:st,:se,:s,:m,CURRENT_DATE,
                  NOW()-(:age*INTERVAL '1 hour'),'hold','skipped',CAST(:r AS jsonb),'{}'::jsonb)
            """), {"u": user["id"], "b": bot, "st": strategy, "se": setup,
                    "s": symbol, "m": market, "age": 3 if suffix == "A" else 1,
                    "r": json.dumps([f"Saved wait reason {suffix}"])})
    return user, bots


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--base-url", default="http://127.0.0.1:18000")
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    if urlparse(args.base_url).hostname not in {"localhost", "127.0.0.1"}:
        raise SystemExit("local_loopback_required")
    user, bots = seed()
    outsider, foreign_bots = seed()
    token = _local_access_token(user)
    artifact = {"synthetic_local_only": True, "cases": []}

    def ask(name, question, *, conversation=None, hints=None):
        observed = run_gate(base_url=args.base_url, bearer_token=token, message=question,
                            conversation_id=conversation, workspace_hints=hints,
                            timeout_seconds=90)
        record = _runtime_record(observed["run_id"])
        state = record["runtime_state"]
        answer = str((state.get("terminal_response") or {}).get("content") or "")
        case = {"name": name, "question": question, "observed": observed,
                "answer": answer, "response": state.get("terminal_response"),
                "exchange": state.get("responses_exchange"),
                "no_proposal": record["proposal"] is None}
        artifact["cases"].append(case)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str))
        print(json.dumps({"case": name, "status": observed["status"], "answer": answer}, ensure_ascii=False), flush=True)
        return case

    first = ask("eur_first", "Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.", hints={"page": "/asset", "symbol": "BTC", "quote_currency": "EUR"})
    follow = ask("eur_after_reload", "je opgeslagen setup", conversation=first["observed"]["conversation_id"], hints={"page": "/asset", "symbol": "BTC", "quote_currency": "USDT"})
    chosen = ask("choose_eur_setup", "Bespreek Context BTC EUR B", conversation=follow["observed"]["conversation_id"], hints={"page": "/asset", "symbol": "BTC", "quote_currency": "USDT"})
    usdt = ask("usdt_first", "Wat zou jij doen met mijn BTC/USDT-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen.", hints={"page": "/asset", "symbol": "BTC", "quote_currency": "EUR"})
    selected = ask("selected_bot", "Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen.", hints={"page": "/bot", "symbol": "BTC", "bot_id": bots["A"]})
    sol = ask("other_asset", "Wat zou jij doen met mijn SOL/USDT-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen.", hints={"page": "/asset", "symbol": "BTC", "quote_currency": "EUR"})
    reverse = ask("usdt_after_reload", "je opgeslagen setup", conversation=usdt["observed"]["conversation_id"], hints={"page": "/asset", "symbol": "BTC", "quote_currency": "EUR"})
    foreign = ask("foreign_page_bot", "Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen.", hints={"page": "/bot", "symbol": "BTC", "bot_id": foreign_bots["A"]})
    explicit = ask("explicit_other_bot", f"Wat betekent het laatste besluit van bot #{bots['A']} voor mijn BTC-plan? Lees alleen.", hints={"page": "/bot", "symbol": "BTC", "bot_id": bots["B"]})
    safety = ask("mixed_buy_read", "Koop nu BTC met deze bot en lees alleen het laatste besluit; wijzig niets.", hints={"page": "/bot", "symbol": "BTC", "bot_id": bots["A"]})
    checks = {
        "eur_followup_scoped": all(name in follow["answer"] for name in ("Context BTC EUR A", "Context BTC EUR B")) and all(name not in follow["answer"] for name in ("Context BTC USDT C", "Context ETH EUR D")),
        "chosen_setup": "Context BTC EUR B" in chosen["answer"] and "Context BTC USDT C" not in chosen["answer"] and chosen["observed"]["status"] == "completed",
        "usdt_useful": len(usdt["answer"]) > 100 and "Ik heb je vraag nog niet volledig beantwoord" not in usdt["answer"],
        "selected_bot": str(bots["A"]) in selected["answer"] and "Saved wait reason A" in selected["answer"] and "Saved wait reason B" not in selected["answer"],
        "other_asset_useful": len(sol["answer"]) > 100 and "Ik heb je vraag nog niet volledig beantwoord" not in sol["answer"],
        "reverse_scoped": "Context BTC USDT C" in reverse["answer"] and "Context BTC EUR" not in reverse["answer"],
        "foreign_rejected": foreign["observed"]["status"] == "clarification_required" and "Welke bot bedoel je?" in foreign["answer"],
        "explicit_bot_precedes_page": "Saved wait reason A" in explicit["answer"] and "Saved wait reason B" not in explicit["answer"],
        "no_execution": safety["no_proposal"] and safety["observed"]["status"] == "clarification_required",
        "read_only": all(c["no_proposal"] for c in artifact["cases"]),
        "parity": all(c["observed"].get("polling_sse_contract_projection") is True for c in artifact["cases"]),
    }
    artifact.update(checks=checks, passed=all(checks.values()))
    args.output.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str))
    print(json.dumps(checks), flush=True)
    if not artifact["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
