"""Private support endpoints. All request failures and provider errors use fixed codes."""
import json
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.admin_api import check_admin
from backend.infrastructure.database import get_db
from backend.services import support_inbox as support
from backend.services.support_mail import MailUnavailable
from backend.utils.rate_limit import SharedRateLimiter


class PrivateRoute(APIRoute):
    def get_route_handler(self):
        handle = super().get_route_handler()

        async def route(request):
            try:
                response = await handle(request)
                response.headers['Cache-Control'] = 'private, no-store'
                return response
            except HTTPException:
                raise
            except support.SupportError as exc:
                raise HTTPException(exc.status, detail={'code': exc.code}) from None
            except MailUnavailable:
                raise HTTPException(503, detail={'code': 'SUPPORT_MAIL_FAILED'}) from None
            except RequestValidationError:
                raise HTTPException(422, detail={'code': 'SUPPORT_INVALID'}) from None
            except Exception:
                # The provider, exception text and SQL bindings are private.
                raise HTTPException(503, detail={'code': 'SUPPORT_UNAVAILABLE'}) from None
        return route


router = APIRouter(prefix='/admin/support', route_class=PrivateRoute)
_sync_limit = SharedRateLimiter(6, 60, 'support-read')
_noreply_limit = SharedRateLimiter(6, 60, 'support-noreply')
_read_limit = SharedRateLimiter(40, 60, 'support-noreply-detail')
_send_limit = SharedRateLimiter(10, 300, 'support-release')


def _owner(request: Request, actor: dict = Depends(check_admin)):
    return support.Scope.load(actor, getattr(request.state, 'admin_session_id', None))


def _distinct(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError()
    return dict(pairs)


async def _payload(request: Request, action: str):
    body = bytearray()
    if request.query_params or request.headers.get('content-type', '').split(';')[0].strip() != 'application/json':
        raise support.SupportError(422, 'SUPPORT_INVALID')
    async for chunk in request.stream():
        if len(body) + len(chunk) > 65536:
            raise support.SupportError(413, 'SUPPORT_TOO_LARGE')
        body.extend(chunk)
    try:
        value = json.loads(body.decode('utf-8'), object_pairs_hook=_distinct)
        if action == 'noreply-detail':
            if (type(value) is not dict or set(value) != {'ref'} or type(value['ref']) is not str
                    or not 80 <= len(value['ref']) <= 512 or not value['ref'].isascii()):
                raise ValueError()
            return value
        keys = set() if action in ('sync', 'noreply') else {'id'}
        if action not in ('detail', 'sync', 'noreply'):
            keys.add('version')
        if action == 'save':
            keys.add('draft')
        if type(value) is not dict or set(value) != keys:
            raise ValueError()
        if 'id' in keys:
            id_ = UUID(value['id'])
            if str(id_) != value.pop('id') or id_.version != 4:
                raise ValueError()
            value['id_'] = id_
        if 'version' in keys and (type(value['version']) is not int or not 1 <= value['version'] < 2147483647):
            raise ValueError()
        if action == 'save':
            support.clean_reply(value['draft'])
        return value
    except (ValueError, AttributeError, TypeError, RecursionError):
        raise support.SupportError(422, 'SUPPORT_INVALID') from None


@router.get('/inbox')
async def inbox(offset: int = Query(0, ge=0, le=100000), limit: int = Query(30, ge=1, le=30),
                scope=Depends(_owner), db: AsyncSession = Depends(get_db)):
    return await support.inbox(db, scope, offset, limit)


@router.post('/sync')
async def sync(request: Request, scope=Depends(_owner), db: AsyncSession = Depends(get_db)):
    await _payload(request, 'sync')
    if not scope.box or not scope.box.can_read:
        support.unavailable()
    _sync_limit.check_rate_limit(str(scope.owner))
    return await support.sync(db, scope)


@router.post('/noreply')
async def noreply(request: Request, scope=Depends(_owner), db: AsyncSession = Depends(get_db)):
    await _payload(request, 'noreply')
    if not scope.box or not scope.box.can_read:
        support.unavailable()
    _noreply_limit.check_rate_limit(str(scope.owner))
    return await support.noreply(db, scope)


@router.post('/noreply-detail')
async def noreply_detail(request: Request, scope=Depends(_owner), db: AsyncSession = Depends(get_db)):
    params = await _payload(request, 'noreply-detail')
    if not scope.box or not scope.box.can_read:
        support.unavailable()
    _read_limit.check_rate_limit(str(scope.owner))
    return await support.noreply_detail(db, scope, **params)


@router.post('/detail')
async def detail(request: Request, scope=Depends(_owner), db: AsyncSession = Depends(get_db)):
    return await support.detail(db, scope, **await _payload(request, 'detail'))


@router.post('/{action}')
async def act(action: str, request: Request, scope=Depends(_owner), db: AsyncSession = Depends(get_db)):
    if action not in {'suggest', 'save', 'approve', 'send'}:
        raise HTTPException(404, detail={'code': 'SUPPORT_NOT_FOUND'})
    value = await _payload(request, action)
    if action == 'send':
        _send_limit.check_rate_limit(str(scope.owner))
    return await support.act(db, scope, action, **value)
