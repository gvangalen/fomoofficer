import socket
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from backend.utils import webpush_endpoint as policy
from backend.api.notifications_api import SubscriptionInfo
from backend.services import push_service


@pytest.mark.parametrize('url', [
    'http://fcm.googleapis.com/x', 'https://127.0.0.1/x', 'https://[::1]/x',
    'https://fcm.googleapis.com.evil.test/x', 'https://evil.fcm.googleapis.com/x',
    'https://user@fcm.googleapis.com/x', 'https://fcm.googleapis.com:444/x',
    'https://fcm.googleapis.com./x', 'https://fcm.googleapis.com/x#secret',
    'https://fcm.googleapis.com\\@127.0.0.1/x',
    'https://fcm.googleapis.com\n/x',
])
def test_invalid_subscription_rejected(url):
    with pytest.raises(ValueError):
        SubscriptionInfo(endpoint=url, keys={})


@pytest.mark.parametrize('host', sorted(policy.APPROVED_PUSH_HOSTS))
def test_known_provider(host):
    assert policy.validate_push_endpoint('https://' + host + '/push/token').hostname == host


@pytest.mark.parametrize('address', ['127.0.0.1','10.0.0.1','169.254.169.254','::1','fc00::1','::ffff:8.8.8.8','224.0.0.1', '64:ff9b::a00:1', '64:ff9b:1::1', '2002:a00:1::1', '2001::1', 'fec0::1'])
def test_nonpublic_dns_blocks_whole_resolution(monkeypatch, address):
    monkeypatch.setattr(socket,'getaddrinfo',lambda *a,**k:[(2,1,6,'',('8.8.8.8',443)),(2,1,6,'',(address,443))])
    with pytest.raises(ValueError):policy.public_push_addresses('fcm.googleapis.com')


def test_transport_pins_ip_and_rejects_redirect(monkeypatch):
    monkeypatch.setattr(policy,'public_push_addresses',lambda h:['8.8.8.8'])
    connected=[]
    monkeypatch.setattr(socket,'create_connection',lambda address,timeout:connected.append(address))
    def urlopen(pool,method,path,**options):
        pool.ConnectionCls(pool.host)._new_conn()
        assert pool.host=='fcm.googleapis.com'
        assert options['redirect'] is False and options['retries'] is False
        assert pool.cert_reqs==policy.ssl.CERT_REQUIRED
        return SimpleNamespace(status=302,close=lambda:None)
    monkeypatch.setattr(policy.HTTPSConnectionPool,'urlopen',urlopen)
    with policy.RestrictedPushSession() as session:
        assert session.trust_env is False
        with pytest.raises(ValueError,match='redirect'):
            session.post('https://fcm.googleapis.com/push/token',data=b'encrypted')
    assert connected==[('8.8.8.8',443)]


def test_stored_legacy_endpoint_not_dispatched(monkeypatch):
    sender=push_service.PushService();sender.public_key='configured';sender.private_key='configured'
    network=Mock();monkeypatch.setattr(push_service,'webpush',network)
    assert sender.send_notification(SimpleNamespace(endpoint='https://169.254.169.254/latest'),{}) is False
    network.assert_not_called()


def test_approved_transport_preserves_response_body(monkeypatch):
    import io
    from urllib3.response import HTTPResponse
    monkeypatch.setattr(policy, 'public_push_addresses', lambda h: ['8.8.8.8'])
    monkeypatch.setattr(policy.HTTPSConnectionPool, 'urlopen',
                        lambda *a, **k: HTTPResponse(body=io.BytesIO(b'accepted'), status=201,
                                                    preload_content=False))
    with policy.RestrictedPushSession() as session:
        response = session.post('https://fcm.googleapis.com/push/token', data=b'encrypted')
        assert response.status_code == 201
        assert response.text == 'accepted'


def test_worker_always_supplies_restricted_transport(monkeypatch):
    sender = push_service.PushService()
    sender.public_key = 'configured'
    sender.private_key = 'configured'
    network = Mock()
    monkeypatch.setattr(push_service, 'webpush', network)
    subscription = SimpleNamespace(endpoint='https://fcm.googleapis.com/push/token', p256dh='key', auth='auth')
    assert sender.send_notification(subscription, {'title': 'test'}) is True
    kwargs = network.call_args.kwargs
    assert isinstance(kwargs['requests_session'], policy.RestrictedPushSession)
    assert kwargs['timeout'] == 10
