"""Owner-scoped bot evidence, prepared before the coach sees a plan read."""

from datetime import datetime

from backend.infrastructure.repositories.bot_repository import BotRepository
from backend.services.finn_v2_read_time_projection import unknown_zone_clock
from backend.services.finn_v2_tool_adapters.bot_tool_adapter import execution_evidence
from backend.services.finn_v2_tool_adapters.display_source_moment import source_moment_provenance


def _identity(bot: dict, setup_id: int) -> tuple | None:
    ids = (bot.get("bot_id"), setup_id, bot.get("strategy_id"), bot.get("market_id"))
    if any(type(value) is not int or value <= 0 for value in ids) or type(bot.get("is_live")) is not bool:
        return None
    return (*ids, bot["is_live"])


def _members(scope: str, data: dict):
    if scope == "read_saved_setup_inventory":
        for setup in data.get("setups") or []:
            if not isinstance(setup, dict) or setup.get("pair_identity") != "verified":
                continue
            parents = {item["strategy_id"] for item in setup.get("linked_strategies") or []
                       if isinstance(item, dict) and type(item.get("strategy_id")) is int
                       and item.get("pair_identity") == "verified"
                       and item.get("market_id") == setup.get("market_id")}
            for bot in setup.get("linked_bots") or []:
                if (isinstance(bot, dict) and bot.get("pair_identity") == "verified"
                        and type(bot.get("strategy_id")) is int and bot["strategy_id"] in parents
                        and bot.get("market_id") == setup.get("market_id")):
                    yield setup.get("setup_id"), bot
    elif scope == "read_portfolio":
        for bot in data.get("bots") or []:
            if (isinstance(bot, dict) and bot.get("saved_pair_identity") == "verified"
                    and bot.get("linked_plan_pair_status") == "verified"):
                yield bot.get("setup_id"), bot


def mark_unobserved(scope: str, data: dict) -> None:
    """An incomplete retrieval must not expose a cached observation as fresh."""
    for _, bot in _members(scope, data):
        bot.pop("bot_snapshot", None)
        bot["observation_coverage"] = "unavailable"


def _snapshot(row: dict) -> dict | None:
    active = row.get("is_active")
    measured = row.get("observed_at")
    if (type(active) is not bool or type(row.get("is_live")) is not bool
            or not isinstance(measured, datetime) or measured.utcoffset() is None):
        return None
    event = execution_evidence(row)
    booking = event.model_dump(exclude_none=True, exclude={"recorded_at"})
    if event.recorded_at:
        booking["booking_clock"] = (source_moment_provenance(
            event.recorded_at, basis="owner_bot_ledger_execute_booking", zone_verified=True)
            if event.recorded_at.utcoffset() is not None else unknown_zone_clock(
                event.recorded_at, basis="ledger_booking_without_source_zone"))
    return {
        "source": "bot_configs",
        "operational_status": "active" if active else "paused",
        "environment": "live" if row["is_live"] else "paper",
        "read_clock": source_moment_provenance(
            measured, basis="bot_status_owner_retrieval", zone_verified=True),
        "last_execution": booking,
        "worker_heartbeat": "not_attested",
        "executing_now": "not_attested",
    }


async def attach_bot_snapshots(repository: BotRepository, user_id: int, scope: str, data: dict) -> None:
    """One bounded read of the already filtered, owner-resolved population.

    The clock belongs to the new statement alone. Never date a portfolio value,
    setup, worker cycle or earlier decision with it. No arbitrary first-N choice.
    """
    coverage = data.get("coverage")
    if (scope == "read_saved_setup_inventory" and (not isinstance(coverage, dict)
            or type(coverage.get("owner_user_id")) is not int or coverage["owner_user_id"] != user_id)):
        return
    if type(user_id) is not int or user_id < 1:
        return
    targets = {}
    seen = set()
    for setup_id, bot in _members(scope, data):
        identity = _identity(bot, setup_id)
        if identity is None:
            continue
        if identity[0] in seen:
            return
        seen.add(identity[0])
        targets[identity] = bot
    if not targets or len(targets) > 200:
        return
    rows = await repository.get_plan_execution_observations(user_id=user_id, bot_ids=sorted(seen))
    if len({row.get("bot_id") for row in rows}) != len(rows):
        return
    for row in rows:
        bot = targets.get(_identity(row, row.get("setup_id")))
        if (bot is None or (bot.get("is_active") is not None and bot["is_active"] is not row.get("is_active"))
                or (bot.get("mode") is not None and bot["mode"] != row.get("mode"))):
            continue
        snapshot = _snapshot(row)
        if snapshot:
            bot["bot_snapshot"] = snapshot
            bot["observation_coverage"] = "owner_statement"


