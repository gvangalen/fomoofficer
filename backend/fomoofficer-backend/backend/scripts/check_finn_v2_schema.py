"""Fail deployment before FINN V2 starts against an incompatible database schema."""

from __future__ import annotations

import logging
import sys
from dataclasses import dataclass
from typing import Any, Optional

from backend.utils.db import get_db_connection


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RequiredColumn:
    table_name: str
    column_name: str
    udt_name: str
    nullable: bool
    default_fragment: Optional[str] = None


@dataclass(frozen=True)
class RequiredConstraint:
    table_name: str
    constraint_type: str
    column_name: str


@dataclass(frozen=True)
class RequiredIndex:
    table_name: str
    index_name: str


REQUIRED_FINN_V2_TRIGGERS = (
    ("cfo_self_assessment_cases", "cfo_self_case_immutable_trg"),
    ("cfo_self_assessment_reviews", "cfo_self_review_immutable_trg"),
    ("finn_v2_runs", "cfo_self_source_erasure_trg"),
    ("finn_v2_runtime_contracts", "cfo_self_projection_erasure_trg"),
)

REQUIRED_FINN_V2_COLUMNS = (
    RequiredColumn("cfo_self_assessment_cases", "consent_version", "text", False),
    RequiredColumn("cfo_self_assessment_cases", "consented_at", "timestamptz", False),
    RequiredColumn("cfo_self_assessment_cases", "id", "uuid", False),
    RequiredColumn("cfo_self_assessment_cases", "owner_user_id", "int4", False),
    RequiredColumn("cfo_self_assessment_cases", "source_run_id", "varchar", False),
    RequiredColumn("cfo_self_assessment_cases", "source_fingerprint", "text", False),
    RequiredColumn("cfo_self_assessment_cases", "question_sha256", "text", False),
    RequiredColumn("cfo_self_assessment_cases", "answer_sha256", "text", False),
    RequiredColumn("cfo_self_assessment_cases", "source_created_at", "timestamptz", False),
    RequiredColumn("cfo_self_assessment_cases", "source_completed_at", "timestamptz", False),
    RequiredColumn("cfo_self_assessment_cases", "intake_release_sha", "text", True),
    RequiredColumn("cfo_self_assessment_cases", "configured_model_id", "text", True),
    RequiredColumn("cfo_self_assessment_cases", "question_snapshot", "text", True),
    RequiredColumn("cfo_self_assessment_cases", "answer_snapshot", "text", True),
    RequiredColumn("cfo_self_assessment_cases", "expected_result", "text", True),
    RequiredColumn("cfo_self_assessment_cases", "created_at", "timestamptz", False),
    RequiredColumn("cfo_self_assessment_cases", "expires_at", "timestamptz", False),
    RequiredColumn("cfo_self_assessment_cases", "revision", "int4", False),
    RequiredColumn("cfo_self_assessment_cases", "erased_at", "timestamptz", True),
    RequiredColumn("cfo_self_assessment_cases", "erase_reason", "text", True),
    RequiredColumn("cfo_self_assessment_reviews", "id", "uuid", False),
    RequiredColumn("cfo_self_assessment_reviews", "case_id", "uuid", False),
    RequiredColumn("cfo_self_assessment_reviews", "reviewer_user_id", "int4", False),
    RequiredColumn("cfo_self_assessment_reviews", "revision", "int4", False),
    RequiredColumn("cfo_self_assessment_reviews", "request_id", "uuid", False),
    RequiredColumn("cfo_self_assessment_reviews", "request_sha256", "text", False),
    RequiredColumn("cfo_self_assessment_reviews", "source_fingerprint", "text", False),
    RequiredColumn("cfo_self_assessment_reviews", "statuses_json", "jsonb", False),
    RequiredColumn("cfo_self_assessment_reviews", "notes_json", "jsonb", False),
    RequiredColumn("cfo_self_assessment_reviews", "reviewed_at", "timestamptz", False),
    RequiredColumn("cfo_quality_review_batches", "batch_id", "uuid", False),
    RequiredColumn("cfo_quality_review_batches", "revision", "int4", False),
    RequiredColumn("cfo_quality_review_batches", "supersedes_batch_id", "uuid", True),
    RequiredColumn("cfo_quality_review_batches", "dataset", "text", False),
    RequiredColumn("cfo_quality_review_batches", "method", "text", False),
    RequiredColumn("cfo_quality_review_batches", "evaluation_set_sha256", "text", True),
    RequiredColumn("cfo_quality_review_batches", "release_sha", "text", False),
    RequiredColumn("cfo_quality_review_batches", "rubric_version", "text", False),
    RequiredColumn("cfo_quality_review_batches", "observed_at", "timestamptz", False),
    RequiredColumn("cfo_quality_review_batches", "observed_precision", "text", False),
    RequiredColumn("cfo_quality_review_batches", "selected_questions", "int4", False),
    RequiredColumn("cfo_quality_review_batches", "manifest_sha256", "text", False),
    RequiredColumn("cfo_quality_review_batches", "report_sha256", "text", False),
    RequiredColumn("cfo_quality_review_batches", "evidence_commit_sha", "text", False),
    RequiredColumn("cfo_quality_review_batches", "cases_json", "jsonb", True),
    RequiredColumn("cfo_quality_review_batches", "expired_at", "timestamptz", True),
    RequiredColumn("cfo_quality_review_batches", "imported_at", "timestamptz", False),
    RequiredColumn("finn_v2_runs", "quality_metadata_json", "jsonb", True),
    RequiredColumn("finn_v2_runs", "quality_signals_json", "jsonb", True),
    RequiredColumn("daily_reports", "score_source_snapshot", "jsonb", True),
    RequiredColumn("daily_scores", "calculated_at", "timestamptz", True),
    RequiredColumn("daily_scores", "indicator_evidence", "jsonb", True),
    RequiredColumn("market_data", "source_observed_at", "timestamp", True),
    RequiredColumn("macro_data", "source_observed_at", "timestamp", True),
    RequiredColumn("market_data_indicators", "source_observed_at", "timestamp", True),
    RequiredColumn("technical_indicators", "source_observed_at", "timestamp", True),
    RequiredColumn("finn_v2_runtime_contracts", "contract_id", "text", False),
    RequiredColumn("finn_v2_runtime_contracts", "run_id", "text", False),
    RequiredColumn("finn_v2_runtime_contracts", "conversation_id", "text", False),
    RequiredColumn("finn_v2_runtime_contracts", "trace_id", "text", False),
    RequiredColumn("finn_v2_runtime_contracts", "user_id", "int4", False),
    RequiredColumn("finn_v2_runtime_contracts", "contract_version", "text", False),
    RequiredColumn("finn_v2_runtime_contracts", "revision", "int4", False, "0"),
    RequiredColumn("finn_v2_runtime_contracts", "state_json", "jsonb", False, "'{}'::jsonb"),
    RequiredColumn("finn_v2_runtime_contracts", "terminal_projection_json", "jsonb", True),
    RequiredColumn("finn_v2_runtime_contracts", "created_at", "timestamptz", False, "now()"),
    RequiredColumn("finn_v2_runtime_contracts", "updated_at", "timestamptz", False, "now()"),
    RequiredColumn(
        table_name="finn_v2_evidence_artifacts",
        column_name="information_scope",
        udt_name="text",
        nullable=True,
    ),
    RequiredColumn(
        table_name="finn_v2_tool_calls",
        column_name="operation_id",
        udt_name="text",
        nullable=True,
    ),
    RequiredColumn(
        table_name="finn_v2_tool_calls",
        column_name="operation_contract_version",
        udt_name="text",
        nullable=True,
    ),
    RequiredColumn(
        table_name="finn_v2_evidence_artifacts",
        column_name="operation_id",
        udt_name="text",
        nullable=True,
    ),
    RequiredColumn(
        table_name="finn_v2_evidence_artifacts",
        column_name="operation_contract_version",
        udt_name="text",
        nullable=True,
    ),
    RequiredColumn(
        table_name="finn_v2_conversations",
        column_name="context_json",
        udt_name="jsonb",
        nullable=False,
        default_fragment="'{}'::jsonb",
    ),
    RequiredColumn(
        table_name="user_indicator_configs",
        column_name="config_json",
        udt_name="jsonb",
        nullable=False,
        default_fragment="'{}'::jsonb",
    ),
    RequiredColumn(
        table_name="user_indicator_configs",
        column_name="provenance",
        udt_name="text",
        nullable=False,
        default_fragment="'product_api'",
    ),
    RequiredColumn(
        table_name="user_indicator_configs",
        column_name="source_record_id",
        udt_name="int8",
        nullable=True,
    ),
    RequiredColumn(
        table_name="user_indicator_configs",
        column_name="updated_at",
        udt_name="timestamp",
        nullable=False,
    ),
    RequiredColumn(
        table_name="finn_v2_indicator_config_reconciliations",
        column_name="source_record_ids",
        udt_name="jsonb",
        nullable=False,
    ),
    RequiredColumn(
        table_name="finn_v2_indicator_config_reconciliations",
        column_name="legacy_config_json",
        udt_name="jsonb",
        nullable=False,
        default_fragment="'{}'::jsonb",
    ),
    RequiredColumn(
        table_name="finn_v2_indicator_config_reconciliations",
        column_name="status",
        udt_name="text",
        nullable=False,
        default_fragment="'asset_scope_required'",
    ),
    # Strategy API, FINN action adapters, and bot linkage all read these
    # owner-scoped domain columns. Treat them as a release requirement rather
    # than letting a missing domain migration become a runtime HTTP 500.
    RequiredColumn("strategies", "canonical_name", "varchar", True),
    RequiredColumn("strategies", "symbol", "varchar", True),
    RequiredColumn("strategies", "timeframe", "varchar", True),
    RequiredColumn("finn_memory_candidates", "id", "text", False),
    RequiredColumn("finn_memory_candidates", "user_id", "int4", False),
    RequiredColumn("finn_memory_candidates", "source_run_id", "text", False),
    RequiredColumn("finn_memory_candidates", "status", "text", False),
    RequiredColumn("finn_memory_items", "id", "text", False),
    RequiredColumn("finn_memory_items", "user_id", "int4", False),
    RequiredColumn("finn_memory_items", "saved_text", "text", False),
    RequiredColumn("finn_memory_items", "status", "text", False),
    RequiredColumn("finn_advice_decisions", "id", "text", False),
    RequiredColumn("finn_advice_decisions", "user_id", "int4", False),
    RequiredColumn("finn_advice_decisions", "market_id", "int8", False),
    RequiredColumn("finn_advice_trade_links", "user_id", "int4", False),
    RequiredColumn("finn_advice_trade_links", "decision_id", "text", False),
    RequiredColumn("finn_advice_trade_links", "order_id", "int4", False),
)

