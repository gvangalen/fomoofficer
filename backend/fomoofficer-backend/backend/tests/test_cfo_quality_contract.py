import json, hashlib
from datetime import datetime,timezone
from uuid import uuid4
import pytest
from pydantic import ValidationError
from backend.schemas.cfo_quality_schema import QualityBatchManifest, STAGES
from backend.services.cfo_quality_contract import aggregate_reviews,unknown_steps,intake_metadata,case_outcome,technical_summary
from backend.services.cfo_quality_import_service import load_manifest


def case(statuses):
 return {'steps':[{'stage':s,'status':v,'reason_code':'verified' if v=='PASS' else 'missing_evidence'} for s,v in zip(STAGES,statuses)]}

@pytest.mark.parametrize('statuses,passed,fully',[
 (['PASS']*4,1,1),(['PASS','FAIL','PASS','PASS'],0,1),
 (['PASS','UNKNOWN','PASS','PASS'],0,0),(['NOT_APPLICABLE']*4,0,0),
 (['UNKNOWN']*4,0,0),(['FAIL','UNKNOWN','PASS','PASS'],0,0)])
def test_full_question_denominator_never_promotes_unknown_or_na(statuses,passed,fully):
 d=aggregate_reviews([case(statuses)],selected_questions=2)
 assert d['all_four_pass_questions']==passed and d['fully_assessed_questions']==fully
 assert d['confirmed_success_pct']==passed/2*100
 assert d['all_four_pass_pct']==(passed/fully*100 if fully else None)
 assert d['assessment_coverage_pct']==fully/2*100


def test_cell_success_is_not_question_success():
 d=aggregate_reviews([case(['FAIL','PASS','PASS','PASS']),case(['PASS','FAIL','PASS','PASS'])])
 assert sum(s['PASS'] for s in d['steps'])==6
 assert d['all_four_pass_pct']==0 and d['all_four_pass_questions']==0
 assert d['first_observed_failures']==[{'stage':'understanding','count':1},{'stage':'sources','count':1}]


def test_empty_and_unknown_are_not_100_percent():
 for data in [[],[case(['UNKNOWN']*4)]]:
  d=aggregate_reviews(data)
  assert d['all_four_pass_pct'] is None
  assert all(s['pass_pct'] is None for s in d['steps'])


def test_selected_count_does_not_hide_unreviewed():
 d=aggregate_reviews([case(['PASS']*4)],10)
 assert d['all_four_pass_pct']==100 and d['assessment_coverage_pct']==10 and d['confirmed_success_pct']==10


def test_first_failure_is_only_observed_and_not_promoted_to_root_cause():
 d=aggregate_reviews([case(['UNKNOWN','FAIL','FAIL','PASS'])])
 assert d['first_observed_failures']==[{'stage':'sources','count':1}]
 assert 'root_cause' not in d


def test_intake_configuration_is_not_actual_model_proof(monkeypatch):
 monkeypatch.setenv('TRADAMIND_BUILD_COMMIT_SHA','a'*40);monkeypatch.setenv('FINN_RESPONSES_CHAT_MODEL','gpt-4.1');monkeypatch.setenv('FINN_V2_RESPONSES_MODEL','other-component')
 assert intake_metadata()=={'schema_version':'cfo_quality_intake.v1','intake_release_sha':'a'*40,'configured_model_id':'gpt-4.1'}
 monkeypatch.setenv('TRADAMIND_BUILD_COMMIT_SHA','bad sha');monkeypatch.setenv('FINN_RESPONSES_CHAT_MODEL','private\nvalue')
 assert intake_metadata()['intake_release_sha'] is None and intake_metadata()['configured_model_id'] is None


def test_technical_completion_cannot_be_semantic_or_ui_success():
 x=technical_summary([{'status':'completed','metadata_schema':None,'latency_ms':float('nan')}])
 assert x['completed_runs']==1 and x['metadata_coverage_pct']==0
 assert x['publication_parity']==x['client_receipt']==x['ui_observation']=='UNKNOWN'
 assert x['average_latency_ms'] is None
 assert unknown_steps()==[{'stage':s,'status':'UNKNOWN','reason_code':'not_reviewed'} for s in STAGES]


