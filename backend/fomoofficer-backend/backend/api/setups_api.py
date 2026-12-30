from fastapi import APIRouter, HTTPException, Request, Query, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession
import logging
from typing import Optional, List

from backend.infrastructure.database import get_db
from backend.utils.auth_utils import get_current_user
from backend.services.setup_service import SetupService

from pydantic import BaseModel, PositiveInt
from backend.services.trading_plan_service import TradingPlanService


class NewPlan(BaseModel):
    setup: dict
    strategy: dict

    class Config:
        extra = "forbid"


class PlanEdit(NewPlan):
    strategy_id: Optional[PositiveInt] = None
    revision: str


router = APIRouter()


@router.get("/plans")
async def get_plans(current_user: dict = Depends(get_current_user),
                    db: AsyncSession = Depends(get_db)):
    return await TradingPlanService(db).inventory(current_user["id"])


@router.post("/plans", status_code=201)
async def create_plan(body: NewPlan, current_user: dict = Depends(get_current_user),
                      db: AsyncSession = Depends(get_db)):
    return await TradingPlanService(db).create(current_user["id"], body.setup, body.strategy)


from uuid import UUID
from backend.services.plan_copy_service import CopyApproval, CopyConfirmation, CopyIntent, PlanCopyService


@router.get("/plans/copies/access")
async def copy_access(response: Response, current_user: dict = Depends(get_current_user)):
    """Report only this authenticated session's access, never a requested owner."""
    from backend.services.plan_guard import plan_copy_access

    response.headers["Cache-Control"] = "private, no-store"
    access = plan_copy_access(current_user["id"])
    result = {"copy_plans": access.allowed}
    if access.session_matches is not None:
        result["current_session_matches"] = access.session_matches
    return result