async def reread_prior_status(repository: BotRepository, user_id: int, turn: dict, subject: dict) -> dict | None:
    """Refresh a single attested subject, never select one from page or text.

    The stored trace can include older calls. Require the actual preceding
    completed run, one visible binding and the same server-verified subject.
    """
    from backend.services.finn_v2_tool_adapters.bot_tool_adapter import BotToolAdapter

    if (type(user_id) is not int or user_id < 1 or turn.get("terminal_status") != "completed"
            or turn.get("read_focus_is_immediate") is not True
            or not turn.get("run_id") or not isinstance(subject, dict)):
        return None
    key = _identity(subject, subject.get("setup_id"))
    if not key:
        return None
    found = False
    for item in turn.get("immediate_bot_reads") or []:
        if not isinstance(item, dict) or item.get("status") != "completed":
            continue
        scope = item.get("scope")
        if scope not in {"read_saved_setup_inventory", "read_portfolio", "read_bot_status", "read_linked_bot"}:
            continue
        data = item.get("data")
        if not isinstance(data, dict):
            return None
        if scope == "read_linked_bot":
            if (data.get("bot_id") != key[0] or data.get("setup_id") != key[1]
                    or data.get("strategy_id") != key[2] or data.get("market_id") != key[3]
                    or data.get("is_live") is not key[4] or data.get("linked_plan_pair_status") != "verified"):
                return None
            continue
        if scope == "read_bot_status":
            if (item.get("source") != "bot_configs" or data.get("read_basis") != "owner_statement"
                    or _identity(data, data.get("setup_id")) != key):
                return None
            found = True
            continue
        if scope == "read_saved_setup_inventory":
            coverage = data.get("coverage")
            if (not isinstance(coverage, dict) or coverage.get("owner_user_id") != user_id
                    or any(row.get("linked_bots") for row in data.get("pair_unverified_setups") or [])):
                return None
            visible = [bot for row in data.get("setups") or [] for bot in row.get("linked_bots") or []]
        else:
            visible = data.get("bots") or []
        if not visible:
            continue
        members = list(_members(scope, data))
        if (len(members) != len(visible)
                or any(_identity(bot, setup_id) != key for setup_id, bot in members)):
            return None
        found |= all(isinstance(bot.get("bot_snapshot"), dict) for _, bot in members)
    if not found:
        return None
    current = await repository.get_bot_config(user_id=user_id, bot_id=key[0])
    if (not current or type(current.get("user_id")) is not int or current["user_id"] != user_id
            or _identity({**current, "bot_id": current.get("id")}, current.get("setup_id")) != key):
        return None
    verified = await BotToolAdapter().execute_linked_bot(bot=current, resolution_source="owner_status")
    if verified["data"].linked_plan_pair_status != "verified":
        return None
    if turn.get("compare_bound_read") and verified["data"].pair != subject["facts"]["pair"]:
        return None
    if turn.get("compare_bound_read") is True:
        # Local to this invocation. Only a separate, optional status query can
        # time out after the current owner graph and environment were proven.
        turn["subject_revalidated"] = True
    rows = await repository.get_plan_execution_observations(user_id=user_id, bot_ids=[key[0]])
    turn.pop("subject_revalidated", None)
    if len(rows) != 1 or _identity(rows[0], rows[0].get("setup_id")) != key:
        return None
    proof = _snapshot(rows[0])
    if not proof and turn.get("compare_bound_read") is True:
        # Owner, bot, environment, both parents and market matched twice.
        # An absent measurement does not attest a new configuration.
        return {"binding_revalidated": True, "bot_snapshot": None}
    if not proof:
        return None
    return {"bot_id": key[0], "setup_id": key[1], "strategy_id": key[2], "market_id": key[3],
            "bot_snapshot": proof}
