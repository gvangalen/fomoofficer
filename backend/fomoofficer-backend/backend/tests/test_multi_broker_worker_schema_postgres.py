"""The real reconciliation SELECT must run on canonical schema, no legacy qty."""
from backend.services import bot_live_reconciliation as worker
from backend.tests.test_broker_account_identity_postgres import lab


def test_worker_reads_canonical_order_columns_without_inventing_legacy_quantity(lab,monkeypatch):
 conn,*_=lab
 with conn.cursor() as cur:
  cur.execute('''ALTER TABLE bot_orders ADD COLUMN executed_qty NUMERIC,
   ADD COLUMN executed_price_eur NUMERIC,ADD COLUMN status TEXT,
   ADD COLUMN created_at TIMESTAMPTZ,ADD COLUMN updated_at TIMESTAMPTZ;''')
 class BorrowedConnection:
  def __getattr__(self,name):return getattr(conn,name)
  def close(self):pass
 monkeypatch.setattr(worker,'get_db_connection',lambda:BorrowedConnection())
 def no_broker(*args):raise AssertionError('no broker call for an empty canonical order table')
 monkeypatch.setattr(worker,'_fetch_exchange_order',no_broker)
 assert worker.reconcile_live_orders(user_id=11)=={'processed':0,'settled':0,'errors':0}