REQUIRED_FINN_V2_CONSTRAINTS = (
    RequiredConstraint("finn_v2_runtime_contracts", "PRIMARY KEY", "contract_id"),
    RequiredConstraint("finn_v2_runtime_contracts", "UNIQUE", "run_id"),
    RequiredConstraint("finn_v2_runtime_contracts", "FOREIGN KEY", "run_id"),
    RequiredConstraint("finn_v2_runtime_contracts", "FOREIGN KEY", "conversation_id"),
    RequiredConstraint("finn_v2_runtime_contracts", "FOREIGN KEY", "user_id"),
    RequiredConstraint("finn_memory_candidates", "PRIMARY KEY", "id"),
    RequiredConstraint("finn_memory_items", "PRIMARY KEY", "id"),
    RequiredConstraint("finn_advice_decisions", "PRIMARY KEY", "id"),
    RequiredConstraint("finn_advice_trade_links", "FOREIGN KEY", "decision_id"),
    RequiredConstraint("finn_advice_trade_links", "FOREIGN KEY", "order_id"),
)

REQUIRED_FINN_V2_INDEXES = (
    RequiredIndex("cfo_self_assessment_cases", "ix_cfo_self_cases_owner_created"),
    RequiredIndex("cfo_self_assessment_cases", "ix_cfo_self_cases_expiry"),
    RequiredIndex("cfo_self_assessment_reviews", "ix_cfo_self_reviews_case_revision"),
    RequiredIndex("finn_v2_runs", "ix_finn_quality_created"),
    RequiredIndex("finn_v2_runs", "ix_finn_quality_release_created"),
    RequiredIndex("cfo_quality_review_batches", "ix_cfo_quality_batch_period"),
    RequiredIndex("finn_v2_runtime_contracts", "idx_finn_v2_runtime_contract_conversation"),
    RequiredIndex("finn_v2_runtime_contracts", "idx_finn_v2_runtime_contract_trace"),
    RequiredIndex("finn_v2_runtime_contracts", "idx_finn_v2_runtime_contract_user"),
    RequiredIndex("finn_memory_candidates", "ix_finn_memory_candidates_owner_status"),
    RequiredIndex("finn_memory_items", "ix_finn_memory_items_owner_active"),
    RequiredIndex("finn_advice_decisions", "ix_finn_advice_decisions_owner_market"),
)


