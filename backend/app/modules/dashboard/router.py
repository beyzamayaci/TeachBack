from fastapi import APIRouter, Depends

from app.modules.auth.dependencies import get_current_user
from app.modules.auth.model import User
from app.modules.dashboard.dependencies import get_dashboard_service
from app.modules.dashboard.schema import DashboardOut
from app.modules.dashboard.service import DashboardService

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardOut)
def get_dashboard(user: User = Depends(get_current_user), service: DashboardService = Depends(get_dashboard_service)):
    return service.build(user)
