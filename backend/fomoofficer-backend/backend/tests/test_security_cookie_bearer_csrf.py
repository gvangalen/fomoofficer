from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.main import csrf_protect_cookie_auth_middleware


def client():
    app = FastAPI()
    app.middleware('http')(csrf_protect_cookie_auth_middleware)
    @app.post('/api/test-state')
    def mutate():
        return {'changed': True}
    return TestClient(app)


def test_dummy_bearer_never_disables_csrf_for_selected_cookie_session():
    c = client()
    response = c.post('/api/test-state', headers={
        'Cookie': 'access_token=selected-cookie', 'Authorization': 'Bearer junk',
        'Origin': 'http://localhost:3000',
    })
    assert response.status_code == 403
    assert response.json() == {'detail': 'CSRF validation failed.'}


def test_matching_csrf_is_required_even_with_a_bearer_header():
    c = client()
    response = c.post('/api/test-state', headers={
        'Cookie': 'access_token=selected-cookie; csrf_token=nonce',
        'Authorization': 'Bearer ignored', 'X-CSRF-Token': 'nonce',
        'Origin': 'http://localhost:3000',
    })
    assert response.status_code == 200


def test_bearer_without_cookies_keeps_native_auth_path():
    assert client().post('/api/test-state', headers={'Authorization': 'Bearer mobile'}).status_code == 200


def test_production_cors_does_not_trust_arbitrary_local_browser_origins():
    import json
    import os
    import subprocess
    import sys
    env = {**os.environ, 'APP_ENV': 'production', 'FRONTEND_URL': 'https://fomoofficer.com'}
    env['PYTHONPATH'] = str(__import__('pathlib').Path(__file__).resolve().parents[2])
    env['CORS_ALLOW_ORIGIN_REGEX'] = r'^https?://(localhost|127\.0\.0\.1)(:\d+)?$'
    env.pop('CORS_ORIGINS', None)
    env['JWT_SECRET_KEY'] = 'local-only-cors-test-secret-0000000000000000'
    code = """import json
from fastapi.testclient import TestClient
import backend.main as m
c = TestClient(m.app)
probes = {}
for origin in ['http://localhost', 'http://localhost:3000', 'http://127.0.0.1:5002', 'https://143.47.186.148', 'https://fomoofficer.com', 'https://localhost']:
    r = c.options('/api/auth/me', headers={'Origin': origin, 'Access-Control-Request-Method': 'GET'})
    probes[origin] = {'status': r.status_code, 'allowed': r.headers.get('access-control-allow-origin')}
print('CORS_POLICY=' + json.dumps({'origins':m.allow_origins,'regex':m.allow_origin_regex,'probes':probes}))
"""
    out = subprocess.check_output([sys.executable, '-c', code], env=env, text=True)
    policy = json.loads(next(line.split('=', 1)[1] for line in out.splitlines() if line.startswith('CORS_POLICY=')))
    import re
    for origin in ['http://localhost', 'http://localhost:3000', 'http://127.0.0.1:5002', 'https://143.47.186.148']:
        assert origin not in policy['origins']
        assert not re.fullmatch(policy['regex'], origin)
        assert policy['probes'][origin] == {'status': 400, 'allowed': None}
    assert 'https://fomoofficer.com' in policy['origins']
    assert 'https://localhost' in policy['origins']
    assert 'capacitor://localhost' in policy['origins']
    for origin in ['https://fomoofficer.com', 'https://localhost']:
        assert policy['probes'][origin] == {'status': 200, 'allowed': origin}
