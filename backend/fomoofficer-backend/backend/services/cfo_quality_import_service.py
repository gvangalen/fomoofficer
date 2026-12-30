"""Offline-only import of explicitly published, sanitized QA case grades."""
import hashlib,json
from pathlib import Path
from backend.schemas.cfo_quality_schema import QualityBatchManifest

MAX_MANIFEST_BYTES=2_000_000
MAX_REPORT_BYTES=2_000_000

def _unique_object(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError('quality_duplicate_json_key')
        result[key]=value
    return result

def load_manifest(manifest_path, report_path):
    p=Path(manifest_path);report=Path(report_path)
    if p.is_symlink() or report.is_symlink() or not p.is_file() or not report.is_file():
        raise ValueError('quality_import_regular_files_required')
    if p.stat().st_size>MAX_MANIFEST_BYTES or report.stat().st_size>MAX_REPORT_BYTES:
        raise ValueError('quality_import_file_too_large')
    raw=p.read_bytes();data=json.loads(raw,object_pairs_hook=_unique_object)
    try:manifest=QualityBatchManifest.model_validate(data)
    except Exception:raise ValueError('quality_manifest_invalid') from None
    actual=hashlib.sha256(report.read_bytes()).hexdigest()
    if actual!=manifest.provenance.report_sha256:raise ValueError('quality_report_digest_mismatch')
    canonical=json.dumps(manifest.model_dump(mode='json'),sort_keys=True,separators=(',',':'),ensure_ascii=True)
    return manifest,hashlib.sha256(canonical.encode()).hexdigest()


def import_manifest(connection,manifest,digest):
    """Caller owns transaction; no UPDATE, no raw report content is persisted."""
    with connection.cursor() as c:
        c.execute('SELECT pg_advisory_xact_lock(hashtext(%s))',(str(manifest.batch_id),))
        c.execute('SELECT manifest_sha256 FROM cfo_quality_review_batches WHERE batch_id=%s',(str(manifest.batch_id),))
        old=c.fetchone()
        if old:
            if old[0]!=digest:raise ValueError('quality_batch_id_conflict')
            return 'already_imported'
        if manifest.supersedes_batch_id:
            c.execute('''SELECT revision,dataset,method,release_sha,rubric_version,selected_questions,cases_json,evaluation_set_sha256,observed_at,observed_precision
 FROM cfo_quality_review_batches WHERE batch_id=%s FOR UPDATE''',(str(manifest.supersedes_batch_id),))
            prev=c.fetchone()
            if not prev or tuple(prev[:6])!=(manifest.revision-1,manifest.dataset,manifest.method,manifest.release_sha,manifest.rubric_version,manifest.selected_questions):
                raise ValueError('quality_revision_lineage_mismatch')
            if prev[8] != manifest.observed_at or prev[9] != manifest.observed_precision:
                raise ValueError('quality_revision_observation_mismatch')
            if prev[7] != manifest.evaluation_set_sha256:
                raise ValueError('quality_revision_set_mismatch')
            if prev[6] is None:raise ValueError('quality_revision_source_expired')
            if {r['case_key'] for r in prev[6]}!={r.case_key for r in manifest.cases}:
                raise ValueError('quality_revision_case_set_mismatch')
        c.execute('''INSERT INTO cfo_quality_review_batches(batch_id,revision,supersedes_batch_id,dataset,method,release_sha,
 rubric_version,observed_at,observed_precision,selected_questions,manifest_sha256,report_sha256,evidence_commit_sha,cases_json,evaluation_set_sha256)
 VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s)''',(
 str(manifest.batch_id),manifest.revision,str(manifest.supersedes_batch_id) if manifest.supersedes_batch_id else None,
 manifest.dataset,manifest.method,manifest.release_sha,manifest.rubric_version,manifest.observed_at,manifest.observed_precision,
 manifest.selected_questions,digest,manifest.provenance.report_sha256,manifest.provenance.evidence_commit_sha,
 json.dumps([case.model_dump() for case in manifest.cases],sort_keys=True),manifest.evaluation_set_sha256))
    return 'imported'
