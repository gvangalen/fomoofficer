"""Admin AND owner self-assessment routes; no run execution or private search."""
import json
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.routing import APIRoute
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import ValidationError
from backend.api.admin_api import check_admin
from backend.infrastructure.database import get_db
from backend.schemas.cfo_self_assessment_schema import RegisterCase, SaveReview
from backend.services.cfo_self_assessment_service import CfoSelfAssessmentService, SelfAssessmentError

MAX_REQUEST_BYTES = 65536

class FixedValidationRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()
        async def route(request):
            try: return await handler(request)
            except RequestValidationError:
                raise HTTPException(422, detail={'code': 'SELF_INPUT_INVALID'}) from None
        return route

router = APIRouter(prefix='/admin/cfo-quality/self-assessment', route_class=FixedValidationRoute)


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result: raise ValueError('duplicate_input_key')
        result[key] = value
    return result

async def payload(request, schema):
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_REQUEST_BYTES:
            raise HTTPException(413, detail={'code': 'SELF_INPUT_TOO_LARGE'})
        body.extend(chunk)
    try:
        value = json.loads(body, object_pairs_hook=_unique)
        return schema.model_validate(value)
    except (ValueError, ValidationError, TypeError):
        raise HTTPException(422, detail={'code': 'SELF_INPUT_INVALID'}) from None

async def call(db, operation, *, current_user, **kwargs):
    try:
        return await getattr(CfoSelfAssessmentService(db), operation)(owner_id=int(current_user['id']), **kwargs)
    except SelfAssessmentError as exc:
        await db.rollback()
        raise HTTPException(exc.status, detail={'code': exc.code}) from None
    except SQLAlchemyError:
        await db.rollback()
        raise HTTPException(503, detail={'code': 'SELF_UNAVAILABLE'}) from None

@router.get('/cases')
async def list_cases(limit: int = 20, offset: int = 0, current_user: dict = Depends(check_admin), db: AsyncSession = Depends(get_db)):
    return await call(db, 'list_cases', current_user=current_user, limit=limit, offset=offset)

@router.post('/cases')
async def register_case(request: Request, current_user: dict = Depends(check_admin), db: AsyncSession = Depends(get_db)):
    value = await payload(request, RegisterCase)
    return await call(db, 'register', current_user=current_user, payload=value)

@router.get('/cases/{case_id}')
async def detail(case_id: str, current_user: dict = Depends(check_admin), db: AsyncSession = Depends(get_db)):
    return await call(db, 'detail', current_user=current_user, case_id=case_id)

@router.post('/cases/{case_id}/reviews')
async def save_review(case_id: str, request: Request, current_user: dict = Depends(check_admin), db: AsyncSession = Depends(get_db)):
    value = await payload(request, SaveReview)
    return await call(db, 'save_review', current_user=current_user, case_id=case_id, payload=value)

@router.delete('/cases/{case_id}')
async def withdraw(case_id: str, current_user: dict = Depends(check_admin), db: AsyncSession = Depends(get_db)):
    return await call(db, 'withdraw', current_user=current_user, case_id=case_id)
