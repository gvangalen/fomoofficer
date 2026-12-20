"""An accepted raw judge cannot waive a wrong explicit source time zone."""
import json
from pathlib import Path
import pytest
from backend.services.finn_v2_source_moment_claims import current_source_moments_supported


@pytest.mark.parametrize('case_index',[0,1,2])
def test_original_provider_clock_mismatch_is_rejected_even_with_correct_footer(case_index):
    fixture=json.loads((Path(__file__).parent/'fixtures/cfo_wrong_zone_public_answers.json').read_text())
    case=fixture['cases'][case_index]
    evidence=tuple(row for call in case['tool_trace'] for row in (call.get('result')or{}).get('results',[]))
    assert fixture['synthetic_local_only']
    assert evidence
    diagnostics=[]
    assert not current_source_moments_supported(case['answer'],evidence,question=case['question'],
        user_time_zone='Europe/Amsterdam',diagnostics=diagnostics)
    assert diagnostics