@router.get("/plans/copies")
async def copies(current_user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await PlanCopyService(db).pending(current_user["id"])


@router.post("/plans/copies/preview")
async def preview_copy(body: CopyIntent, current_user: dict = Depends(get_current_user),
                       db: AsyncSession = Depends(get_db)):
    return await PlanCopyService(db).preview(current_user["id"], body)


@router.post("/plans/copies")
async def save_copy(body: CopyApproval, current_user: dict = Depends(get_current_user),
                    db: AsyncSession = Depends(get_db)):
    result = await PlanCopyService(db).store(current_user["id"], body)
    await db.commit()
    return result


@router.delete("/plans/copies/{draft_ref}")
async def discard_copy(draft_ref: UUID, current_user: dict = Depends(get_current_user),
                       db: AsyncSession = Depends(get_db)):
    return await PlanCopyService(db).discard(current_user["id"], draft_ref)


@router.post("/plans/copies/{draft_ref}/confirm")
async def confirm_copy(draft_ref: UUID, body: CopyConfirmation, current_user: dict = Depends(get_current_user),
                       db: AsyncSession = Depends(get_db)):
    return await PlanCopyService(db).confirm(current_user["id"], draft_ref, body)


@router.patch("/plans/{setup_id}")
async def edit_plan(setup_id: int, body: PlanEdit, current_user: dict = Depends(get_current_user),
                    db: AsyncSession = Depends(get_db)):
    return await TradingPlanService(db).change(
        current_user["id"], setup_id, body.strategy_id, body.setup, body.strategy, revision=body.revision,
    )


@router.delete("/plans/{setup_id}")
async def delete_plan(setup_id: int, revision: str, strategy_id: Optional[int] = Query(None, gt=0),
                      current_user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await TradingPlanService(db).remove(current_user["id"], setup_id, strategy_id, revision=revision)
logger = logging.getLogger(__name__)

async def get_setup_service(db: AsyncSession = Depends(get_db)):
    return SetupService(db)

# ============================================================
# 1️⃣ Setup aanmaken
# ============================================================
@router.post("/setups")
async def save_setup(
    request: Request, 
    current_user: dict = Depends(get_current_user),
    service: SetupService = Depends(get_setup_service)
):
    user_id = current_user["id"]
    raw_data = await request.json()
    # Compatibility with older clients: an incomplete setup is only a draft.
    return await TradingPlanService(service.session, setups=service).draft(user_id, raw_data)


# ============================================================
# 🔟 Laatste setup
# ============================================================
@router.get("/setups/last")
async def last_setup(
    setup_id: Optional[int] = Query(None),
    current_user: dict = Depends(get_current_user),
    service: SetupService = Depends(get_setup_service)
):
    user_id = current_user["id"]
    return await service.get_last_setup(user_id, setup_id)

# ============================================================
# 2️⃣ Alle setups
# ============================================================
@router.get("/setups")
async def get_setups(
    setup_type: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user),
    service: SetupService = Depends(get_setup_service)
):
    user_id = current_user["id"]
    return await service.get_setups(user_id, setup_type)

# ============================================================
# 3️⃣ DCA setups
# ============================================================
@router.get("/setups/dca")
async def get_dca_setups(
    current_user: dict = Depends(get_current_user),
    service: SetupService = Depends(get_setup_service)
):
    user_id = current_user["id"]
    return await service.get_dca_setups(user_id)

# ============================================================
# Current setup matches against the weighted Analyse benchmark
# ============================================================
@router.get("/setups/market-matches")
async def get_setup_market_matches(
    symbol: str | None = Query(None),
    current_user: dict = Depends(get_current_user),
    service: SetupService = Depends(get_setup_service)
):
    user_id = current_user["id"]
    return await service.get_market_matches(user_id, symbol.upper() if symbol else None)

# ============================================================
# 4️⃣ Setup bijwerken
# ============================================================
@router.patch("/setups/{setup_id}")
async def update_setup(
    setup_id: int,
    request: Request,
    current_user: dict = Depends(get_current_user),
    service: SetupService = Depends(get_setup_service)
):
    user_id = current_user["id"]
    raw_data = await request.json()
    return await TradingPlanService(service.session).edit_part(
        user_id, setup_id=setup_id, fields=raw_data, revision=request.headers.get("If-Match"),
    )

# ============================================================
# 5️⃣ Setup verwijderen
# ============================================================
@router.delete("/setups/{setup_id}")
async def delete_setup(
    setup_id: int, 
    current_user: dict = Depends(get_current_user),
    service: SetupService = Depends(get_setup_service)
):
    user_id = current_user["id"]
    return await service.delete_setup(setup_id, user_id)

# ============================================================
# 6️⃣ Naamcheck
# ============================================================
@router.get("/setups/check_name/{name}")
async def check_name(
    name: str, 
    current_user: dict = Depends(get_current_user),
    service: SetupService = Depends(get_setup_service)
):
    user_id = current_user["id"]
    return await service.check_name(name, user_id)

# ============================================================
# 8️⃣ Top setups
# ============================================================
@router.get("/setups/top")
async def get_top_setups(
    limit: int = 3, 
    current_user: dict = Depends(get_current_user),
    service: SetupService = Depends(get_setup_service)
):
    user_id = current_user["id"]
    return await service.get_top_setups(user_id, limit)

# ============================================================
# 🔥 Active setup
# ============================================================
@router.get("/setups/active")
async def get_active_setup(
    symbol: str = Query("BTC"),
    current_user: dict = Depends(get_current_user),
    service: SetupService = Depends(get_setup_service)
):
    user_id = current_user["id"]
    return await service.get_active_setup(user_id, symbol.upper())

# ============================================================
# 9️⃣ Eén setup ophalen
# ============================================================
@router.get("/setups/{setup_id}")
async def get_setup_by_id(
    setup_id: int, 
    current_user: dict = Depends(get_current_user),
    service: SetupService = Depends(get_setup_service)
):
    user_id = current_user["id"]
    return await service.get_setup_by_id(setup_id, user_id)
