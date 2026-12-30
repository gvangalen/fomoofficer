"""Deterministic quality calculations and strictly bounded technical projection."""
from __future__ import annotations
from datetime import datetime, timezone
import math, os, re
from backend.schemas.cfo_quality_schema import STAGES, STATUSES, RUBRIC_VERSION

SHA = re.compile(r'^[0-9a-f]{40}$')
MODEL = re.compile(r'^[A-Za-z][A-Za-z0-9_.:-]{0,79}$')
TRANSPORTS = {'web','native','http','sse','poll','api','unknown'}
RUN_STATUSES = {'queued','accepted','pending','running','processing','completed','clarification_required',
 'unavailable','failed','downgraded','rejected','blocked','canceled','cancelled'}
TERMINAL = {'completed','clarification_required','unavailable','failed','downgraded','rejected','blocked','canceled','cancelled'}


def intake_metadata() -> dict:
    """Only server configuration; caller-supplied metadata is never trusted."""
    sha = os.getenv('TRADAMIND_BUILD_COMMIT_SHA','')
    model = os.getenv('FINN_RESPONSES_CHAT_MODEL','')
    return {'schema_version':'cfo_quality_intake.v1', 'intake_release_sha':sha if SHA.fullmatch(sha) else None,
            'configured_model_id':model if MODEL.fullmatch(model) else None}


def safe_sha(value):
    return value if isinstance(value,str) and SHA.fullmatch(value) else None


def safe_model(value):
    return value if isinstance(value,str) and MODEL.fullmatch(value) else None


def percent(numerator, denominator):
    return round(100.0*numerator/denominator,2) if denominator else None


def empty_steps():
    return [{'stage':s,**{status:0 for status in STATUSES},'assessed':0,'pass_pct':None} for s in STAGES]


def aggregate_reviews(cases: list[dict], selected_questions: int | None = None) -> dict:
    selected = len(cases) if selected_questions is None else selected_questions
    if selected < len(cases) or selected < 0:raise ValueError('quality_selected_count_invalid')
    steps=empty_steps();fully=all_pass=reviewed=0;failures={s:0 for s in STAGES}
    for case in cases:
        ordered=case['steps']
        if [x['stage'] for x in ordered] != list(STAGES):raise ValueError('quality_stage_order_invalid')
        statuses=[x['status'] for x in ordered]
        if any(s not in STATUSES for s in statuses):raise ValueError('quality_stage_status_invalid')
        for row,status in zip(steps,statuses):row[status]+=1
        if any(s in {'PASS','FAIL','NOT_APPLICABLE'} for s in statuses) or any(x.get('reason_code')=='missing_evidence' for x in ordered):reviewed+=1
        if all(s in {'PASS','FAIL'} for s in statuses):fully+=1
        if all(s=='PASS' for s in statuses):all_pass+=1
        for stage,status in zip(STAGES,statuses):
            if status=='FAIL':failures[stage]+=1;break
    for row in steps:
        row['assessed']=row['PASS']+row['FAIL'];row['pass_pct']=percent(row['PASS'],row['assessed'])
    return {'selected_questions':selected,'reviewed_questions':reviewed,'fully_assessed_questions':fully,
      'all_four_pass_questions':all_pass,'all_four_pass_pct':percent(all_pass,fully),
      'assessment_coverage_pct':percent(fully,selected),'confirmed_success_pct':percent(all_pass,selected),
      'steps':steps,'first_observed_failures':[{'stage':s,'count':failures[s]} for s in STAGES if failures[s]]}


def case_outcome(steps):
    statuses=[s['status'] for s in steps]
    if 'FAIL' in statuses:return 'FAIL'
    if all(s=='PASS' for s in statuses):return 'PASS'
    if all(s=='NOT_APPLICABLE' for s in statuses):return 'NOT_APPLICABLE'
    return 'UNKNOWN'


def unknown_steps():
    return [{'stage':s,'status':'UNKNOWN','reason_code':'not_reviewed'} for s in STAGES]


def technical_summary(rows):
    metadata=sum(r.get('metadata_schema')=='cfo_quality_intake.v1' for r in rows)
    latencies=[]
    for r in rows:
        value=r.get('latency_ms')
        if isinstance(value,(int,float)) and math.isfinite(value) and value>=0:latencies.append(float(value))
    return {'total_runs':len(rows),'metadata_present':metadata,'metadata_coverage_pct':percent(metadata,len(rows)),
      'terminal_runs':sum(r.get('status') in TERMINAL for r in rows),
      'completed_runs':sum(r.get('status')=='completed' for r in rows),
      'failed_runs':sum(r.get('status') in {'failed','unavailable','downgraded','rejected','blocked'} for r in rows),
      'in_progress_runs':sum(r.get('status') not in TERMINAL for r in rows),
      'average_latency_ms':round(sum(latencies)/len(latencies),2) if latencies else None,
      'publication_parity':'UNKNOWN','client_receipt':'UNKNOWN','ui_observation':'UNKNOWN',
      'configured_model_ids':sorted({x for r in rows if (x:=safe_model(r.get('configured_model_id')))}),
      'intake_release_shas':sorted({x for r in rows if (x:=safe_sha(r.get('release_sha')))})}
