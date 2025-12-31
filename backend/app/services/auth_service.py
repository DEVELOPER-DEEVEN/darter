"""
Authentication service for Firebase user management
"""
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session
import os
import secrets
import logging

from app.models.user import User, UserRole
from app.models.api_key import APIKey
from app.models.session import UserSession
from app.config.firebase_config import FirebaseConfig

logger = logging.getLogger(__name__)


class TokenData(BaseModel):
    """Token payload data"""
    user_id: str
    email: str
    role: str
    exp: datetime


class AuthService:
    """Authentication service using Firebase"""

    @staticmethod
    def verify_firebase_token(id_token: str) -> Optional[Dict[str, Any]]:
        """
        Verify Firebase ID token
        
        Args:
            id_token: Firebase ID token from client
            
        Returns:
            Decoded token payload with user info
        """
        return FirebaseConfig.verify_token(id_token)

    @staticmethod
    def get_or_create_user(
        db: Session,
        firebase_uid: str,
        email: str,
        username: Optional[str] = None,
        full_name: Optional[str] = None,
        role: UserRole = UserRole.USER
    ) -> User:
        """
        Get existing user or create new user from Firebase authentication
        
        Args:
            db: Database session
            firebase_uid: Firebase user ID
            email: User email
            username: Optional username
            full_name: Optional full name
            role: User role
            
        Returns:
            User object
        """
        # Check if user exists by Firebase UID
        user = db.query(User).filter(User.firebase_uid == firebase_uid).first()
        
        if user:
            # Update last login
            user.last_login = datetime.utcnow()
            # Update email if changed in Firebase
            if user.email != email:
                user.email = email
            db.commit()
            db.refresh(user)
            return user
        
        # Check if user exists by email (migration scenario)
        user = db.query(User).filter(User.email == email).first()
        
        if user:
            # Link Firebase UID to existing user
            user.firebase_uid = firebase_uid
            user.last_login = datetime.utcnow()
            db.commit()
            db.refresh(user)
            return user
        
        # Create new user
        user = User(
            firebase_uid=firebase_uid,
            email=email,
            username=username or email.split('@')[0],  # Use email prefix if no username
            full_name=full_name,
            role=role,
            is_active=True,
            is_verified=True,  # Firebase handles email verification
            last_login=datetime.utcnow()
        )
        
        db.add(user)
        db.commit()
        db.refresh(user)
        
        logger.info(f"Created new user from Firebase: {email}")
        return user

    @staticmethod
    def authenticate_firebase_user(db: Session, id_token: str) -> Optional[User]:
        """
        Authenticate user with Firebase ID token
        
        Args:
            db: Database session
            id_token: Firebase ID token from client
            
        Returns:
            User object or None if authentication fails
        """
        # Verify Firebase token
        decoded_token = AuthService.verify_firebase_token(id_token)
        
        if not decoded_token:
            logger.warning("Invalid Firebase token")
            return None
        
        firebase_uid = decoded_token.get('uid')
        email = decoded_token.get('email')
        name = decoded_token.get('name')
        email_verified = decoded_token.get('email_verified', False)
        
        if not firebase_uid or not email:
            logger.error("Firebase token missing uid or email")
            return None
        
        # Get or create user
        user = AuthService.get_or_create_user(
            db=db,
            firebase_uid=firebase_uid,
            email=email,
            full_name=name
        )
        
        if not user.is_active:
            logger.warning(f"Inactive user attempted login: {email}")
            raise ValueError("User account is disabled")
        
        # Update verification status from Firebase
        if email_verified and not user.is_verified:
            user.is_verified = True
            db.commit()
        
        return user

    @staticmethod
    def revoke_user_sessions(db: Session, user_id: str) -> None:
        """
        Revoke all sessions for a user (logout all devices)
        
        Args:
            db: Database session
            user_id: User ID
        """
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            raise ValueError("User not found")
        
        # Revoke Firebase refresh tokens
        try:
            FirebaseConfig.revoke_refresh_tokens(user.firebase_uid)
            logger.info(f"Revoked Firebase refresh tokens for user: {user.email}")
        except Exception as e:
            logger.error(f"Failed to revoke Firebase tokens: {e}")
        
        # Deactivate all sessions in database
        sessions = db.query(UserSession).filter(
            UserSession.user_id == user_id,
            UserSession.is_active == True
        ).all()
        
        for session in sessions:
            session.is_active = False
        
        db.commit()
        logger.info(f"Deactivated {len(sessions)} sessions for user: {user.email}")

    @staticmethod
    def create_api_key(
        db: Session,
        user_id: str,
        name: str,
        scopes: Optional[list] = None
    ) -> tuple[str, APIKey]:
        """Create a new API key for user"""
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            raise ValueError("User not found")
        
        # Generate API key
        key, key_hash, prefix = APIKey.generate_key()
        
        # Create API key record
        api_key = APIKey(
            user_id=user.id,
            name=name,
            key_hash=key_hash,
            prefix=prefix,
            scopes=scopes or []
        )
        
        db.add(api_key)
        db.commit()
        db.refresh(api_key)
        
        return key, api_key

    @staticmethod
    def verify_api_key(db: Session, key: str) -> Optional[User]:
        """Verify API key and return associated user"""
        key_hash = APIKey.hash_key(key)
        
        api_key = db.query(APIKey).filter(
            APIKey.key_hash == key_hash,
            APIKey.is_active == True
        ).first()
        
        if not api_key:
            return None
        
        # Check expiration
        if api_key.expires_at and datetime.utcnow() > api_key.expires_at:
            return None
        
        # Update usage
        api_key.last_used_at = datetime.utcnow()
        api_key.usage_count += 1
        db.commit()
        
        return api_key.user