class FinnV2SchemaHealthError(RuntimeError):
    """Raised when active FINN V2 code cannot safely run against the database."""


def _column_metadata(cursor: Any, required: RequiredColumn) -> Optional[tuple[str, str, str, Optional[str]]]:
    cursor.execute(
        """
        SELECT data_type, udt_name, is_nullable, column_default
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = %s
          AND column_name = %s
        """,
        (required.table_name, required.column_name),
    )
    return cursor.fetchone()


def _constraint_exists(cursor: Any, required: RequiredConstraint) -> bool:
    cursor.execute(
        """
        SELECT 1
        FROM information_schema.table_constraints AS table_constraint
        JOIN information_schema.key_column_usage AS key_column
          ON table_constraint.constraint_schema = key_column.constraint_schema
         AND table_constraint.constraint_name = key_column.constraint_name
         AND table_constraint.table_name = key_column.table_name
        WHERE table_constraint.table_schema = current_schema()
          AND table_constraint.table_name = %s
          AND table_constraint.constraint_type = %s
          AND key_column.column_name = %s
        LIMIT 1
        """,
        (required.table_name, required.constraint_type, required.column_name),
    )
    return cursor.fetchone() is not None


def _index_exists(cursor: Any, required: RequiredIndex) -> bool:
    cursor.execute(
        """
        SELECT 1
        FROM pg_indexes
        WHERE schemaname = current_schema()
          AND tablename = %s
          AND indexname = %s
        """,
        (required.table_name, required.index_name),
    )
    return cursor.fetchone() is not None


