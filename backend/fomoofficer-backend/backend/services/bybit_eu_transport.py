"""Pin the final credential-bearing transport to Bybit EU, including redirects."""
import logging
import ssl
import json
from decimal import Decimal,InvalidOperation
from uuid import UUID
from urllib.parse import urlsplit,parse_qs

import aiohttp

from backend.domain.broker_account_identity import BrokerIdentityError

_PROXY_SETTINGS=('proxy','proxyUrl','proxy_url','proxyUrlCallback','proxy_url_callback',
    'httpProxy','http_proxy','httpProxyCallback','http_proxy_callback',
    'httpsProxy','https_proxy','httpsProxyCallback','https_proxy_callback',
    'socksProxy','socks_proxy','socksProxyCallback','socks_proxy_callback','aiohttp_proxy')


def require_eu_url(url):
    try:
        parsed=urlsplit(str(url))
        if (parsed.scheme!='https' or parsed.hostname!='api.bybit.eu'
                or parsed.port not in (None,443) or parsed.username is not None
                or parsed.password is not None or parsed.fragment):
            raise ValueError('unsupported target')
    except (ValueError,TypeError):
        raise BrokerIdentityError('broker_transport_target_rejected') from None


_READ_PATHS={'/v5/market/time','/v5/market/instruments-info','/v5/market/tickers',
    '/v5/account/info','/v5/account/wallet-balance','/v5/user/query-api',
    '/v5/order/history','/v5/order/realtime','/v5/execution/list','/v5/account/fee-rate'}


def require_eu_request(url,method,body=None):
    require_eu_url(url)
    parsed=urlsplit(str(url));query=parse_qs(parsed.query,keep_blank_values=True)
    if str(method).upper()=='GET' and parsed.path in _READ_PATHS:
        category_required=(parsed.path.startswith('/v5/market/') and parsed.path!='/v5/market/time'
            or parsed.path.startswith('/v5/order/') or parsed.path in {'/v5/execution/list','/v5/account/fee-rate'})
        if category_required and query.get('category')!=['spot']:
            raise BrokerIdentityError('broker_transport_spot_required')
        if 'category' in query and query['category']!=['spot']:
            raise BrokerIdentityError('broker_transport_spot_required')
        if parsed.path=='/v5/account/wallet-balance' and query.get('accountType')!=['UNIFIED']:
            raise BrokerIdentityError('broker_transport_spot_required')
        return
    if str(method).upper()=='POST' and parsed.path=='/v5/order/create' and not parsed.query:
        try:
            payload=json.loads(body)
            allowed={'category','symbol','side','orderType','qty','price','timeInForce',
                     'orderLinkId','isLeverage','orderFilter'}
            if (not isinstance(payload,dict) or not set(payload).issubset(allowed)
                    or payload.get('category')!='spot' or type(payload.get('isLeverage')) is not int
                    or payload['isLeverage']!=0 or payload.get('orderFilter')!='Order'
                    or payload.get('orderType')!='Limit' or payload.get('side') not in {'Buy','Sell'}
                    or payload.get('timeInForce') not in (None,'GTC')
                    or not str(payload.get('symbol','')).endswith('EUR')
                    or str(UUID(payload['orderLinkId']))!=payload['orderLinkId']):
                raise ValueError('unsupported write')
            for name in ('qty','price'):
                value=Decimal(payload[name])
                if not value.is_finite() or value<=0:raise ValueError('invalid order amount')
            return
        except (ValueError,TypeError,KeyError,InvalidOperation):
            raise BrokerIdentityError('broker_transport_order_rejected') from None
    raise BrokerIdentityError('broker_transport_operation_rejected')


async def require_eu_request_start(_session,_context,params):
    require_eu_url(params.url)


async def reject_eu_redirect(_session,_context,_params):
    # aiohttp calls this before parsing/following Location. Never log the
    # response, headers or location: they may contain private provider values.
    raise BrokerIdentityError('broker_transport_redirect_rejected')


def require_direct_transport(client):
    if any(getattr(client,name,None) is not None for name in _PROXY_SETTINGS):
        raise BrokerIdentityError('broker_transport_proxy_rejected')
    if getattr(client,'socks_proxy_sessions',None):
        raise BrokerIdentityError('broker_transport_proxy_rejected')
    if not client.validateServerSsl or not client.verify:
        raise BrokerIdentityError('broker_transport_tls_required')


def bind_eu_transport(client):
    """Dedicated verified-TLS session, owned and closed by this CCXT instance."""
    require_direct_transport(client)
    if client.session is not None:
        raise BrokerIdentityError('broker_transport_session_unverified')
    trace=aiohttp.TraceConfig()
    trace.on_request_start.append(require_eu_request_start)
    trace.on_request_redirect.append(reject_eu_redirect)
    ssl_context=ssl.create_default_context(cafile=client.cafile)
    client.ssl_context=ssl_context
    connector=aiohttp.TCPConnector(ssl=ssl_context)
    client.session=aiohttp.ClientSession(connector=connector,trace_configs=[trace],trust_env=False)
    client.tcp_connector=connector
    client.own_session=True
    client.aiohttp_trust_env=False
    client.verbose=False
    # Optional currency metadata requires unrelated wallet permissions in the
    # generic SDK. Spot instrument metadata supplies the market contract.
    client.has['fetchCurrencies']=False
    for capability in ('margin','withdraw','transfer','createMarketOrder'):
        client.has[capability]=False
    # CCXT's DEBUG path otherwise logs signed headers and bodies. Use a
    # dedicated disabled logger without mutating its shared SDK logger.
    client.logger=logging.getLogger('fomoofficer.broker_transport.bybit_eu')
    client.logger.disabled=True
    original_fetch=client.fetch
    async def guarded_fetch(url,method='GET',headers=None,body=None):
        require_direct_transport(client)
        require_eu_request(url,method,body)
        return await original_fetch(url,method,headers,body)
    client.fetch=guarded_fetch
