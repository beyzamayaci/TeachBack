from fastapi import APIRouter, Depends

from app.modules.auth.dependencies import get_current_user
from app.modules.auth.model import User
from app.modules.community.dependencies import get_community_service
from app.modules.community.schema import CommunityOut, ProfileIn, ProfileOut
from app.modules.community.service import CommunityService

router = APIRouter(prefix="/api", tags=["community"])


@router.get("/me/profile", response_model=ProfileOut)
def get_profile(user: User = Depends(get_current_user), service: CommunityService = Depends(get_community_service)):
    return service.get_profile(user)


@router.put("/me/profile", response_model=ProfileOut)
def save_profile(data: ProfileIn, user: User = Depends(get_current_user), service: CommunityService = Depends(get_community_service)):
    return service.save_profile(user, data)


@router.get("/community", response_model=CommunityOut)
def get_community(user: User = Depends(get_current_user), service: CommunityService = Depends(get_community_service)):
    return service.get_community(user)
