"""Complete the disposable local database for real report/PDF integration tests.

The historical production report tables predate the current migration baseline.
This command is deliberately not a production migration.
"""
import os
from sqlalchemy import text
from backend.infrastructure.database import sync_engine
from backend.infrastructure.repositories.daily_report_repository import DailyReportWriteRepository


def require_disposable_database():
    if (os.getenv('APP_ENV') != 'local_finn' or sync_engine.url.host not in {'localhost', '127.0.0.1'}
            or sync_engine.url.database != 'finn_local' or sync_engine.url.username != 'finn_local'):
        raise RuntimeError('report bootstrap requires the disposable loopback finn_local database')


def main():
    require_disposable_database()
    with sync_engine.begin() as conn:
        conn.execute(text('''CREATE TABLE IF NOT EXISTS daily_reports (
            id SERIAL PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            report_date DATE NOT NULL, status TEXT, created_at TIMESTAMP NOT NULL DEFAULT NOW()
        )'''))
        # Identifiers below are fixed product-contract fields, never caller input.
        for field in DailyReportWriteRepository.JSONB_FIELDS:
            conn.execute(text(f'ALTER TABLE daily_reports ADD COLUMN IF NOT EXISTS {field} JSONB'))
        for field in ('price','change_24h','volume','macro_score','technical_score','market_score','setup_score'):
            conn.execute(text(f'ALTER TABLE daily_reports ADD COLUMN IF NOT EXISTS {field} NUMERIC'))
        conn.execute(text('ALTER TABLE daily_reports ADD COLUMN IF NOT EXISTS generated_at TIMESTAMP DEFAULT NOW()'))
        conn.execute(text('CREATE UNIQUE INDEX IF NOT EXISTS local_daily_reports_owner_date ON daily_reports(user_id,report_date)'))
        for table in ('weekly_reports','monthly_reports','quarterly_reports'):
            conn.execute(text(f'''CREATE TABLE IF NOT EXISTS {table} (
                id SERIAL PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                report_date DATE NOT NULL, period_start DATE, period_end DATE,
                summary TEXT, executive_summary TEXT, market_overview TEXT, macro_trends TEXT,
                technical_structure TEXT, setup_performance TEXT, bot_performance TEXT,
                strategic_lessons TEXT, outlook TEXT, macro_score NUMERIC, technical_score NUMERIC,
                setup_score NUMERIC, meta_json JSONB, created_at TIMESTAMP NOT NULL DEFAULT NOW(),
                UNIQUE(user_id,report_date)
            )'''))
        conn.execute(text('''CREATE TABLE IF NOT EXISTS report_snapshots (
            id SERIAL PRIMARY KEY, token TEXT NOT NULL UNIQUE,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            report_type TEXT NOT NULL, report_id INTEGER NOT NULL, report_json JSONB,
            valid_until TIMESTAMP, status TEXT, created_at TIMESTAMP NOT NULL DEFAULT NOW(),
            pdf_generated BOOLEAN NOT NULL DEFAULT FALSE, pdf_url TEXT, file_size BIGINT,
            generation_ms BIGINT, UNIQUE(user_id,report_type,report_id)
        )'''))


if __name__ == '__main__':
    main()
