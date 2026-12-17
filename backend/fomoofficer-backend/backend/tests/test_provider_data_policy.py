import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

from backend.services.finn_v2_responses_loop import FinnResponsesLoop
from backend.services.provider_data_policy import minimize_provider_tool_payload
from backend.utils.openai_client import build_structured_response_request, StructuredOutputSpec


def test_profile_projection_is_bounded_and_does_not_change_saved_evidence():
    saved = {"data": {"trader_context": "BTC focus. Contact a@example.com https://private.example " + "x" * 800,
                      "portfolio_goal": "Cash 20%, BTC 80%", "email": "a@example.com",
                      "api_secret": "never-send", "crypto_pct": 80}}
    projected = minimize_provider_tool_payload(saved)
    assert len(projected["data"]["trader_context"]) <= 500
    assert "a@example.com" not in json.dumps(projected)
    assert "private.example" not in json.dumps(projected)
    assert "never-send" not in json.dumps(projected)
    assert projected["data"]["crypto_pct"] == 80
    assert saved["data"]["email"] == "a@example.com"


def test_stateless_tool_round_replays_local_calls_and_encrypted_reasoning():
    call = SimpleNamespace(type="function_call", call_id="call-1", name="get_saved_setup_inventory", arguments="{}")
    reasoning = SimpleNamespace(type="reasoning", model_dump=lambda **_: {
        "type": "reasoning", "id": "rs-1", "summary": [], "encrypted_content": "opaque-reasoning"})
    replies = [SimpleNamespace(id="resp-1", output=[reasoning, call], output_text="", status="completed"),
               SimpleNamespace(id="resp-2", output=[], output_text="Geen setups opgeslagen.", status="completed")]
    requests = []
    async def create(**kwargs):
        requests.append(kwargs)
        return replies.pop(0)
    execute = AsyncMock(return_value={"status": "completed", "results": []})
    result = asyncio.run(FinnResponsesLoop(client=SimpleNamespace(responses=SimpleNamespace(create=create)), executor=execute).run(
        message="Welke setups heb ik?", instructions="Answer from saved facts.", previous_response_id="old-stored-response"))
    assert result.response_id_reusable is False
    assert execute.await_count == 1
    for request in requests:
        assert request["store"] is False
        assert "previous_response_id" not in request
    replay = requests[1]["input"]
    assert replay[0]["role"] == "user"
    assert any(item.get("encrypted_content") == "opaque-reasoning" for item in replay)
    assert any(item.get("type") == "function_call" and item["call_id"] == "call-1" for item in replay)
    assert any(item.get("type") == "function_call_output" and item["call_id"] == "call-1" for item in replay)


def test_generic_structured_responses_explicitly_disable_provider_storage():
    request = build_structured_response_request(model_name="test-model", prompt="Synthetic input", system_role="test",
        output_spec=StructuredOutputSpec(name="example", schema={"type": "object", "properties": {}, "additionalProperties": False}), max_output_tokens=100)
    assert request["store"] is False
