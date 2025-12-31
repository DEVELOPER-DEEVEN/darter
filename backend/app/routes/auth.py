"""
Authentication routes for Firebase
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime

from app.database import get_db
from app.services.auth_service import AuthService
from app.models.user import User, UserRole
from app.middleware.auth_middleware import get_current_user

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


# Request/Response Models
class FirebaseTokenRequest(BaseModel):
    """Request model for Firebase authentication"""
    id_token: str = Field(..., description="Firebase ID token from client SDK")

    class Config:
        json_schema_extra = {
            "example": {
                "id_token": "eyJhbGciOiJSUzI1NiIsImtpZCI6IjE5ZmUyYTdiY..."
            }
        }


class TokenResponse(BaseModel):
    """Response model after successful authentication"""
    message: str
    user: "UserResponse"
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "Authentication successful",
                "user": {
                    "id": "123e4567-e89b-12d3-a456-426614174000",
                    "email": "user@example.com",
                    "username": "john_doe",
                    "full_name": "John Doe",
                    "role": "user",
                    "is_active": True,
                    "is_verified": True
                }
            }
        }


class UserResponse(BaseModel):
    id: str
    firebase_uid: str
    email: str
    username: Optional[str]
    full_name: Optional[str]
    role: str
    is_active: bool
    is_verified: bool
    created_at: datetime
    last_login: Optional[datetime]

    class Config:
        from_attributes = True


class APIKeyRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    scopes: Optional[list] = []


class APIKeyResponse(BaseModel):
    id: str
    name: str
    key: str  # Only returned on creation
    prefix: str
    created_at: datetime
    expires_at: datetime


class MFASetupResponse(BaseModel):
    secret: str
    qr_code_url: str


# Routes
@router.post("/authenticate", response_model=TokenResponse, status_code=status.HTTP_200_OK)
async def authenticate_with_firebase(request: FirebaseTokenRequest, db: Session = Depends(get_db)):
    """
    Authenticate user with Firebase ID token
    
    **Client-side setup (Web):**
    ```javascript
    import { getAuth, signInWithEmailAndPassword } from "firebase/auth";
    
    const auth = getAuth();
    const userCredential = await signInWithEmailAndPassword(auth, email, password);
    const idToken = await userCredential.user.getIdToken();
    
    // Send idToken to this endpoint
    const response = await fetch('/api/v1/auth/authenticate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id_token: idToken })
    });
    ```
    
    **Client-side setup (Mobile):**
    ```dart
    // Flutter/Firebase
    UserCredential userCredential = await FirebaseAuth.instance
        .signInWithEmailAndPassword(email: email, password: password);
    String? idToken = await userCredential.user?.getIdToken();
    ```
    
    - **id_token**: Firebase ID token obtained from client SDK after authentication
    - Returns user information and creates/updates user record in database
    """
    try:
        user = AuthService.authenticate_firebase_user(db, request.id_token)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid Firebase token"
            )
        
        return TokenResponse(
            message="Authentication successful",
            user=UserResponse.from_orm(user)
        )
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Authentication failed: {str(e)}"
        )


@router.post("/logout")
async def logout(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Logout user and revoke all sessions
    
    This will:
    - Revoke all Firebase refresh tokens (logs out from all devices)
    - Deactivate all sessions in database
    
    **Client-side:**
    ```javascript
    import { getAuth, signOut } from "firebase/auth";
    
    // Call this endpoint first
    await fetch('/api/v1/auth/logout', {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${idToken}` }
    });
    
    // Then sign out from Firebase client
    const auth = getAuth();
    await signOut(auth);
    ```
    """
    try:
        AuthService.revoke_user_sessions(db, str(current_user.id))
        return {"message": "Logged out successfully from all devices"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Logout failed: {str(e)}"
        )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """
    Get current user information
    
    Requires Firebase ID token in Authorization header
    """
    return UserResponse.from_orm(current_user)


@router.post("/api-keys", response_model=APIKeyResponse)
async def create_api_key(
    request: APIKeyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new API key for programmatic access
    """
    key, api_key_obj = AuthService.create_api_key(
        db=db,
        user_id=str(current_user.id),
        name=request.name,
        scopes=request.scopes
    )
    
    return APIKeyResponse(
        id=str(api_key_obj.id),
        name=api_key_obj.name,
        key=key,  # Only shown once!
        prefix=api_key_obj.prefix,
        created_at=api_key_obj.created_at,
        expires_at=api_key_obj.expires_at
    )


@router.get("/api-keys")
async def list_api_keys(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    List all API keys for current user (without the actual key value)
    """
    from app.models.api_key import APIKey
    
    keys = db.query(APIKey).filter(APIKey.user_id == current_user.id).all()
    
    return [
        {
            "id": str(key.id),
            "name": key.name,
            "prefix": key.prefix,
            "is_active": key.is_active,
            "created_at": key.created_at,
            "expires_at": key.expires_at,
            "last_used_at": key.last_used_at,
            "usage_count": key.usage_count
        }
        for key in keys
    ]


@router.delete("/api-keys/{key_id}")
async def delete_api_key(
    key_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete (revoke) an API key
    """
    from app.models.api_key import APIKey
    
    api_key = db.query(APIKey).filter(
        APIKey.id == key_id,
        APIKey.user_id == current_user.id
    ).first()
    
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found"
        )
    
    db.delete(api_key)
    db.commit()
    
    return {"message": "API key deleted successfully"}
