"""Text-free admin quality projection. Never reads message/answer/source payloads."""
from datetime import datetime,timedelta,timezone
import json, re, math
from sqlalchemy import text
from backend.schemas.cfo_quality_schema import QualityCase, RUBRIC_VERSION, SCHEMA_VERSION, STAGES
from backend.services.cfo_quality_contract import (aggregate_reviews,technical_summary,unknown_steps,
 case_outcome,safe_sha,safe_model,RUN_STATUSES,TRANSPORTS)

DATASETS=('runtime_technical','qa','synthetic')
METHODS=('all','independent_qa','human_review','synthetic_test')
from backend.services.cfo_turn_signals import safe_signals, FIELDS

# Fixed field names and categorical constants only, no run data interpolated.
SIGNAL_END = "status IN ('completed','clarification_required','unavailable','failed','downgraded','rejected','blocked','canceled','cancelled')"
SIGNAL_COUNTS = ", ".join(
    f"COUNT(*) FILTER (WHERE {SIGNAL_END} AND quality_signals_json->>'{field}'='{value}') AS n_{field}_{value}"
    for field, values in FIELDS.items() for value in values if value != "unknown"
)
TECH_SELECT = """id,created_at,completed_at,status,transport,quality_signals_json,
 CASE WHEN jsonb_typeof(quality_metadata_json)='object' AND quality_metadata_json->>'schema_version'='cfo_quality_intake.v1'
 THEN quality_metadata_json->>'schema_version' END AS metadata_schema,
 CASE WHEN quality_metadata_json->>'intake_release_sha' ~ '^[0-9a-f]{40}$'
 THEN quality_metadata_json->>'intake_release_sha' END AS release_sha,
 CASE WHEN quality_metadata_json->>'configured_model_id' ~ '^[A-Za-z][A-Za-z0-9_.:-]{0,79}$'
 THEN quality_metadata_json->>'configured_model_id' END AS configured_model_id,
 CASE WHEN completed_at>=created_at THEN EXTRACT(EPOCH FROM(completed_at-created_at))*1000 END AS latency_ms"""

class QualityUnavailable(Exception): pass


def filters(days=30, release=None, dataset='runtime_technical', method='all'):
    if type(days) is not int or days<1 or days>90:raise ValueError('quality_days_invalid')
    if release is not None and safe_sha(release) is None:raise ValueError('quality_release_invalid')
    if dataset not in DATASETS or method not in METHODS:raise ValueError('quality_filter_invalid')
    if dataset=='runtime_technical' and method!='all':raise ValueError('runtime_has_no_review_method')
    return {'days':days,'release':release,'dataset':dataset,'method':method}


def serialize_technical_case(row):
    steps=unknown_steps();status=row.get('status')
    return {'case_id':'run:'+str(row['id']),'dataset':'runtime_technical','method':None,
     'release_sha':safe_sha(row.get('release_sha')),'rubric_version':RUBRIC_VERSION,
     'observed_at':row.get('created_at'),'observed_precision':'instant','outcome':'UNKNOWN',
     'first_observed_failure':None,'steps':steps,'provenance':None,
     'technical':{'signals':safe_signals(row.get('quality_signals_json')),'run_status':status if status in RUN_STATUSES else 'unknown',
        'transport':row.get('transport') if row.get('transport') in TRANSPORTS else 'unknown',
        'configured_model_id':safe_model(row.get('configured_model_id')),'actual_model_id':None,
        'intake_release_sha':safe_sha(row.get('release_sha')),'completed_at':row.get('completed_at'),
        'publication_parity':'UNKNOWN','client_receipt':'UNKNOWN','ui_observation':'UNKNOWN'}}


def serialize_review_case(batch, item):
    case=QualityCase.model_validate(item);steps=[{'stage':s,**getattr(case,s).model_dump()} for s in STAGES]
    return {'case_id':f"qa:{batch['batch_id']}:{case.case_key}",'dataset':batch['dataset'],'method':batch['method'],
      'release_sha':safe_sha(batch['release_sha']),'rubric_version':batch['rubric_version'],
      'observed_at':batch['observed_at'],'observed_precision':batch['observed_precision'],
      'outcome':case_outcome(steps),'first_observed_failure':next((s['stage'] for s in steps if s['status']=='FAIL'),None),
      'steps':steps,'technical':None,'provenance':{'report_sha256':batch['report_sha256'],
       'evidence_commit_sha':batch['evidence_commit_sha'],'batch_id':str(batch['batch_id']),
       'revision':batch['revision'],'manifest_sha256':batch['manifest_sha256'],
       'evaluation_set_sha256':batch.get('evaluation_set_sha256')}}


