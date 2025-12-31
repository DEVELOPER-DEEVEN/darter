"""
User management routes
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime

from app.database import get_db
from app.models.user import User
from app.middleware.auth_middleware import get_current_user

router = APIRouter(prefix="/api/v1/users", tags=["Users"])


# Request/Response Models
class UserProfileResponse(BaseModel):
    id: str
    email: str
    username: str
    full_name: Optional[str]
    phone_number: Optional[str]
    role: str
    is_active: bool
    mfa_enabled: bool
    created_at: datetime
    last_login: Optional[datetime]

    class Config:
        from_attributes = True


class UpdateProfileRequest(BaseModel):
    full_name: Optional[str] = None
    phone_number: Optional[str] = None


class SettingsResponse(BaseModel):
    settings: dict


class UpdateSettingsRequest(BaseModel):
    settings: dict


# Routes
@router.get("/profile", response_model=UserProfileResponse)
async def get_profile(current_user: User = Depends(get_current_user)):
    """
    Get current user profile
    """
    return UserProfileResponse.from_orm(current_user)


@router.patch("/profile", response_model=UserProfileResponse)
async def update_profile(
    request: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update current user profile
    """
    if request.full_name is not None:
        current_user.full_name = request.full_name
    
    if request.phone_number is not None:
        current_user.phone_number = request.phone_number
    
    current_user.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(current_user)
    
    return UserProfileResponse.from_orm(current_user)


@router.get("/settings", response_model=SettingsResponse)
async def get_settings(current_user: User = Depends(get_current_user)):
    """
    Get user settings
    """
    import json
    
    settings = json.loads(current_user.settings) if current_user.settings else {}
    return SettingsResponse(settings=settings)


@router.post("/settings", response_model=SettingsResponse)
async def update_settings(
    request: UpdateSettingsRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update user settings
    """
    import json
    
    current_user.settings = json.dumps(request.settings)
    db.commit()
    
    return SettingsResponse(settings=request.settings)
