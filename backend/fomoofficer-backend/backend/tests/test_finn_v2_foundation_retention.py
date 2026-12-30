from backend.services.finn_v2_run_service import FinnV2RunService


class _NestedTxn:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False


class _FakeSession:
    def __init__(self):
        self.private_audit_cutoffs = []
        self.quality_case_cutoffs = []

    def begin_nested(self):
        return _NestedTxn()

    async def execute(self, query, params=None):
        if params is not None:
            assert params["cutoff"]
            if "_private_coach_audit" in str(query):
                assert "FROM finn_v2_runs AS run" in str(query)
                assert "contract.user_id = run.user_id" in str(query)
                self.private_audit_cutoffs.append(params["cutoff"])
            elif "cfo_quality_review_batches" in str(query):
                self.quality_case_cutoffs.append(params["cutoff"])
                assert "cases_json=NULL" in str(query) or "DELETE FROM cfo_quality_review_batches" in str(query)
            else:
                assert "finn_memory_candidates" in str(query) or "finn_advice_decisions" in str(query)
        class Result:
            rowcount = 0
            def scalars(self):
                return self
            def all(self):
                return []
        return Result()

    async def flush(self):
        return None


class _FakeRunRepo:
    def __init__(self):
        self.redact_calls = []
        self.delete_calls = []
        self.quality_redact_calls = []

    async def redact_quality_metadata_older_than(self, cutoff):
        self.quality_redact_calls.append(cutoff)
        return 2

    async def redact_messages_older_than(self, cutoff):
        self.redact_calls.append(cutoff)
        return 3

    async def delete_traces_older_than(self, cutoff):
        self.delete_calls.append(cutoff)
        return 5


async def _run_retention():
    session = _FakeSession()
    service = FinnV2RunService(session)
    repo = _FakeRunRepo()
    service.runs = repo
    result = await service.apply_retention(message_days=30, trace_days=90)
    return repo, result, session


def test_retention_redacts_old_messages_and_deletes_old_traces():
    import asyncio

    repo, result, session = asyncio.run(_run_retention())

    assert result["messages_redacted"] == 3
    assert result["traces_deleted"] == 5
    assert result["private_coach_audits_redacted"] == 0
    assert len(session.private_audit_cutoffs) == 1
    assert session.private_audit_cutoffs[0] == repo.redact_calls[0]
    assert result["tool_results_redacted"] == 0
    assert result["tool_metadata_deleted"] == 0
    assert len(repo.redact_calls) == 1
    assert len(repo.delete_calls) == 1
    assert repo.delete_calls[0] < repo.redact_calls[0]

    assert result["quality_metadata_redacted"] == 2
    assert result["quality_reviews_expired"] == {"payloads_expired":0,"batches_deleted":0}
    assert len(repo.quality_redact_calls) == 1
    assert len(session.quality_case_cutoffs) == 2
    assert repo.quality_redact_calls[0] < repo.redact_calls[0]
