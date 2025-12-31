"""
Firebase Admin SDK Configuration
"""
import os
import json
import logging
from typing import Optional
import firebase_admin
from firebase_admin import credentials, auth

logger = logging.getLogger(__name__)


class FirebaseConfig:
    """Firebase configuration and initialization"""
    
    _initialized = False
    
    @classmethod
    def initialize(cls) -> None:
        """Initialize Firebase Admin SDK"""
        if cls._initialized:
            logger.info("Firebase already initialized")
            return
        
        try:
            # Method 1: Use service account JSON file (easier for development)
            service_account_path = os.getenv("FIREBASE_SERVICE_ACCOUNT_PATH")
            
            if service_account_path and os.path.exists(service_account_path):
                logger.info(f"Initializing Firebase from service account file: {service_account_path}")
                cred = credentials.Certificate(service_account_path)
                firebase_admin.initialize_app(cred)
                cls._initialized = True
                logger.info("✅ Firebase initialized successfully from service account file")
                return
            
            # Method 2: Use environment variables (better for production)
            firebase_private_key = os.getenv("FIREBASE_PRIVATE_KEY")
            firebase_client_email = os.getenv("FIREBASE_CLIENT_EMAIL")
            firebase_project_id = os.getenv("FIREBASE_PROJECT_ID")
            
            if all([firebase_private_key, firebase_client_email, firebase_project_id]):
                logger.info("Initializing Firebase from environment variables")
                
                # Fix private key formatting (replace \\n with actual newlines)
                firebase_private_key = firebase_private_key.replace('\\n', '\n')
                
                cred_dict = {
                    "type": "service_account",
                    "project_id": firebase_project_id,
                    "private_key_id": os.getenv("FIREBASE_PRIVATE_KEY_ID", ""),
                    "private_key": firebase_private_key,
                    "client_email": firebase_client_email,
                    "client_id": os.getenv("FIREBASE_CLIENT_ID", ""),
                    "auth_uri": os.getenv("FIREBASE_AUTH_URI", "https://accounts.google.com/o/oauth2/auth"),
                    "token_uri": os.getenv("FIREBASE_TOKEN_URI", "https://oauth2.googleapis.com/token"),
                    "auth_provider_x509_cert_url": os.getenv(
                        "FIREBASE_AUTH_PROVIDER_CERT_URL",
                        "https://www.googleapis.com/oauth2/v1/certs"
                    ),
                    "client_x509_cert_url": os.getenv("FIREBASE_CLIENT_CERT_URL", "")
                }
                
                cred = credentials.Certificate(cred_dict)
                firebase_admin.initialize_app(cred)
                cls._initialized = True
                logger.info("✅ Firebase initialized successfully from environment variables")
                return
            
            # Method 3: Default credentials (for GCP deployments)
            logger.warning("No Firebase credentials found, trying default credentials...")
            firebase_admin.initialize_app()
            cls._initialized = True
            logger.info("✅ Firebase initialized with default credentials")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Firebase: {e}")
            raise RuntimeError(f"Firebase initialization failed: {e}")
    
    @classmethod
    def is_initialized(cls) -> bool:
        """Check if Firebase is initialized"""
        return cls._initialized
    
    @classmethod
    def verify_token(cls, id_token: str) -> Optional[dict]:
        """
        Verify Firebase ID token
        
        Args:
            id_token: Firebase ID token from client
            
        Returns:
            Decoded token payload or None if invalid
        """
        if not cls._initialized:
            cls.initialize()
        
        try:
            decoded_token = auth.verify_id_token(id_token)
            return decoded_token
        except auth.InvalidIdTokenError:
            logger.warning("Invalid Firebase ID token")
            return None
        except auth.ExpiredIdTokenError:
            logger.warning("Expired Firebase ID token")
            return None
        except Exception as e:
            logger.error(f"Error verifying Firebase token: {e}")
            return None
    
    @classmethod
    def get_user(cls, uid: str) -> Optional[auth.UserRecord]:
        """
        Get Firebase user by UID
        
        Args:
            uid: Firebase user ID
            
        Returns:
            Firebase UserRecord or None if not found
        """
        if not cls._initialized:
            cls.initialize()
        
        try:
            user = auth.get_user(uid)
            return user
        except auth.UserNotFoundError:
            logger.warning(f"Firebase user not found: {uid}")
            return None
        except Exception as e:
            logger.error(f"Error getting Firebase user: {e}")
            return None
    
    @classmethod
    def get_user_by_email(cls, email: str) -> Optional[auth.UserRecord]:
        """
        Get Firebase user by email
        
        Args:
            email: User email address
            
        Returns:
            Firebase UserRecord or None if not found
        """
        if not cls._initialized:
            cls.initialize()
        
        try:
            user = auth.get_user_by_email(email)
            return user
        except auth.UserNotFoundError:
            logger.warning(f"Firebase user not found: {email}")
            return None
        except Exception as e:
            logger.error(f"Error getting Firebase user by email: {e}")
            return None
    
    @classmethod
    def create_custom_token(cls, uid: str, additional_claims: Optional[dict] = None) -> str:
        """
        Create a custom Firebase token
        
        Args:
            uid: Firebase user ID
            additional_claims: Optional additional claims to include in token
            
        Returns:
            Custom token string
        """
        if not cls._initialized:
            cls.initialize()
        
        try:
            custom_token = auth.create_custom_token(uid, additional_claims)
            return custom_token.decode('utf-8')
        except Exception as e:
            logger.error(f"Error creating custom token: {e}")
            raise
    
    @classmethod
    def revoke_refresh_tokens(cls, uid: str) -> None:
        """
        Revoke all refresh tokens for a user (logout all sessions)
        
        Args:
            uid: Firebase user ID
        """
        if not cls._initialized:
            cls.initialize()
        
        try:
            auth.revoke_refresh_tokens(uid)
            logger.info(f"Revoked refresh tokens for user: {uid}")
        except Exception as e:
            logger.error(f"Error revoking refresh tokens: {e}")
            raise
    
    @classmethod
    def delete_user(cls, uid: str) -> None:
        """
        Delete a Firebase user
        
        Args:
            uid: Firebase user ID
        """
        if not cls._initialized:
            cls.initialize()
        
        try:
            auth.delete_user(uid)
            logger.info(f"Deleted Firebase user: {uid}")
        except Exception as e:
            logger.error(f"Error deleting Firebase user: {e}")
            raise


# Initialize Firebase on module import
def init_firebase():
    """Initialize Firebase Admin SDK"""
    FirebaseConfig.initialize()
