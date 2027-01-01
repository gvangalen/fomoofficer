"""Private in-memory QA comparison for one already authenticated, decrypted run.

No CLI, file, network, export or persistence here. Never log the returned
object. A missing proof is unknown. A READ is a tool return, not a DB audit.
"""
import json
from typing import Any


def _unique(items):
    return items[0] if len(items) == 1 else None


def _equal(left, right):
    if type(left) is str and type(right) is str and left and right:
        return left == right
    return None


def _tool_outputs(request):
    items = request.get("input")
    if type(items) is list:
        for item in items:
            if isinstance(item, dict) and item.get("type") == "function_call_output":
                yield item


def turn_evidence(events: list[dict[str, Any]]) -> dict[str, Any]:
    """Link by provider identities, never last-answer, position or similar prose.

    Caller verifies release, envelope, lease, run, budget, order and consent.
    A subsequent SDK success is exchange evidence, not internal model attention.
    DOM text is an untrusted observation and may be a Markdown rendering.
    """
    def of(kind):
        return [row for row in events if row.get("kind") == kind]

    summary = _unique(of("capture_summary")) or {}
    server = _unique(of("server_result")) or {}
    exchange = server.get("responses_exchange") or {}
    requests = of("sdk_request")
    responses = of("sdk_response")
    if (summary.get("status") != "complete" or summary.get("server_result_status") != "stored"
            or len(of("api_entry")) != 1 or not server or of("sdk_failure")
            or not requests or len(requests) != len(responses)
            or summary.get("sdk_call_count") != len(requests)):
        return {"evidence": "incomplete"}
    calls = []
    for index in range(1, len(requests) + 1):
        req = _unique([e for e in requests if e.get("call_index") == index])
        res = _unique([e for e in responses if e.get("call_index") == index])
        if not req or not res or events.index(req) >= events.index(res):
            return {"evidence": "incomplete"}
        calls.append((req, res))
    reads = []
    for event in of("read_result"):
        ref = event.get("call_id")
        producers = [(res, item) for _, res in calls
                     for item in res["response"].get("function_calls", [])
                     if ref and item.get("call_id") == ref]
        # An output could be replayed as history. Only a matching invocation
        # and a later completed submission attest the current tool boundary.
        origin = _unique(producers)
        linked = (origin and origin[1].get("name") == event.get("tool")
                  and events.index(origin[0]) < events.index(event)
                  and sum(r.get("call_id") == ref for r in of("read_result")) == 1)
        deliveries = [(req["call_index"], item["output"]) for req, res in calls
                      if linked and events.index(req) > events.index(event)
                      and res["response"].get("status") == "completed"
                      for item in _tool_outputs(req["request"])
                      if item.get("call_id") == ref and isinstance(item.get("output"), str)]
        reads.append({"tool": event.get("tool"), "result": event.get("result"),
                      "deliveries": deliveries or None})
    # Raw traces and typed boundary events can be absent independently, for
    # example after a fallback or when a read used another transport. Never
    # silently treat an unmatched source as a successful join.
    trace = exchange.get("tool_trace")
    witnesses = of("read_result")

    def confirmed(row):
        if not isinstance(row, dict) or type(row.get("call_id")) is not str or not row["call_id"]:
            return False
        event = _unique([item for item in witnesses if item.get("call_id") == row["call_id"]])
        if (not event or type(event.get("result")) is not dict or not event.get("tool")
                or row.get("name") != event["tool"] or not row.get("status")
                or row["status"] != event["result"].get("status")):
            return False
        # JSON equality without Python's bool/int coercion or dict-order bias.
        return (json.dumps(row.get("result"), sort_keys=True, allow_nan=False)
                == json.dumps(event["result"], sort_keys=True, allow_nan=False))

    joined = bool(type(trace) is list and trace and len(trace) == len(witnesses)
                  and all(confirmed(row) for row in trace)
                  and len({row["call_id"] for row in trace}) == len(trace)
                  and all(row["deliveries"] for row in reads))
    rid = exchange.get("response_id")
    main = _unique([res["response"] for req, res in calls
                    if rid and res["response"].get("response_id") == rid
                    and res["response"].get("status") == "completed"
                    and req.get("purpose") == "coach_main"])
    literal = main.get("output_text") if main else None
    terminal = server.get("terminal") or {}
    saved = exchange.get("answer")
    server = (terminal.get("response_json") or {}).get("content")
    projection = ((terminal.get("projection") or {}).get("response") or {}).get("content")
    receipts = of("client_receipt")
    comparisons = [_equal(literal, saved), _equal(saved, server), _equal(server, projection)]
    # An equal endpoint cannot mask an intermediate substitution or missing link.
    verdict = False if False in comparisons else (None if None in comparisons else True)
    return {"evidence": "observed", "reads": reads, "calls": calls,
            "read_linkage": "linked" if joined else "unknown",
            "literal": literal, "stored": saved, "server": server, "projection": projection,
            "same_stored_text": comparisons[0], "same_run_text": comparisons[1],
            "same_projection_text": comparisons[2], "same_server_text": verdict,
            "same_client_text": _equal(projection, receipts[0].get("displayed_text"))
            if len(receipts) == 1 else None}