def manifest():
 return {'schema_version':'cfo_quality.v1','rubric_version':'four_stage.v1','batch_id':str(uuid4()),'revision':1,
 'supersedes_batch_id':None,'dataset':'qa','method':'independent_qa','release_sha':'a'*40,
 'evaluation_set_sha256':None,'observed_at':'2026-12-29T00:00:00Z','observed_precision':'day','selected_questions':1,
 'provenance':{'report_sha256':'b'*64,'evidence_commit_sha':'c'*40},'cases':[{'case_key':'A1',**{s:{'status':'PASS','reason_code':'verified'} for s in STAGES}}]}

@pytest.mark.parametrize('field,value', [('question','private'),('answer','private'),('user_id',99),('owner_id',99),('email','x@example.com'),('raw_sdk',{}),('prompt','private')])
def test_private_or_uncontracted_manifest_fields_rejected(field,value):
 x=manifest();x[field]=value
 with pytest.raises(ValidationError):QualityBatchManifest.model_validate(x)

@pytest.mark.parametrize('mutate',[
 lambda x:x.update(dataset='production'),lambda x:x.update(dataset='runtime_technical'),
 lambda x:x.update(method='model_judge'),lambda x:x.update(selected_questions=True),
 lambda x:x.update(selected_questions=0),lambda x:x.update(rubric_version='other'),
 lambda x:x.update(observed_at='2026-12-29T00:00:00'),
 lambda x:x.update(observed_at='2026-12-29T12:00:00Z'),
 lambda x:x.update(observed_at='2026-12-29T00:00:00+12:00'),
 lambda x:x.update(evaluation_set_sha256='privatevalue'),
 lambda x:x['cases'].append(dict(x['cases'][0])),
 lambda x:x['cases'][0]['sources'].update(reason_code='private explanation'),
 lambda x:x['cases'][0]['sources'].update(status='UNKNOWN',reason_code='verified'),
 lambda x:x.update(revision=2),
])
def test_closed_manifest_contract(mutate):
 x=manifest();mutate(x)
 with pytest.raises(ValidationError):QualityBatchManifest.model_validate(x)


def test_manifest_import_hashes_actual_report_and_no_duplicatekeys(tmp_path):
 report=tmp_path/'report.md';report.write_text('Sanitized fixed QA report.');x=manifest()
 x['provenance']['report_sha256']=hashlib.sha256(report.read_bytes()).hexdigest()
 path=tmp_path/'manifest.json';path.write_text(json.dumps(x));m,digest=load_manifest(path,report)
 assert m.dataset=='qa' and len(digest)==64
 report.write_text('Different report')
 with pytest.raises(ValueError,match='digest_mismatch'):load_manifest(path,report)
 path.write_text('{"schema_version":"a","schema_version":"b"}')
 with pytest.raises(ValueError,match='duplicate'):load_manifest(path,report)


def test_manifest_symlink_refused(tmp_path):
 p=tmp_path/'input.json';p.write_text('{}');s=tmp_path/'link.json';s.symlink_to(p)
 with pytest.raises(ValueError,match='regular'):load_manifest(s,p)


def test_cli_invalid_manifest_does_not_log_private_values(tmp_path):
 import subprocess,sys,os
 p=tmp_path/'manifest.json';r=tmp_path/'report.md';r.write_text('safe')
 x=manifest();x['private_prompt']='PRIVATE_PAYLOAD_SENTINEL';x['api_key']='PRIVATE_KEY_SENTINEL';p.write_text(json.dumps(x))
 from pathlib import Path
 proc=subprocess.run([sys.executable,'-m','backend.scripts.import_cfo_quality_reviews','--manifest',str(p),'--report',str(r)],capture_output=True,text=True,cwd=Path(__file__).parents[2])
 assert proc.returncode!=0
 assert 'quality_import_validation_failed' in proc.stderr
 assert 'PRIVATE_PAYLOAD_SENTINEL' not in proc.stdout+proc.stderr and 'PRIVATE_KEY_SENTINEL' not in proc.stdout+proc.stderr


