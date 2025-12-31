"""
API Key model for authentication
"""
from sqlalchemy import Column, String, DateTime, ForeignKey, JSON, Boolean, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime, timedelta
import uuid
import secrets
import hashlib

from app.database import Base


class APIKey(Base):
    """API Key model for programmatic access"""
    __tablename__ = "api_keys"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Key details
    name = Column(String(255), nullable=False)
    key_hash = Column(String(64), unique=True, nullable=False, index=True)  # SHA256 hash
    prefix = Column(String(10), nullable=False)  # First 8 chars for identification
    
    # Permissions
    scopes = Column(JSON, default=list)  # List of allowed scopes
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Usage tracking
    last_used_at = Column(DateTime)
    usage_count = Column(Integer, default=0)
    
    # Extra metadata (renamed to avoid SQLAlchemy reserved word)
    extra_data = Column(JSON)  # Additional metadata (IP restrictions, etc.)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    expires_at = Column(DateTime, default=lambda: datetime.utcnow() + timedelta(days=365))
    
    # Relationships
    user = relationship("User", back_populates="api_keys")

    def __repr__(self):
        return f"<APIKey(id={self.id}, prefix={self.prefix}, user_id={self.user_id})>"

    @staticmethod
    def generate_key() -> tuple[str, str, str]:
        """
        Generate a new API key
        Returns: (key, key_hash, prefix)
        """
        # Generate random key: wcua_<random_40_chars>
        random_part = secrets.token_urlsafe(30)
        key = f"wcua_{random_part}"
        
        # Create hash for storage
        key_hash = hashlib.sha256(key.encode()).hexdigest()
        
        # Get prefix for display
        prefix = key[:8]
        
        return key, key_hash, prefix

    @staticmethod
    def hash_key(key: str) -> str:
        """Hash an API key for comparison"""
        return hashlib.sha256(key.encode()).hexdigest()