def assert_finn_v2_schema(connection: Any) -> None:
    """Validate the minimum schema contract required before starting FINN V2."""
    with connection.cursor() as cursor:
        for table_name, trigger_name in REQUIRED_FINN_V2_TRIGGERS:
            cursor.execute("SELECT 1 FROM pg_trigger WHERE tgrelid=to_regclass(%s) AND tgname=%s AND NOT tgisinternal AND tgenabled IN ('O','A')", (table_name, trigger_name))
            if cursor.fetchone() is None:
                raise FinnV2SchemaHealthError(f"finn_v2_schema_missing_trigger:{table_name}.{trigger_name}")
        for required in REQUIRED_FINN_V2_COLUMNS:
            metadata = _column_metadata(cursor, required)
            if metadata is None:
                raise FinnV2SchemaHealthError(
                    f"finn_v2_schema_missing_column:{required.table_name}.{required.column_name}"
                )

            _data_type, udt_name, is_nullable, column_default = metadata
            if udt_name != required.udt_name:
                raise FinnV2SchemaHealthError(
                    f"finn_v2_schema_invalid_type:{required.table_name}.{required.column_name}:{udt_name}"
                )
            if (is_nullable == "YES") != required.nullable:
                raise FinnV2SchemaHealthError(
                    f"finn_v2_schema_invalid_nullability:{required.table_name}.{required.column_name}:{is_nullable}"
                )
            if required.default_fragment and required.default_fragment not in (column_default or ""):
                raise FinnV2SchemaHealthError(
                    f"finn_v2_schema_invalid_default:{required.table_name}.{required.column_name}"
                )

        for required in REQUIRED_FINN_V2_CONSTRAINTS:
            if not _constraint_exists(cursor, required):
                raise FinnV2SchemaHealthError(
                    f"finn_v2_schema_missing_constraint:{required.table_name}:{required.constraint_type}:{required.column_name}"
                )

        for required in REQUIRED_FINN_V2_INDEXES:
            if not _index_exists(cursor, required):
                raise FinnV2SchemaHealthError(
                    f"finn_v2_schema_missing_index:{required.table_name}.{required.index_name}"
                )

        # BotService and both bot clients persist ``semi-auto``. A legacy
        # CHECK accepting only ``semi`` turns a valid Paper-bot creation into
        # an HTTP 500 after the normal API validation has passed.
        cursor.execute(
            """
            SELECT pg_get_constraintdef(oid)
            FROM pg_constraint
            WHERE conrelid = 'bot_configs'::regclass
              AND conname = 'bot_configs_mode_check'
            """
        )
        bot_mode_constraint = cursor.fetchone()
        if not bot_mode_constraint or "'semi-auto'" not in (bot_mode_constraint[0] or ""):
            raise FinnV2SchemaHealthError("finn_v2_schema_invalid_bot_mode_constraint")

        # This read catches permissions or a malformed relation before PM2 starts.
        cursor.execute("SELECT context_json FROM finn_v2_conversations LIMIT 1")
        cursor.fetchone()
        cursor.execute(
            "SELECT contract_id, run_id, conversation_id, trace_id, user_id, revision "
            "FROM finn_v2_runtime_contracts LIMIT 1"
        )
        cursor.fetchone()
        cursor.execute("SELECT information_scope FROM finn_v2_evidence_artifacts LIMIT 1")
        cursor.fetchone()
        cursor.execute(
            "SELECT operation_id, operation_contract_version FROM finn_v2_tool_calls LIMIT 1"
        )
        cursor.fetchone()
        cursor.execute(
            "SELECT operation_id, operation_contract_version FROM finn_v2_evidence_artifacts LIMIT 1"
        )
        cursor.fetchone()
        cursor.execute(
            "SELECT user_id, symbol, category, indicator, provenance, source_record_id "
            "FROM user_indicator_configs LIMIT 1"
        )
        cursor.fetchone()
        cursor.execute(
            "SELECT source_user_id, category, indicator, status "
            "FROM finn_v2_indicator_config_reconciliations LIMIT 1"
        )
        cursor.fetchone()
        cursor.execute(
            "SELECT canonical_name, symbol, timeframe FROM strategies LIMIT 1"
        )
        cursor.fetchone()

        # A legacy user selection may only be present when it is traceable in
        # reconciliation. This blocks releases that point runtime reads at an
        # empty canonical table while silently abandoning old user data.
        for table_name in (
            "technical_indicator_rules",
            "market_indicator_rules",
            "macro_indicator_rules",
        ):
            cursor.execute(
                f"""
                SELECT COUNT(*)
                FROM {table_name} AS legacy
                WHERE legacy.user_id IS NOT NULL
                  AND NOT EXISTS (
                    SELECT 1
                    FROM finn_v2_indicator_config_reconciliations AS reconciliation
                    WHERE reconciliation.source_table = %s
                      AND reconciliation.source_user_id = legacy.user_id
                      AND reconciliation.source_record_ids @> jsonb_build_array(legacy.id)
                  )
                """,
                (table_name,),
            )
            unresolved = cursor.fetchone()
            if unresolved and int(unresolved[0] or 0) > 0:
                raise FinnV2SchemaHealthError(
                    f"finn_v2_indicator_cutover_unreconciled_legacy_rows:{table_name}:{unresolved[0]}"
                )

        cursor.execute(
            """
            SELECT COUNT(*)
            FROM user_indicator_configs AS legacy
            WHERE legacy.symbol IS NULL
              AND NOT EXISTS (
                SELECT 1
                FROM finn_v2_indicator_config_reconciliations AS reconciliation
                WHERE reconciliation.source_table = 'user_indicator_configs'
                  AND reconciliation.source_user_id = legacy.user_id
                  AND reconciliation.source_record_ids @> jsonb_build_array(legacy.id)
              )
            """
        )
        unresolved = cursor.fetchone()
        if unresolved and int(unresolved[0] or 0) > 0:
            raise FinnV2SchemaHealthError(
                "finn_v2_indicator_cutover_unreconciled_legacy_rows:user_indicator_configs:"
                f"{unresolved[0]}"
            )


def main() -> None:
    connection = get_db_connection()
    if connection is None:
        raise FinnV2SchemaHealthError("finn_v2_schema_database_unavailable")

    try:
        assert_finn_v2_schema(connection)
    finally:
        connection.close()

    logger.info("FINN V2 schema health gate passed")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    try:
        main()
    except FinnV2SchemaHealthError as exc:
        logger.error("FINN V2 schema health gate failed: %s", exc)
        sys.exit(1)
