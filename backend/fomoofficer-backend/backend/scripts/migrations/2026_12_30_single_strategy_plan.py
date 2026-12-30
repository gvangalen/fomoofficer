"""Preserve reviewed history. Never select one of several rules or move existing rows."""

# The fingerprint covers only the reviewed IDs, owner relations, reasons and
# row versions. A new conflict must be investigated, never enrolled by cron.
# No owner, plan, position, order or credential values leave the server.
REVIEWED = "5e6437e8020898b14cfd8637b170755ab8915c097e2b43e17c5e6d9b283998ea"

CANDIDATES = """
WITH candidates AS (
    SELECT p.user_id,p.id AS setup_id,s.id AS strategy_id,
           count(*) OVER (PARTITION BY p.id)>1 AS shared,
           upper(trim(s.timeframe)) IS DISTINCT FROM upper(trim(p.timeframe)) AS frame,
           lower(trim(s.setup_type)) IS DISTINCT FROM lower(trim(p.setup_type)) AS kind,
           p.xmin::text AS parent_revision,s.xmin::text AS rule_revision
      FROM setups p JOIN strategies s ON s.setup_id=p.id AND s.user_id=p.user_id
), disputed AS (
    SELECT * FROM candidates WHERE shared OR frame OR kind
), reviewed AS (
    SELECT d.*,b.id AS bot_id,b.xmin::text AS bot_revision
      FROM disputed d LEFT JOIN bot_configs b ON b.strategy_id=d.strategy_id
)
"""

CHECK_LINKS = """
DO $probe$
DECLARE
    affected bigint;
    fingerprint text;
BEGIN
    IF EXISTS (
        SELECT 1 FROM strategies st LEFT JOIN setups p ON p.id=st.setup_id AND p.user_id=st.user_id
        WHERE p.id IS NULL OR st.user_id IS NULL OR st.setup_id IS NULL
           OR st.market_id IS DISTINCT FROM p.market_id
           OR upper(trim(st.symbol)) IS DISTINCT FROM upper(trim(p.symbol))
    ) OR EXISTS (
        SELECT 1 FROM bot_configs b LEFT JOIN strategies s ON s.id=b.strategy_id AND s.user_id=b.user_id
        WHERE s.id IS NULL
    ) THEN
        RAISE EXCEPTION 'Missing or foreign plan owner, market or asset';
    END IF;
    SELECT count(*) INTO affected FROM (
        SELECT setup_id FROM strategies GROUP BY setup_id HAVING COUNT(*) > 1
    ) q;
    IF affected > 0 OR EXISTS (
        SELECT FROM setups p JOIN strategies s ON s.setup_id=p.id
        WHERE upper(trim(s.timeframe)) IS DISTINCT FROM upper(trim(p.timeframe))
           OR lower(trim(s.setup_type)) IS DISTINCT FROM lower(trim(p.setup_type))
    ) THEN
        """ + CANDIDATES + """
        SELECT encode(sha256(convert_to(jsonb_agg(to_jsonb(r) ORDER BY setup_id,strategy_id,bot_id)::text,
                      'UTF8')),'hex') INTO fingerprint FROM reviewed r;
        IF fingerprint IS DISTINCT FROM '""" + REVIEWED + """' THEN
            RAISE EXCEPTION 'Unreviewed historical plan links';
        END IF;
        IF EXISTS (
            """ + CANDIDATES + """
            SELECT 1 FROM reviewed r JOIN bot_configs b ON b.id=r.bot_id
            LEFT JOIN bot_orders o ON o.bot_id=b.id
            WHERE b.is_active IS NOT FALSE OR b.is_live IS NOT FALSE
               OR b.broker_connection_id IS NOT NULL
               OR (o.id IS NOT NULL AND (
                   o.user_id IS DISTINCT FROM r.user_id OR o.exchange_order_id IS NOT NULL
                   OR o.broker_connection_id IS NOT NULL OR o.broker_credential_id IS NOT NULL
                   OR lower(coalesce(o.status,'')) NOT IN
                      ('filled','cancelled','canceled','rejected','expired','closed','failed')))
        ) THEN
            RAISE EXCEPTION 'Plan links require active bot/order review';
        END IF;
    END IF;
END $probe$;
"""

