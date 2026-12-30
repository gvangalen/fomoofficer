"""Read-only, admin-authorized text-free CFO quality endpoints."""
from fastapi import APIRouter,Depends,HTTPException,Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import SQLAlchemyError
from backend.api.admin_api import check_admin
from backend.infrastructure.database import get_db
from backend.services.admin_cfo_quality_service import AdminCfoQualityService,QualityUnavailable

router=APIRouter()

async def _call(db,operation,**kwargs):
    try:return await getattr(AdminCfoQualityService(db),operation)(**kwargs)
    except ValueError:
        raise HTTPException(status_code=422,detail={'code':'CFO_QUALITY_INVALID_FILTER'}) from None
    except (SQLAlchemyError,QualityUnavailable):
        await db.rollback()
        raise HTTPException(status_code=503,detail={'code':'CFO_QUALITY_UNAVAILABLE'}) from None

@router.get('/admin/cfo-quality/overview')
async def overview(days:int=Query(30,ge=1,le=90),release:str|None=Query(None,max_length=40),
 dataset:str=Query('runtime_technical',max_length=24),method:str=Query('all',max_length=24),
 current_user:dict=Depends(check_admin),db:AsyncSession=Depends(get_db)):
    return await _call(db,'overview',days=days,release=release,dataset=dataset,method=method)

@router.get('/admin/cfo-quality/cases')
async def cases(days:int=Query(30,ge=1,le=90),release:str|None=Query(None,max_length=40),
 dataset:str=Query('runtime_technical',max_length=24),method:str=Query('all',max_length=24),
 limit:int=Query(25,ge=1,le=100),offset:int=Query(0,ge=0,le=10000),
 current_user:dict=Depends(check_admin),db:AsyncSession=Depends(get_db)):
    return await _call(db,'cases',days=days,release=release,dataset=dataset,method=method,limit=limit,offset=offset)

@router.get('/admin/cfo-quality/cases/{case_id}')
async def detail(case_id:str,current_user:dict=Depends(check_admin),db:AsyncSession=Depends(get_db)):
    result=await _call(db,'detail',case_id=case_id)
    if result is None:raise HTTPException(status_code=404,detail={'code':'CFO_QUALITY_CASE_NOT_FOUND'})
    return result
