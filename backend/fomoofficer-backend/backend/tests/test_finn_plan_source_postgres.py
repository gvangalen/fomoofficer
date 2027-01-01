"""Real PostgreSQL: same-instrument siblings, owner, market, identity and time scopes."""
import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from backend.infrastructure.repositories.bot_repository import BotRepository
from backend.infrastructure.repositories.strategy_repository import StrategyRepository
from backend.tests.test_broker_account_identity_postgres import lab  # noqa: F401


def test_exact_bot_source_ledger_and_attested_curve(lab):
    # All relations are transaction-local and disposable even in the opt-in lab.
    _, _schema, dsn, *_ = lab

    async def verify():
        engine = create_async_engine(dsn.replace("postgresql://", "postgresql+asyncpg://", 1))
        try:
            async with engine.begin() as conn:
                async def sql(stmt):
                    return await conn.execute(text(stmt))

                for schema in (
                    "bot_configs (id int,user_id int,strategy_id int,is_active bool,is_live bool,"
                    "market_id int,last_run timestamp,broker_connection_id int,broker_credential_version int,mode text,cadence text,risk_profile text)",
                    "setups (id int, user_id int,market_id int)",
                    "strategies (id int,user_id int,setup_id int,market_id int)",
                    "bot_decisions (id int,user_id int,bot_id int,strategy_id int,setup_id int,market_id int,"
                    "action text,decision_kind text DEFAULT 'assessment',status text,decision_ts timestamp,"
                    "scores_json jsonb,reason_json jsonb)",
                    "broker_accounts (id int, user_id int, region text, broker_name text)",
                    "exchange_keys (id int, user_id int, broker_connection_id int, credential_version int)",
                    "bot_orders (id int,user_id int,bot_id int,market_id int,decision_id int,side text,status text,"
                    "executed_qty numeric,execution_environment text,broker_connection_id int,"
                    "broker_credential_version int,exchange_order_id text,broker_credential_id int,broker_region text,exchange_name text)",
                    "bot_ledger (id int,user_id int,bot_id int,market_id int,order_id int,decision_id int,"
                    "entry_type text,qty_delta numeric,ts timestamp)",
                    "bot_executions (id int, bot_order_id int, user_id int, status text, filled_qty numeric)",
                ):
                    await sql("CREATE TEMP TABLE " + schema + " ON COMMIT DROP")
                await sql("INSERT INTO setups VALUES (17,5,81),(18,5,81)")
                await sql("INSERT INTO strategies VALUES (13,5,17,81),(14,5,18,81)")
                await sql("INSERT INTO bot_configs VALUES (21,5,13,FALSE,FALSE,81,'2026-01-03',8,3,'manual','daily','balanced')")
                await sql("INSERT INTO bot_decisions (id,user_id,bot_id,strategy_id,setup_id,market_id,action) VALUES (1,5,21,13,17,81,'buy'),(2,5,21,14,18,81,'buy'),(3,5,21,13,17,81,'sell')")
                repo = BotRepository(conn)

                async def read(**overrides):
                    args = dict(user_id=5, bot_id=21, strategy_id=13, setup_id=17, market_id=81, live=False)
                    return await repo.get_plan_execution_observation(**{**args, **overrides})

                assert (await read())["fill_state"] is None
                for other in ({"user_id": 6}, {"bot_id": 22}, {"setup_id": 18}, {"strategy_id": 14},
                              {"market_id": 82}, {"live": True}):
                    assert await read(**other) is None
                await sql("""INSERT INTO bot_orders VALUES
                    (1,5,21,81,1,'buy','filled',2,'paper',NULL,NULL,NULL,NULL,NULL,NULL),
                    (2,5,21,81,3,'sell','filled',1,'live',8,3,'synthetic',39,'eu','test'),
                    (3,5,21,81,1,'buy','filled',2,'paper',NULL,NULL,NULL,NULL,NULL,NULL)""")
                await sql("""INSERT INTO bot_executions VALUES
                    (2,1,5,'filled',2),(3,2,5,'filled',1),(1,3,5,'filled',2)""")
                assert (await read())["fill_state"] is None  # orders alone have no ledger clock
                await sql("""INSERT INTO bot_ledger VALUES
                    (4,5,21,81,1,NULL,'execute',2,'2026-01-02'),
                    (8,5,21,81,2,3,'execute',-1,'2026-01-03'),
                    (9,5,21,81,3,1,'execute',2,'2026-01-01'),
                    (10,6,21,81,1,1,'execute',2,'2026-01-04'),
                    (11,5,22,81,1,1,'execute',2,'2026-01-04'),
                    (12,5,21,81,1,1,'funding',2,'2026-01-05')""")
                blocked = await read()
                assert blocked["fill_state"] == "unverified"  # environment conflict still wins on the latest row
                assert blocked["recorded_at"] is None
                assert blocked["preceding_verified_at"].day == 2 and blocked["preceding_verified_side"] == "buy"
                assert blocked["preceding_verified_state"] == "filled"
                await sql("UPDATE bot_ledger SET qty_delta=3 WHERE id=4")
                assert (await read())["preceding_verified_at"].day == 1
                await sql("UPDATE bot_ledger SET qty_delta=3 WHERE id=9")
                assert (await read())["preceding_verified_at"] is None
                await sql("UPDATE bot_ledger SET qty_delta=2 WHERE id IN (4,9)")
                await sql("UPDATE bot_orders SET decision_id=NULL, execution_environment='paper' WHERE id=2")
                await sql("UPDATE bot_ledger SET decision_id=NULL WHERE id=8")
                evidence = await read()
                assert evidence["unbound_paper_side"] == "sell" and evidence["unbound_paper_at"].day == 3
                await sql("""INSERT INTO bot_ledger
                    SELECT n,5,21,81,NULL,NULL,'execute',1,'2026-01-05'
                    FROM generate_series(100,354) n""")
                near = await read()
                assert near["unbound_paper_at"].day == 3 and near["preceding_verified_at"] is None
                await sql("INSERT INTO bot_ledger VALUES (355,5,21,81,NULL,NULL,'execute',1,'2026-01-05')")
                outside = await read()
                assert outside["unbound_paper_at"] is None and outside["preceding_verified_at"] is None
                assert outside["fill_state"] == "unverified"
                await sql("DELETE FROM bot_ledger WHERE id BETWEEN 100 AND 355")
                assert evidence["fill_state"] == "unverified" and evidence["preceding_verified_at"].day == 2
                assert "unbound_paper_side" in evidence
                single, = await repo.get_plan_execution_observations(user_id=5, bot_ids=[21])
                assert single["unbound_paper_at"] is None and single["preceding_verified_at"] is None
                for field, invalid, valid in (
                    ("user_id", 9, 5), ("market_id", 17, 81), ("bot_id", 25, 21),
                    ("decision_id", 1, "NULL"), ("qty_delta", -2, -1), ("qty_delta", 1, -1),
                ):
                    await sql(f"UPDATE bot_ledger SET {field}={invalid} WHERE id=8")
                    assert (await read())["unbound_paper_at"] is None
                    await sql(f"UPDATE bot_ledger SET {field}={valid} WHERE id=8")
                await sql("UPDATE bot_orders SET decision_id=3, execution_environment='live' WHERE id=2")
                await sql("UPDATE bot_ledger SET decision_id=3,ts='2025-12-24' WHERE id=8")
                row = await read()
                from backend.services.finn_v2_bot_snapshot import attach_bot_snapshots
                attached = dict(bot_id=21, strategy_id=13, setup_id=17, market_id=81,
                                is_live=False, is_active=False, saved_pair_identity="verified",
                                linked_plan_pair_status="verified")
                unrelated = {**attached, "bot_id": 22}
                await attach_bot_snapshots(repo, 5, "read_portfolio", {"bots": [attached, unrelated]})
                assert "bot_snapshot" not in unrelated
                observation = attached.pop("bot_snapshot")
                assert observation["operational_status"] == "paused"
                assert observation["read_clock"]["zone_verified"] is True
                assert observation["last_execution"]["side"] == "buy"
                assert observation["last_execution"]["booking_clock"]["zone_verified"] is False
                await attach_bot_snapshots(repo, 6, "read_portfolio", {"bots": [attached]})
                assert "bot_snapshot" not in attached
                assert row["recorded_at"].day == 2 and row["side"] == "buy"
                assert row["observed_at"].tzinfo and row["last_run"].day == 3 and not row["is_active"]
                assert row["fill_state"] == "filled"
                assert row["mode"] == "manual" and row["cadence"] == "daily"
                await sql("UPDATE bot_ledger SET decision_id=2 WHERE id=4")
                assert (await read())["fill_state"] == "unverified"
                await sql("UPDATE bot_ledger SET decision_id=NULL WHERE id=4")
                await sql("UPDATE bot_decisions SET decision_ts='2026-01-03' WHERE id=1")
                decision = await repo.get_latest_bot_decision(5, 21)
                assert decision["saved_environment"] == "paper"
                await sql("UPDATE bot_orders SET execution_environment='live' WHERE id=3")
                assert (await repo.get_latest_bot_decision(5, 21))["saved_environment"] == "conflict"
                await sql("UPDATE bot_orders SET execution_environment=NULL WHERE id=3")
                assert (await repo.get_latest_bot_decision(5, 21))["saved_environment"] == "conflict"
                await sql("UPDATE bot_orders SET execution_environment='paper' WHERE id=3")
                assert await repo.get_latest_bot_decision(6, 21) is None
                await sql("UPDATE bot_orders SET decision_id=2 WHERE id=1")
                assert (await read())["fill_state"] == "unverified"
                await sql("UPDATE bot_orders SET decision_id=1 WHERE id=1")
                await sql("UPDATE bot_executions SET user_id=6 WHERE bot_order_id=1")
                assert (await read())["fill_state"] == "unverified"
                await sql("UPDATE bot_configs SET is_live=true")
                await sql("UPDATE bot_ledger SET ts='2026-01-03' WHERE id=8")
                await sql("INSERT INTO broker_accounts VALUES (8,5,'eu','test')")
                await sql("INSERT INTO exchange_keys VALUES (39,5,8,3)")
                assert await read() is None
                live = await read(live=True)
                assert live["side"] == "sell" and live["fill_state"] == "filled"
                await sql("UPDATE bot_decisions SET decision_kind='paper_exit' WHERE id=3")
                assert (await read(live=True))["fill_state"] == "unverified"
                await sql("UPDATE bot_decisions SET decision_kind='live_manual_assessment' WHERE id=3")
                await sql("UPDATE bot_ledger SET decision_id=NULL WHERE id=8")
                assert (await read(live=True))["fill_state"] == "unverified"
                await sql("UPDATE bot_ledger SET decision_id=3 WHERE id=8")
                await sql("UPDATE bot_orders SET broker_credential_id=40 WHERE id=2")
                assert (await read(live=True))["fill_state"] == "unverified"
                await sql("UPDATE bot_orders SET broker_credential_id=39 WHERE id=2")
                await sql("UPDATE bot_decisions SET decision_kind='paper_exit' WHERE id=3")
                assert (await read(live=True))["fill_state"] == "unverified"
                await sql("UPDATE bot_decisions SET decision_kind='live_manual_assessment' WHERE id=3")
                await sql("UPDATE bot_orders SET broker_credential_version=2 WHERE id=2")
                assert (await read(live=True))["fill_state"] == "unverified"

                await sql("UPDATE bot_orders SET broker_credential_version=3 WHERE id=2")
                await sql("UPDATE bot_orders SET exchange_order_id='' WHERE id=2")
                assert (await read(live=True))["fill_state"] == "unverified"
                await sql("UPDATE bot_orders SET exchange_order_id='synthetic' WHERE id=2")
                await sql("UPDATE bot_decisions SET action='buy' WHERE id=3")
                assert (await read(live=True))["fill_state"] == "unverified"
                await sql("UPDATE bot_decisions SET action='sell' WHERE id=3")
                await sql("UPDATE broker_accounts SET region='other' WHERE id=8")
                assert (await read(live=True))["fill_state"] == "unverified"
                await sql("UPDATE broker_accounts SET region='eu' WHERE id=8")
                await sql("UPDATE setups SET user_id=6 WHERE id=17")
                assert await read(live=True) is None
                await sql("UPDATE setups SET user_id=5 WHERE id=17")
                # Run both immutable owner read paths against real join predicates.
                await sql("ALTER TABLE setups ADD symbol text, ADD timeframe text, ADD name text,"
                          " ADD setup_type text")
                await sql("CREATE TEMP TABLE trading_markets (id int,quote_currency text,"
                          "asset_symbol text,is_active bool,venue text) ON COMMIT DROP")
                await sql("CREATE TEMP TABLE plan_link_review (strategy_id int,user_id int) ON COMMIT DROP")
                await sql("CREATE TEMP TABLE indicator_curves (id int,user_id int,domain text,"
                          "indicator text,curve jsonb,name text) ON COMMIT DROP")
                await sql("""ALTER TABLE strategies ADD name text, ADD canonical_name text, ADD symbol text,
                    ADD timeframe text, ADD entry numeric, ADD targets numeric[], ADD stop_loss numeric,
                    ADD risk_profile text, ADD explanation text, ADD setup_type text, ADD execution_mode text,
                    ADD base_amount numeric, ADD decision_curve jsonb, ADD decision_curve_id int,
                    ADD data jsonb, ADD created_at timestamp""")
                await sql("""INSERT INTO indicator_curves VALUES
                    (61,5,'execution','position_size','{}','real A'),
                    (62,7,'execution','position_size','{}','other owner'),
                    (63,5,'execution','position_size','{"changed": true}','different rules')""")
                await sql("UPDATE strategies SET decision_curve_id=61, decision_curve='{}'")
                strategies = StrategyRepository(conn)
                for key, expected in ((61, "real A"), (62, None), (63, None), (64, None)):
                    await sql(f"UPDATE strategies SET decision_curve_id={key} WHERE id=13")
                    row = await strategies.get_raw_strategy_with_setup(13, 5)
                    assert row["linked_curve_name"] == expected
                    found, = await strategies.query_strategies(5, {"setup_id": 17})
                    assert found["linked_curve_name"] == expected
                assert await strategies.get_raw_strategy_with_setup(13, 7) is None
                assert found["ambiguous_plan"] is False and found["plan_on_hold"] is False
                await sql("INSERT INTO plan_link_review VALUES (13,7)")
                found, = await strategies.query_strategies(5, {"setup_id": 17})
                assert found["plan_on_hold"] is False
                await sql("INSERT INTO plan_link_review VALUES (13,5)")
                found, = await strategies.query_strategies(5, {"setup_id": 17})
                assert found["plan_on_hold"] is True and found["ambiguous_plan"] is False
                await sql("INSERT INTO strategies (id,user_id,setup_id,market_id) VALUES (19,5,17,81)")
                both = await strategies.query_strategies(5, {"setup_id": 17})
                assert len(both) == 2 and all(row["ambiguous_plan"] is True for row in both)

        finally:
            await engine.dispose()

    asyncio.run(verify())
