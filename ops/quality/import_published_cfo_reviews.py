#!/usr/bin/env python3
"""Import exactly two committed, published CFO QA summaries atomically.

The caller supplies only a private fixed-name bundle and the deployed release.
Reports are digest-verified validation input, never persisted report content.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import logging
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

REPOSITORY = Path(__file__).resolve().parents[2]
BACKEND = REPOSITORY / 'backend/fomoofficer-backend'
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from backend.schemas.cfo_quality_schema import STAGES
from backend.services.cfo_quality_import_service import load_manifest, import_manifest

ALLOWLIST_SOURCE_COMMIT = '0f45863f450199eedbe44e1e9cda4f9dce40abac'
APPROVED = (
    {
        'stem': '114ede', 'batch_id': 'd5800768-96ce-55a1-8529-f70386130e93',
        'release_sha': '114ede0019f3234d90837d17362ffde9fec83fa9',
        'report_sha256': 'e998301380298531156cd216a4d465c601fb67bc8a08427b4854c4ddb7b912cb',
        'evidence_commit_sha': '02dbbfb65dabedcd73c8bf35a67fa76a34fc9be5',
        'raw_manifest_sha256': 'fda13ea39b17e7ca9e2fd3e143e3b08e716033d3a180e239c84c4e9246544fc0',
        'canonical_manifest_sha256': '4a22e95e42125d8bcba545de92dc8f1923554b0f5be353a89a4ee221ed5da2fc',
    },
    {
        'stem': '9972afe', 'batch_id': '9798b4e8-d817-589f-aed2-0597da963862',
        'release_sha': '9972afe3b01c2a8407c6a572c1c04ed7423e0ed5',
        'report_sha256': '65583249310bcd6feb58e171f05d8138867332cc05da7f78fb2ab9b894006c21',
        'evidence_commit_sha': 'fad211df0330d9cf0613a2efb17a6524de1c9464',
        'raw_manifest_sha256': '4df1c624fd1e8de5bd0ca431d153845d7d2e0420082a35a8359c6ecf35d94490',
        'canonical_manifest_sha256': '99c7784cb5bf08321ebb6a8380ada28ef70e02065c05c5ee9280c6b6c67ff6cb',
    },
)
FILES = frozenset(name for item in APPROVED for name in (
    f"qa-live12-{item['stem']}.json", f"qa-live12-{item['stem']}.report.md"))
MAX_FILE_BYTES = 256_000
MAX_BUNDLE_BYTES = 1_024_000
EXPECTED_COUNTS = {'batches': 2, 'questions': 24, 'cases': 24, 'stage_pass': 95,
                   'stage_fail': 1, 'stage_unknown': 0, 'stage_not_applicable': 0,
                   'fully_assessed_questions': 24, 'all_four_pass_questions': 23}
CASE_KEYS = {f'{letter}{number}' for letter in 'ABCD' for number in (1, 2, 3)}
SHA = re.compile(r'[0-9a-f]{40}', flags=re.ASCII)


class ImportRejected(Exception):
    """Only fixed categories authored in this module may become public errors."""


def verify_release(expected_release: str) -> None:
    if not SHA.fullmatch(expected_release):
        raise ImportRejected('PUBLISHED_QUALITY_RELEASE_INVALID')
    try:
        result = subprocess.run(['git', '-C', str(REPOSITORY), 'rev-parse', 'HEAD'],
                                check=True, capture_output=True, timeout=5)
        current = result.stdout.decode('ascii').strip()
    except Exception:
        raise ImportRejected('PUBLISHED_QUALITY_RELEASE_UNVERIFIED') from None
    if current != expected_release:
        raise ImportRejected('PUBLISHED_QUALITY_RELEASE_MISMATCH')


def read_bundle(directory: Path) -> dict[str, bytes]:
    """Read bounded regular files through an anchored directory FD, never links."""
    if not directory.is_absolute():
        raise ImportRejected('PUBLISHED_QUALITY_BUNDLE_INVALID')
    try:
        for path in [*reversed(directory.parents), directory]:
            info = path.lstat()
            if stat.S_ISLNK(info.st_mode) or info.st_uid not in (0, os.geteuid()):
                raise ValueError('unsafe_path')
            if stat.S_IMODE(info.st_mode) & 0o022:
                raise ValueError('writable_path')
        before = directory.lstat()
        if not stat.S_ISDIR(before.st_mode) or before.st_uid != os.geteuid() or stat.S_IMODE(before.st_mode) != 0o700:
            raise ValueError('private_directory_required')
        fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            opened = os.fstat(fd)
            if (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino):
                raise ValueError('directory_changed')
            if set(os.listdir(fd)) != FILES:
                raise ValueError('fixed_bundle_files_required')
            payloads = {}
            for name in sorted(FILES):
                file_fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
                try:
                    info = os.fstat(file_fd)
                    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
                            or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o600
                            or not 0 < info.st_size <= MAX_FILE_BYTES):
                        raise ValueError('private_bounded_regular_file_required')
                    chunks = []
                    size = 0
                    while True:
                        chunk = os.read(file_fd, min(65536, MAX_FILE_BYTES + 1 - size))
                        if not chunk:
                            break
                        size += len(chunk)
                        if size > MAX_FILE_BYTES:
                            raise ValueError('bounded_file_required')
                        chunks.append(chunk)
                    after = os.fstat(file_fd)
                    if size != info.st_size or (after.st_size, after.st_mtime_ns) != (info.st_size, info.st_mtime_ns):
                        raise ValueError('file_changed')
                    payloads[name] = b''.join(chunks)
                finally:
                    os.close(file_fd)
            if sum(map(len, payloads.values())) > MAX_BUNDLE_BYTES:
                raise ValueError('bundle_too_large')
            return payloads
        finally:
            os.close(fd)
    except Exception:
        raise ImportRejected('PUBLISHED_QUALITY_BUNDLE_INVALID') from None


def validate_bundle(directory: Path):
    payloads = read_bundle(directory)
    # Existing validator reads only our fixed, verified private snapshots, not a
    # path that can change between the anchored input read and validation.
    validated = []
    try:
        with tempfile.TemporaryDirectory(prefix='cfo-published-quality-') as name:
            private = Path(name)
            private.chmod(0o700)
            for item in APPROVED:
                manifest_name = f"qa-live12-{item['stem']}.json"
                report_name = f"qa-live12-{item['stem']}.report.md"
                if hashlib.sha256(payloads[manifest_name]).hexdigest() != item['raw_manifest_sha256']:
                    raise ValueError('manifest_bytes_mismatch')
                if hashlib.sha256(payloads[report_name]).hexdigest() != item['report_sha256']:
                    raise ValueError('report_bytes_mismatch')
                for filename in (manifest_name, report_name):
                    with os.fdopen(os.open(private / filename, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'wb') as stream:
                        stream.write(payloads[filename])
                manifest, digest = load_manifest(private / manifest_name, private / report_name)
                if (str(manifest.batch_id) != item['batch_id'] or manifest.release_sha != item['release_sha']
                        or manifest.provenance.report_sha256 != item['report_sha256']
                        or manifest.provenance.evidence_commit_sha != item['evidence_commit_sha']
                        or digest != item['canonical_manifest_sha256']
                        or manifest.schema_version != 'cfo_quality.v1' or manifest.rubric_version != 'four_stage.v1'
                        or manifest.dataset != 'qa' or manifest.method != 'independent_qa'
                        or manifest.revision != 1 or manifest.supersedes_batch_id is not None
                        or manifest.evaluation_set_sha256 is not None or manifest.observed_precision != 'day'
                        or manifest.selected_questions != 12 or {case.case_key for case in manifest.cases} != CASE_KEYS):
                    raise ValueError('manifest_contract_mismatch')
                validated.append((manifest, digest))
    except Exception:
        raise ImportRejected('PUBLISHED_QUALITY_VALIDATION_FAILED') from None
    return tuple(validated)


def connect_database():
    """Use existing DB settings, with bounded libpq connect and fixed errors."""
    previous_timeout = os.environ.get('PGCONNECT_TIMEOUT')
    previous_logging = logging.root.manager.disable
    try:
        os.environ['PGCONNECT_TIMEOUT'] = '10'
        logging.disable(logging.CRITICAL)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            from backend.utils.db import get_db_connection
            connection = get_db_connection()
        if connection is None:
            raise RuntimeError('connection_unavailable')
        return connection
    except Exception:
        raise ImportRejected('PUBLISHED_QUALITY_DATABASE_UNAVAILABLE') from None
    finally:
        logging.disable(previous_logging)
        if previous_timeout is None:
            os.environ.pop('PGCONNECT_TIMEOUT', None)
        else:
            os.environ['PGCONNECT_TIMEOUT'] = previous_timeout


def readback(connection, validated) -> dict[str, int]:
    ids = tuple(item['batch_id'] for item in APPROVED)
    expected = {str(manifest.batch_id): manifest for manifest, _ in validated}
    expected_cases = tuple(json.dumps([case.model_dump() for case in expected[item['batch_id']].cases], sort_keys=True) for item in APPROVED)
    with connection.cursor() as cursor:
        cursor.execute('''SELECT batch_id::text,manifest_sha256,report_sha256,evidence_commit_sha,release_sha,
 revision,dataset,method,rubric_version,selected_questions,observed_precision,evaluation_set_sha256,
 cases_json IS NOT NULL,expired_at IS NULL,observed_at,
 cases_json = CASE WHEN batch_id=%s::uuid THEN %s::jsonb ELSE %s::jsonb END
 FROM cfo_quality_review_batches WHERE batch_id IN (%s::uuid,%s::uuid)''',
                       (ids[0], expected_cases[0], expected_cases[1], *ids))
        rows = {row[0]: row[1:] for row in cursor.fetchall()}
        if len(rows) != 2:
            raise ValueError('approved_readback_missing')
        for item in APPROVED:
            if rows.get(item['batch_id']) != (
                item['canonical_manifest_sha256'], item['report_sha256'], item['evidence_commit_sha'],
                item['release_sha'], 1, 'qa', 'independent_qa', 'four_stage.v1', 12, 'day', None, True, True,
                expected[item['batch_id']].observed_at, True):
                raise ValueError('approved_readback_mismatch')
        cursor.execute('''WITH approved AS (
 SELECT selected_questions,cases_json FROM cfo_quality_review_batches WHERE batch_id IN (%s::uuid,%s::uuid)
), cases AS (SELECT value AS c FROM approved CROSS JOIN LATERAL jsonb_array_elements(cases_json)),
 statuses AS (SELECT s.value->>'status' AS status FROM cases
 CROSS JOIN LATERAL jsonb_each(c) s WHERE s.key IN ('understanding','sources','coaching','presentation'))
 SELECT (SELECT count(*) FROM approved),(SELECT sum(selected_questions) FROM approved),
 (SELECT count(*) FROM cases),count(*) FILTER(WHERE status='PASS'),count(*) FILTER(WHERE status='FAIL'),
 count(*) FILTER(WHERE status='UNKNOWN'),count(*) FILTER(WHERE status='NOT_APPLICABLE'),
 (SELECT count(*) FROM cases WHERE c->'understanding'->>'status' IN ('PASS','FAIL')
 AND c->'sources'->>'status' IN ('PASS','FAIL') AND c->'coaching'->>'status' IN ('PASS','FAIL')
 AND c->'presentation'->>'status' IN ('PASS','FAIL')),
 (SELECT count(*) FROM cases WHERE c->'understanding'->>'status'='PASS' AND c->'sources'->>'status'='PASS'
 AND c->'coaching'->>'status'='PASS' AND c->'presentation'->>'status'='PASS') FROM statuses''', ids)
        counts = dict(zip(EXPECTED_COUNTS, cursor.fetchone()))
    if counts != EXPECTED_COUNTS:
        raise ValueError('approved_aggregate_mismatch')
    return counts


def execute(bundle_dir: Path, expected_release: str, *, dry_run=False):
    verify_release(expected_release)
    validated = validate_bundle(bundle_dir)  # Both fixed inputs before any DB connection.
    receipt = {'schema_version': 'cfo_quality_published_import_receipt.v1', 'expected_release': expected_release,
               'mode': 'dry_run' if dry_run else 'import', 'validated_batches': 2}
    if dry_run:
        return {**receipt, 'database_access': False, 'expected_aggregate': EXPECTED_COUNTS}
    connection = connect_database()
    committed = False
    try:
        connection.autocommit = False
        with connection:
            with connection.cursor() as cursor:
                cursor.execute("SET LOCAL lock_timeout='5s'")
                cursor.execute("SET LOCAL statement_timeout='15s'")
            results = [import_manifest(connection, manifest, digest) for manifest, digest in validated]
            if any(value not in {'imported', 'already_imported'} for value in results):
                raise ValueError('import_result_invalid')
            readback(connection, validated)
        committed = True
        # Same held connection; this fresh read transaction is bounded too.
        with connection.cursor() as cursor:
            cursor.execute("SET LOCAL statement_timeout='15s'")
        counts = readback(connection, validated)
        connection.rollback()
        return {**receipt, 'imported': results.count('imported'), 'already_imported': results.count('already_imported'),
                'aggregate': counts, 'commit_verified': True}
    except Exception:
        connection.rollback()
        raise ImportRejected('PUBLISHED_QUALITY_READBACK_FAILED' if committed else 'PUBLISHED_QUALITY_TRANSACTION_FAILED') from None
    finally:
        connection.close()


class FixedErrorParser(argparse.ArgumentParser):
    def error(self, message):
        raise ImportRejected('PUBLISHED_QUALITY_ARGUMENTS_INVALID')


def main(argv=None):
    parser = FixedErrorParser(description=__doc__)
    parser.add_argument('--bundle-dir', required=True, type=Path)
    parser.add_argument('--expected-release', required=True)
    parser.add_argument('--dry-run', action='store_true')
    try:
        args = parser.parse_args(argv)
        receipt = execute(args.bundle_dir, args.expected_release, dry_run=args.dry_run)
    except ImportRejected as exc:
        print(json.dumps({'status': 'error', 'code': str(exc)}, sort_keys=True))
        return 2
    except Exception:
        print(json.dumps({'status': 'error', 'code': 'PUBLISHED_QUALITY_OPERATION_FAILED'}, sort_keys=True))
        return 2
    print(json.dumps(receipt, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
