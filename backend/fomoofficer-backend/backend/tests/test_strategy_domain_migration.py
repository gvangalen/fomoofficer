from pathlib import Path


def test_strategy_domain_migration_preserves_legacy_rows_and_allows_multiple_names():
    migration = Path(__file__).parents[1] / "scripts" / "migrations" / "2026_09_14_strategy_domain_multiple_strategies.py"
    source = migration.read_text()

    assert "ADD COLUMN IF NOT EXISTS canonical_name" in source
    assert "ADD COLUMN IF NOT EXISTS symbol" in source
    assert "ADD COLUMN IF NOT EXISTS timeframe" in source
    assert "strategies_owner_setup_canonical_name_uq" in source
    assert "(user_id, setup_id, canonical_name)" in source


def test_replayed_backfill_never_touches_a_reviewed_strategy():
    """Execute the actual UPDATE behind a fail-closed historical write trigger."""
    import sqlite3
    from runpy import run_path

    migration = Path(__file__).parents[1] / "scripts" / "migrations" / "2026_09_14_strategy_domain_multiple_strategies.py"
    source = run_path(str(migration))["SQL"]
    sql = "UPDATE strategies AS strategy" + source.split("UPDATE strategies AS strategy", 1)[1].split(";", 1)[0]
    db = sqlite3.connect(":memory:")
    db.create_function("concat", 2, lambda prefix, identifier: prefix + str(identifier))
    try:
        db.executescript("""
            CREATE TABLE setups(id INTEGER PRIMARY KEY, symbol TEXT, timeframe TEXT);
            CREATE TABLE strategies(id INTEGER PRIMARY KEY, setup_id INTEGER, name TEXT, data TEXT,
                                    canonical_name TEXT, symbol TEXT, timeframe TEXT);
            INSERT INTO setups VALUES (1,'BTC','4H'), (2,NULL,NULL);
            INSERT INTO strategies VALUES
                (10,1,' A ','{}',NULL,NULL,NULL),
                (11,1,' B ','{"symbol":"SOL","timeframe":"1D"}',NULL,NULL,NULL),
                (12,2,NULL,'{}',NULL,NULL,NULL),
                (13,1,'Manual','{}','unchanged','ETH','2H');
        """)
        assert db.execute(sql).rowcount == 3
        assert db.execute("SELECT canonical_name,symbol,timeframe FROM strategies ORDER BY id").fetchall() == [
            ("a", "BTC", "4H"), ("b", "SOL", "1D"), ("legacy-strategy-12", None, None),
            ("unchanged", "ETH", "2H"),
        ]
        db.execute("""CREATE TRIGGER freeze_link BEFORE UPDATE ON strategies BEGIN
                          SELECT RAISE(ABORT, 'unexpected rewrite of reviewed link');
                      END;""")
        assert db.execute(sql).rowcount == 0
    finally:
        db.close()