class AdminCfoQualityService:
    def __init__(self,db):self.db=db

    def _params(self,f):
        return {'cutoff':datetime.now(timezone.utc)-timedelta(days=f['days']),
                'release':f['release'],'dataset':f['dataset'],'method':f['method'],
                'retention_cutoff':datetime.now(timezone.utc)-timedelta(days=90)}

    async def _technical_overview(self,f):
        p=self._params(f)
        where="(visibility='visible' OR feature_mode='visible_readonly') AND created_at>=:cutoff AND (CAST(:release AS TEXT) IS NULL OR quality_metadata_json->>'intake_release_sha'=CAST(:release AS TEXT))"
        row=(await self.db.execute(text(f"""SELECT COUNT(*) AS total_runs,
 {SIGNAL_COUNTS},
 COUNT(*) FILTER(WHERE status IN ('completed','clarification_required','unavailable','failed','downgraded','rejected','blocked','canceled','cancelled') AND quality_signals_json->>'v'='turn.v1') AS observed_turns,
 COUNT(*) FILTER(WHERE quality_metadata_json->>'schema_version'='cfo_quality_intake.v1') AS metadata_present,
 COUNT(*) FILTER(WHERE {SIGNAL_END}) AS terminal_runs,
 COUNT(*) FILTER(WHERE status='completed') AS completed_runs,
 COUNT(*) FILTER(WHERE status IN ('failed','unavailable','downgraded','rejected','blocked')) AS failed_runs,
 AVG(EXTRACT(EPOCH FROM(completed_at-created_at))*1000) FILTER(WHERE completed_at>=created_at) AS average_latency_ms
 FROM finn_v2_runs WHERE {where}"""),p)).mappings().one()
        from backend.services.cfo_quality_contract import percent
        result={k:int(row[k] or 0) for k in ('total_runs','metadata_present','terminal_runs','completed_runs','failed_runs')}
        result['observed_turns']=int(row.get('observed_turns') or 0)
        result['signals']={}
        for field, values in FIELDS.items():
            counts={v:int(row.get(f'n_{field}_{v}') or 0) for v in values if v!='unknown'}
            counts['unknown']=result['terminal_runs']-sum(counts.values())
            result['signals'][field]=counts
        result.update(metadata_coverage_pct=percent(result['metadata_present'],result['total_runs']),
         in_progress_runs=result['total_runs']-result['terminal_runs'],
         average_latency_ms=round(float(row['average_latency_ms']),2) if row['average_latency_ms'] is not None and math.isfinite(float(row['average_latency_ms'])) else None,
         publication_parity='UNKNOWN',client_receipt='UNKNOWN',ui_observation='UNKNOWN',configured_model_ids=[],intake_release_shas=[])
        groups=(await self.db.execute(text(f"""SELECT date_trunc('day',created_at AT TIME ZONE 'UTC')::date AS period,
 CASE WHEN quality_metadata_json->>'intake_release_sha' ~ '^[0-9a-f]{{40}}$' THEN quality_metadata_json->>'intake_release_sha' END AS release_sha,
 CASE WHEN quality_metadata_json->>'configured_model_id' ~ '^[A-Za-z][A-Za-z0-9_.:-]{{0,79}}$' THEN quality_metadata_json->>'configured_model_id' END AS configured_model_id,
 COUNT(*) AS n FROM finn_v2_runs WHERE {where} GROUP BY 1,2,3 ORDER BY 1,2,3"""),p)).mappings().all()
        release_counts={};day_counts={}
        for g in groups:
            key=g['release_sha'];release_counts[key]=release_counts.get(key,0)+int(g['n']);day=str(g['period']);day_counts[day]=day_counts.get(day,0)+int(g['n'])
        result['intake_release_shas']=sorted(k for k in release_counts if k)
        result['configured_model_ids']=sorted({m for g in groups if (m:=safe_model(g.get('configured_model_id')))})
        return result,[{'period':day,'technical_runs':n,'reviews':aggregate_reviews([])} for day,n in sorted(day_counts.items())],[{'release_sha':sha,'technical_runs':n,'reviews':aggregate_reviews([])} for sha,n in release_counts.items()]

    def _review_where(self):
        return """b.expired_at IS NULL AND b.cases_json IS NOT NULL AND b.imported_at>=:retention_cutoff AND b.observed_at>=:cutoff AND b.dataset=:dataset
 AND (CAST(:release AS TEXT) IS NULL OR b.release_sha=CAST(:release AS TEXT)) AND (:method='all' OR b.method=:method)
 AND NOT EXISTS(SELECT 1 FROM cfo_quality_review_batches n WHERE n.supersedes_batch_id=b.batch_id)"""

    async def _review_budget(self,f):
        stats=(await self.db.execute(text(f"""SELECT COUNT(*) AS batches,
 COALESCE(SUM(jsonb_array_length(cases_json)),0) AS cases,
 COALESCE(SUM(octet_length(cases_json::text)),0) AS bytes
 FROM cfo_quality_review_batches b WHERE {self._review_where()}"""),self._params(f))).mappings().one()
        if int(stats['batches'])>200 or int(stats['cases'])>5000 or int(stats['bytes'])>8*1024*1024:
            raise QualityUnavailable('quality_review_window_exceeds_limit')
        return int(stats['cases'])

    async def _review_batches(self,f):
        await self._review_budget(f)
        return (await self.db.execute(text(f"""SELECT batch_id,revision,dataset,method,release_sha,rubric_version,
 observed_at,observed_precision,selected_questions,manifest_sha256,report_sha256,evidence_commit_sha,cases_json,evaluation_set_sha256
 FROM cfo_quality_review_batches b WHERE {self._review_where()}
 ORDER BY observed_at DESC,batch_id LIMIT 200"""),self._params(f))).mappings().all()

    async def overview(self,**kwargs):
        f=filters(**kwargs);batches=[];cases=[]
        if f['dataset']=='runtime_technical':technical,trends,releases=await self._technical_overview(f)
        else:
            technical=technical_summary([]);trends=[];releases=[];batches=await self._review_batches(f)
            for b in batches:
                for item in b['cases_json']:cases.append(serialize_review_case(b,item))
            for period in sorted({str(b['observed_at'].date()) for b in batches}):
                bs=[b for b in batches if str(b['observed_at'].date())==period];ids={str(b['batch_id']) for b in bs}
                cs=[c for c in cases if c['provenance']['batch_id'] in ids]
                trends.append({'period':period,'technical_runs':0,'reviews':aggregate_reviews(cs,sum(b['selected_questions'] for b in bs))})
            for sha in sorted({b['release_sha'] for b in batches}):
                bs=[b for b in batches if b['release_sha']==sha];cs=[c for c in cases if c['release_sha']==sha]
                releases.append({'release_sha':sha,'technical_runs':0,'reviews':aggregate_reviews(cs,sum(b['selected_questions'] for b in bs))})
        return {'schema_version':SCHEMA_VERSION,'rubric_version':RUBRIC_VERSION,'filters':f,'technical':technical,
         'reviews':aggregate_reviews(cases,sum(b['selected_questions'] for b in batches)),
         'options':{'datasets':list(DATASETS),'methods':list(METHODS),'releases':sorted({x['release_sha'] for x in releases if x['release_sha']})},
         'trends':weekly_rows(trends),'trend_grain':'iso_week_utc','releases':releases,'comparison':comparison_summary(batches,releases),
         'availability':{'technical':'available','reviews':'available'}}

    async def cases(self,*,limit=25,offset=0,**kwargs):
        f=filters(**kwargs)
        if type(limit)is not int or not 1<=limit<=100 or type(offset)is not int or not 0<=offset<=10000:raise ValueError('quality_pagination_invalid')
        if f['dataset']=='runtime_technical':
            p={**self._params(f),'limit':limit,'offset':offset}
            where="(visibility='visible' OR feature_mode='visible_readonly') AND created_at>=:cutoff AND (CAST(:release AS TEXT) IS NULL OR quality_metadata_json->>'intake_release_sha'=CAST(:release AS TEXT))"
            total=(await self.db.execute(text(f'SELECT COUNT(*) FROM finn_v2_runs WHERE {where}'),p)).scalar_one()
            rows=(await self.db.execute(text(f'SELECT {TECH_SELECT} FROM finn_v2_runs WHERE {where} ORDER BY created_at DESC,id LIMIT :limit OFFSET :offset'),p)).mappings().all()
            items=[serialize_technical_case(r) for r in rows]
        else:
            total=await self._review_budget(f)
            rows=(await self.db.execute(text(f'''SELECT b.batch_id,b.revision,b.dataset,b.method,b.release_sha,b.rubric_version,
 b.observed_at,b.observed_precision,b.manifest_sha256,b.report_sha256,b.evidence_commit_sha,b.evaluation_set_sha256,item.case_json
 FROM cfo_quality_review_batches b CROSS JOIN LATERAL jsonb_array_elements(b.cases_json) WITH ORDINALITY AS item(case_json,position)
 WHERE {self._review_where()} ORDER BY b.observed_at DESC,b.batch_id,item.position LIMIT :limit OFFSET :offset'''),
 {**self._params(f),'limit':limit,'offset':offset})).mappings().all()
            items=[serialize_review_case(row,row['case_json']) for row in rows]
        return {'items':items,'total':int(total),'limit':limit,'offset':offset,'filters':f}

    async def detail(self,case_id):
        if not isinstance(case_id,str) or len(case_id)>180:raise ValueError('quality_case_id_invalid')
        cutoff=datetime.now(timezone.utc)-timedelta(days=90)
        if case_id.startswith('run:') and re.fullmatch(r'[A-Za-z0-9_.-]{1,140}',case_id[4:]):
            row=(await self.db.execute(text(f'SELECT {TECH_SELECT} FROM finn_v2_runs WHERE id=:id AND (visibility=\'visible\' OR feature_mode=\'visible_readonly\') AND created_at>=:cutoff'),{'id':case_id[4:],'cutoff':cutoff})).mappings().first()
            return serialize_technical_case(row) if row else None
        if case_id.startswith('qa:'):
            parts=case_id.split(':')
            if len(parts)!=3:raise ValueError('quality_case_id_invalid')
            from uuid import UUID
            batch_id=str(UUID(parts[1]));key=parts[2]
            rows=(await self.db.execute(text('''SELECT batch_id,revision,dataset,method,release_sha,rubric_version,observed_at,observed_precision,
 selected_questions,manifest_sha256,report_sha256,evidence_commit_sha,cases_json,evaluation_set_sha256 FROM cfo_quality_review_batches WHERE expired_at IS NULL AND cases_json IS NOT NULL AND batch_id=:id AND imported_at>=:cutoff'''),{'id':batch_id,'cutoff':cutoff})).mappings().all()
            if rows:
                return next((serialize_review_case(rows[0],item) for item in rows[0]['cases_json'] if item.get('case_key')==key),None)
            return None
        raise ValueError('quality_case_id_invalid')


