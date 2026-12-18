"""Exercise ordinary SID auth against the local API, never the official QA runner."""
from __future__ import annotations

import argparse
import json
import os
from datetime import timedelta
from pathlib import Path

from sqlalchemy import text
from backend.infrastructure.database import sync_engine
from backend.scripts.run_finn_v2_full_action_matrix import _assert_local_fixture_database, _create_local_user
from backend.scripts.run_finn_production_qa import fixture_session_auth_preflight, request_json
from backend.utils.auth_utils import create_token


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    _assert_local_fixture_database()
    owner = _create_local_user()
    with sync_engine.begin() as db:
        db.execute(text("UPDATE users SET email_verified_at=NOW(), ai_preferences=CAST(:prefs AS jsonb) WHERE id=:owner"),
                   {'owner': owner['id'], 'prefs': json.dumps({'qa_fixture': 'finn_production_qa_v1'})})
    base = 'http://127.0.0.1:18000'
    legacy = create_token({'sub': str(owner['id']), 'role': 'user'}, timedelta(minutes=5), 'access')
    legacy_status, _, _, _ = request_json(url=base+'/api/auth/me', token=legacy)
    previous = os.environ.get('FINN_QA_USER_ID')
    os.environ['FINN_QA_USER_ID'] = str(owner['id'])
    try:
        result = fixture_session_auth_preflight(base_url=base)
    finally:
        if previous is None:
            os.environ.pop('FINN_QA_USER_ID', None)
        else:
            os.environ['FINN_QA_USER_ID'] = previous
    with sync_engine.connect() as db:
        sessions = db.execute(text("SELECT revoked_at, expires_at-created_at AS lifetime FROM auth_refresh_sessions WHERE user_id=:owner"),
                              {'owner': owner['id']}).mappings().all()
    checks = dict(legacy_without_sid_denied=legacy_status == 401,
                  normal_session_authenticated=result.get('http_status') == 200,
                  revoked_session_denied=result.get('revoked_session_http_status') == 401,
                  one_session=len(sessions) == 1,
                  all_sessions_revoked=bool(sessions) and all(s['revoked_at'] is not None for s in sessions),
                  bounded_ttl=bool(sessions) and all(timedelta(0) < s['lifetime'] <= timedelta(minutes=5) for s in sessions))
    artifact = dict(synthetic_local_only=True, checks=checks, passed=all(checks.values()),
                    auth_preflight=result, legacy_http_status=legacy_status, production_connections=0)
    args.output.write_text(json.dumps(artifact, indent=2)+'\n')
    print(json.dumps(artifact))
    if not artifact['passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
