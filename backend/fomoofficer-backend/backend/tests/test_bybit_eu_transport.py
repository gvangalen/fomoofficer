"""Final-URL and redirect tests use only a disposable loopback HTTP server."""
import asyncio
from types import SimpleNamespace

import aiohttp
from aiohttp import web
import ccxt.async_support as sdk
import pytest

from backend.domain.broker_account_identity import BrokerIdentityError
from backend.services.bybit_eu_transport import (
    require_eu_url,require_eu_request_start,reject_eu_redirect,bind_eu_transport,
)


@pytest.mark.parametrize('bad',['http://api.bybit.eu/v5','https://api.bybit.com/v5',
    'https://api.bybit.eu.evil.invalid/v5','https://user@api.bybit.eu/v5',
    'https://api.bybit.eu:444/v5','https://api.bybit.eu/v5#fragment'])
def test_eu_final_url_has_no_global_plaintext_userinfo_or_nonstandard_port(bad):
    require_eu_url('https://api.bybit.eu/v5/account/wallet-balance')
    with pytest.raises(BrokerIdentityError):require_eu_url(bad)


@pytest.mark.parametrize('status',[301,302,303,307,308])
def test_actual_aiohttp_redirect_callback_prevents_second_hop(status):
    calls=[]
    async def run():
        async def first(request):
            calls.append('first')
            return web.Response(status=status,headers={'Location':'/second'})
        async def second(request):
            calls.append('second');return web.json_response({'unexpected':True})
        app=web.Application();app.router.add_route('*','/first',first);app.router.add_route('*','/second',second)
        runner=web.AppRunner(app);await runner.setup()
        site=web.TCPSite(runner,'127.0.0.1',0);await site.start()
        port=site._server.sockets[0].getsockname()[1]
        # Exercise the identical production redirect callback through the
        # real aiohttp 30x path. The local HTTP fixture is not a production
        # host allowlist override; final HTTPS targeting is tested separately.
        trace=aiohttp.TraceConfig();trace.on_request_redirect.append(reject_eu_redirect)
        try:
            async with aiohttp.ClientSession(trace_configs=[trace],trust_env=False) as session:
                with pytest.raises(BrokerIdentityError,match='broker_transport_redirect_rejected'):
                    await session.post(f'http://127.0.0.1:{port}/first',headers={'X-BAPI-API-KEY':'local-synthetic-key'})
        finally:await runner.cleanup()
    asyncio.run(run())
    assert calls==['first']


def test_final_request_start_rejects_before_any_loopback_request():
    calls=[]
    async def run():
        async def handler(_request):calls.append(True);return web.json_response({})
        app=web.Application();app.router.add_get('/',handler)
        runner=web.AppRunner(app);await runner.setup()
        site=web.TCPSite(runner,'127.0.0.1',0);await site.start()
        port=site._server.sockets[0].getsockname()[1]
        trace=aiohttp.TraceConfig();trace.on_request_start.append(require_eu_request_start)
        try:
            async with aiohttp.ClientSession(trace_configs=[trace],trust_env=False) as session:
                with pytest.raises(BrokerIdentityError):await session.get(f'http://127.0.0.1:{port}/')
        finally:await runner.cleanup()
    asyncio.run(run());assert calls==[]


def test_dedicated_sdk_session_is_owned_closed_and_rejects_late_proxy():
    async def run():
        client=sdk.bybiteu()
        bind_eu_transport(client)
        session=client.session
        assert client.own_session is True and session.closed is False
        assert session.trust_env is False and client.ssl_context is not None
        client.httpProxy='http://untrusted.invalid'
        try:
            with pytest.raises(BrokerIdentityError,match='broker_transport_proxy_rejected'):
                await client.fetch('https://api.bybit.eu/v5/account/info')
        finally:await client.close()
        assert session.closed is True
    asyncio.run(run())


@pytest.mark.parametrize('path,method,body',[
    ('/v5/asset/transfer/inter-transfer','POST','{}'),
    ('/v5/asset/withdraw/create','POST','{}'),
    ('/v5/asset/exchange/convert-execute','POST','{}'),
    ('/v5/market/tickers?category=linear','GET',None),
    ('/v5/account/wallet-balance?accountType=FUND','GET',None),
    ('/v5/order/create','POST','{"category":"linear"}'),
])
def test_transport_has_no_transfer_withdraw_conversion_derivatives_or_funding_path(path,method,body):
    from backend.services.bybit_eu_transport import require_eu_request
    with pytest.raises(BrokerIdentityError):require_eu_request('https://api.bybit.eu'+path,method,body)