def weekly_rows(daily_rows):
    """ISO-week UTC buckets; sum evidence counts then recompute rates."""
    from datetime import date
    from backend.services.cfo_quality_contract import percent
    grouped={}
    for daily in daily_rows:
        day=date.fromisoformat(daily['period']);monday=day-timedelta(days=day.weekday());key=monday.isoformat()
        if key not in grouped:
            year,week,_=day.isocalendar()
            grouped[key]={'period':key,'iso_week':f'{year}-W{week:02d}','technical_runs':0,'reviews':aggregate_reviews([])}
        target=grouped[key];target['technical_runs']+=daily['technical_runs'];a=target['reviews'];b=daily['reviews']
        for field in ('selected_questions','reviewed_questions','fully_assessed_questions','all_four_pass_questions'):a[field]+=b[field]
        for dst,src in zip(a['steps'],b['steps']):
            for status in ('PASS','FAIL','UNKNOWN','NOT_APPLICABLE'):dst[status]+=src[status]
        counts={x['stage']:x['count'] for x in a['first_observed_failures']}
        for entry in b['first_observed_failures']:counts[entry['stage']]=counts.get(entry['stage'],0)+entry['count']
        a['first_observed_failures']=[{'stage':s,'count':counts[s]} for s in STAGES if counts.get(s)]
    for bucket in grouped.values():
        a=bucket['reviews'];a['all_four_pass_pct']=percent(a['all_four_pass_questions'],a['fully_assessed_questions'])
        a['assessment_coverage_pct']=percent(a['fully_assessed_questions'],a['selected_questions'])
        a['confirmed_success_pct']=percent(a['all_four_pass_questions'],a['selected_questions'])
        for row in a['steps']:
            row['assessed']=row['PASS']+row['FAIL'];row['pass_pct']=percent(row['PASS'],row['assessed'])
    return [grouped[key] for key in sorted(grouped)]


def comparison_summary(batches,releases):
    if len(releases)<2:return {'status':'INSUFFICIENT_COMPARABLE_DATA','reason_code':'NOT_ENOUGH_RELEASES'}
    if not batches or any(not b.get('evaluation_set_sha256') for b in batches):
        return {'status':'INSUFFICIENT_COMPARABLE_DATA','reason_code':'EVALUATION_SET_UNKNOWN'}
    if len({b['evaluation_set_sha256'] for b in batches})!=1:
        return {'status':'INSUFFICIENT_COMPARABLE_DATA','reason_code':'MIXED_EVALUATION_SETS'}
    if any(len({b[field] for b in batches})!=1 for field in ('rubric_version','method','dataset')):
        return {'status':'INSUFFICIENT_COMPARABLE_DATA','reason_code':'MIXED_REVIEW_CONTRACTS'}
    b=batches[0]
    return {'status':'DESCRIPTIVE_ONLY','reason_code':'SAME_EVALUATION_SET',
      'evaluation_set_sha256':b['evaluation_set_sha256'],'rubric_version':b['rubric_version'],
      'method':b['method'],'dataset':b['dataset'],'release_count':len(releases)}