SQL = """
LOCK TABLE setups, strategies, bot_configs, bot_orders, bot_decisions IN SHARE ROW EXCLUSIVE MODE;
""" + CHECK_LINKS + """

-- No legacy row gets relabelled, reparented or deleted. Keep a server-only
-- immutable map; its unique-index predicate cannot be supplied by a client.
CREATE TABLE IF NOT EXISTS plan_link_review (
    user_id bigint NOT NULL, setup_id bigint NOT NULL, strategy_id bigint PRIMARY KEY,
    multi boolean NOT NULL, timeframe_conflict boolean NOT NULL, type_conflict boolean NOT NULL,
    captured_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);
REVOKE ALL ON plan_link_review FROM PUBLIC;
LOCK TABLE plan_link_review IN SHARE ROW EXCLUSIVE MODE;
DO $inventory$
DECLARE
    restricted bigint[];
    mismatch boolean;
BEGIN
    IF NOT EXISTS (SELECT FROM plan_link_review) THEN
        INSERT INTO plan_link_review(user_id,setup_id,strategy_id,multi,timeframe_conflict,type_conflict)
        """ + CANDIDATES + """
        SELECT user_id,setup_id,strategy_id,shared,frame,kind FROM disputed;
    END IF;
    """ + CANDIDATES + """
    SELECT EXISTS(
        SELECT FROM disputed d FULL JOIN plan_link_review h USING(user_id,setup_id,strategy_id)
        WHERE d.strategy_id IS NULL OR h.strategy_id IS NULL OR d.shared<>h.multi
           OR d.frame<>h.timeframe_conflict OR d.kind<>h.type_conflict
    ) INTO mismatch;
    IF mismatch THEN RAISE EXCEPTION 'Plan review inventory changed'; END IF;
    SELECT array_agg(DISTINCT setup_id ORDER BY setup_id) INTO restricted FROM plan_link_review;
    IF restricted IS NULL THEN
        CREATE UNIQUE INDEX IF NOT EXISTS strategies_one_per_plan_uq ON strategies (setup_id);
    ELSE
        EXECUTE format('CREATE UNIQUE INDEX IF NOT EXISTS strategies_one_per_plan_uq
                        ON strategies (setup_id) WHERE setup_id <> ALL (%L::bigint[])',restricted);
    END IF;
END $inventory$;

CREATE OR REPLACE FUNCTION prevent_plan_review_change() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog AS $guard$
DECLARE prior bigint; upcoming bigint;
BEGIN
    IF TG_TABLE_NAME='plan_link_review' THEN
        RAISE EXCEPTION 'Plan review is frozen' USING ERRCODE='23514';
    ELSIF TG_TABLE_NAME='setups' THEN
        IF TG_OP<>'INSERT' THEN prior:=OLD.id; END IF;
        IF TG_OP<>'DELETE' THEN upcoming:=NEW.id; END IF;
    ELSIF TG_TABLE_NAME='strategies' THEN
        IF TG_OP<>'INSERT' THEN prior:=OLD.setup_id; END IF;
        IF TG_OP<>'DELETE' THEN upcoming:=NEW.setup_id; END IF;
    ELSIF TG_TABLE_NAME='bot_configs' THEN
        IF (TG_OP<>'DELETE' AND EXISTS (SELECT FROM public.plan_link_review WHERE strategy_id=NEW.strategy_id))
           OR (TG_OP<>'INSERT' AND EXISTS (SELECT FROM public.plan_link_review WHERE strategy_id=OLD.strategy_id))
        THEN RAISE EXCEPTION 'Plan review required' USING ERRCODE='23514'; END IF;
    ELSE
        IF TG_OP='UPDATE' AND NEW.bot_id IS NOT DISTINCT FROM OLD.bot_id
           AND NEW.user_id IS NOT DISTINCT FROM OLD.user_id THEN
            IF TG_TABLE_NAME='bot_orders' THEN RETURN NEW; END IF;
            IF NEW.setup_id IS NOT DISTINCT FROM OLD.setup_id
               AND NEW.strategy_id IS NOT DISTINCT FROM OLD.strategy_id THEN RETURN NEW; END IF;
        END IF;
        IF TG_TABLE_NAME='bot_decisions' THEN
            IF TG_OP='UPDATE' THEN prior:=OLD.setup_id; END IF;
            upcoming:=NEW.setup_id;
            IF EXISTS (SELECT FROM public.plan_link_review WHERE strategy_id=NEW.strategy_id)
               OR (TG_OP='UPDATE' AND EXISTS (SELECT FROM public.plan_link_review WHERE strategy_id=OLD.strategy_id))
            THEN RAISE EXCEPTION 'Plan review required' USING ERRCODE='23514'; END IF;
        END IF;
        IF EXISTS (SELECT FROM public.plan_link_review h JOIN public.bot_configs b
                   ON b.strategy_id=h.strategy_id WHERE (b.id=NEW.bot_id OR (TG_OP='UPDATE' AND b.id=OLD.bot_id)))
        THEN RAISE EXCEPTION 'Plan review required' USING ERRCODE='23514'; END IF;
    END IF;
    IF EXISTS (SELECT FROM public.plan_link_review WHERE setup_id IN (prior,upcoming))
    THEN RAISE EXCEPTION 'Plan review required' USING ERRCODE='23514'; END IF;
    IF TG_TABLE_NAME='strategies' AND TG_OP='UPDATE' THEN
        IF NEW.setup_id IS DISTINCT FROM OLD.setup_id OR NEW.user_id IS DISTINCT FROM OLD.user_id THEN
            RAISE EXCEPTION 'A strategy cannot move to another plan' USING ERRCODE='23514';
        END IF;
    END IF;
    IF TG_OP='DELETE' THEN RETURN OLD; END IF;
    RETURN NEW;
END $guard$;
DO $triggers$
DECLARE t text;
BEGIN
    FOREACH t IN ARRAY ARRAY['setups','strategies','plan_link_review','bot_configs','bot_orders','bot_decisions']
    LOOP
        EXECUTE format('DROP TRIGGER IF EXISTS plan_review_lock ON public.%I',t);
        EXECUTE format('CREATE TRIGGER plan_review_lock BEFORE %s ON public.%I
                       FOR EACH ROW EXECUTE FUNCTION public.prevent_plan_review_change()',
                       CASE WHEN t='bot_orders' THEN 'INSERT OR UPDATE OF bot_id,user_id'
                            WHEN t='bot_decisions' THEN 'INSERT OR UPDATE OF bot_id,user_id,setup_id,strategy_id'
                            ELSE 'INSERT OR UPDATE OR DELETE' END,t);
    END LOOP;
END $triggers$;
ALTER TABLE strategies ALTER COLUMN setup_id SET NOT NULL;
ALTER TABLE strategies ALTER COLUMN user_id SET NOT NULL;

DO $$
BEGIN
    -- Fresh schemas may only have the primary key. Reuse an existing full
    -- owner/id key in either column order when upgrading an older database.
    IF NOT EXISTS (
        SELECT FROM pg_index i
        WHERE i.indrelid='setups'::regclass AND i.indisunique AND i.indisvalid
          AND i.indimmediate AND i.indnkeyatts=2 AND i.indpred IS NULL
          AND i.indexprs IS NULL AND (SELECT count(*) FROM pg_attribute a
              WHERE a.attrelid=i.indrelid AND a.attname IN ('id','user_id')
                AND a.attnum IN (i.indkey[0], i.indkey[1]))=2
    ) THEN
        CREATE UNIQUE INDEX setups_plan_owner_id_uq ON setups (user_id,id);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid='strategies'::regclass
                   AND conname='strategies_plan_owner_fk') THEN
        ALTER TABLE strategies ADD CONSTRAINT strategies_plan_owner_fk
            FOREIGN KEY (user_id, setup_id) REFERENCES setups(user_id, id) ON DELETE RESTRICT;
    END IF;
END $$;
"""


if __name__ == "__main__":
    from backend.utils.db import get_db_connection

    connection = get_db_connection()
    if not connection:
        raise SystemExit("Plan preflight unavailable")
    try:
        connection.set_session(readonly=True)
        with connection.cursor() as cursor:
            cursor.execute("SET LOCAL statement_timeout = '15s'")
            cursor.execute(CHECK_LINKS)
    except Exception:
        raise SystemExit("Plan preflight blocked. Check historical setup/strategy links before rollout.") from None
    finally:
        connection.rollback()
        connection.close()
    print("Plan link preflight passed (read only)")