def test_weekly_trend_sums_counts_not_daily_percentages():
 from backend.services.admin_cfo_quality_service import weekly_rows
 a=aggregate_reviews([case(['PASS']*4)])
 b=aggregate_reviews([case(['FAIL','PASS','PASS','PASS'])]*9)
 rows=weekly_rows([{'period':'2026-12-28','technical_runs':4,'reviews':a},{'period':'2026-12-29','technical_runs':6,'reviews':b}])
 assert len(rows)==1 and rows[0]['iso_week']=='2026-W53' and rows[0]['period']=='2026-12-28'
 assert rows[0]['technical_runs']==10 and rows[0]['reviews']['all_four_pass_pct']==10
 assert rows[0]['reviews']['steps'][0]['pass_pct']==10


def test_comparison_requires_explicit_same_set_not_matching_case_labels():
 from backend.services.admin_cfo_quality_service import comparison_summary
 releases=[{'release_sha':'a'*40},{'release_sha':'b'*40}]
 batches=[{'evaluation_set_sha256':None,'rubric_version':'four_stage.v1','method':'independent_qa','dataset':'qa'}]*2
 assert comparison_summary(batches,releases)['status']=='INSUFFICIENT_COMPARABLE_DATA'
 batches=[dict(x,evaluation_set_sha256='e'*64) for x in batches]
 assert comparison_summary(batches,releases)['status']=='DESCRIPTIVE_ONLY'
 batches[1]['method']='human_review'
 assert comparison_summary(batches,releases)['reason_code']=='MIXED_REVIEW_CONTRACTS'


def test_runtime_intake_metadata_overrides_untrusted_create_kwargs_without_extra_io(monkeypatch):
 import asyncio
 from unittest.mock import MagicMock,AsyncMock
 from backend.infrastructure.repositories.finn_v2_run_repository import FinnV2RunRepository
 monkeypatch.setenv('TRADAMIND_BUILD_COMMIT_SHA','d'*40)
 monkeypatch.setenv('FINN_RESPONSES_CHAT_MODEL','gpt-4.1')
 session=MagicMock();session.flush=AsyncMock();session.execute=AsyncMock()
 repo=FinnV2RunRepository(session)
 row=asyncio.run(repo.create(id='test-run',conversation_id='test-conv',user_id=1,message='PRIVATE_ORIGINAL_UNCHANGED',quality_metadata_json={'message':'PRIVATE_INJECTED','intake_release_sha':'f'*40}))
 assert row.message=='PRIVATE_ORIGINAL_UNCHANGED'
 assert row.quality_metadata_json=={'schema_version':'cfo_quality_intake.v1','intake_release_sha':'d'*40,'configured_model_id':'gpt-4.1'}
 session.add.assert_called_once_with(row);session.flush.assert_awaited_once();session.execute.assert_not_awaited()


def test_reviewed_unknown_and_na_do_not_become_full_pass():
 a={'steps':[{'stage':s,'status':'UNKNOWN','reason_code':'missing_evidence'} for s in STAGES]}
 b={'steps':[{'stage':s,'status':'NOT_APPLICABLE','reason_code':'not_applicable'} for s in STAGES]}
 d=aggregate_reviews([a,b]);assert d['reviewed_questions']==2
 assert d['fully_assessed_questions']==0 and d['all_four_pass_pct'] is None


def test_complete_import_inventory_includes_pending_unknown_cases():
 x=manifest();x['selected_questions']=2
 with pytest.raises(ValidationError):QualityBatchManifest.model_validate(x)
 pending={'case_key':'A2',**{s:{'status':'UNKNOWN','reason_code':'not_reviewed'} for s in STAGES}}
 x['cases'].append(pending);assert len(QualityBatchManifest.model_validate(x).cases)==2
