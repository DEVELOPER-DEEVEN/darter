"""
Command model for tracking user commands and execution
"""
from sqlalchemy import Column, String, Text, DateTime, Boolean, ForeignKey, Enum as SQLEnum, Integer, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import enum

from app.database import Base


class CommandStatus(str, enum.Enum):
    """Command execution status"""
    PENDING = "pending"
    APPROVED = "approved"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class CommandSource(str, enum.Enum):
    """Source of command input"""
    MOBILE = "mobile"
    WEB = "web"
    IVR = "ivr"
    API = "api"


class Command(Base):
    """Command model for storing user commands and execution details"""
    __tablename__ = "commands"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Command details
    command_text = Column(Text, nullable=False)
    source = Column(SQLEnum(CommandSource), nullable=False)
    status = Column(SQLEnum(CommandStatus), default=CommandStatus.PENDING, nullable=False, index=True)
    
    # Execution details
    actions = Column(JSON)  # List of actions to execute
    current_action_index = Column(Integer, default=0)
    
    # Results
    result = Column(JSON)  # Execution result
    error_message = Column(Text)
    screenshots = Column(JSON)  # List of screenshot URLs/paths
    
    # LLM details
    llm_provider = Column(String(50))  # cloud, local
    llm_model = Column(String(100))
    llm_tokens_used = Column(Integer, default=0)
    
    # Approval workflow
    requires_approval = Column(Boolean, default=False)
    approved_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    approved_at = Column(DateTime)
    
    # Command metadata (use extra_data to avoid SQLAlchemy reserved word)
    extra_data = Column(JSON)  # Additional metadata
    priority = Column(Integer, default=5)  # 1-10, lower is higher priority
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    
    # Relationships
    user = relationship("User", back_populates="commands", foreign_keys=[user_id])
    logs = relationship("CommandLog", back_populates="command", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Command(id={self.id}, status={self.status}, user_id={self.user_id})>"


class CommandLog(Base):
    """Detailed logs for command execution"""
    __tablename__ = "command_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    command_id = Column(UUID(as_uuid=True), ForeignKey("commands.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Log details
    level = Column(String(20), nullable=False)  # INFO, WARNING, ERROR, DEBUG
    message = Column(Text, nullable=False)
    data = Column(JSON)  # Additional structured data
    
    # Timestamps
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Relationships
    command = relationship("Command", back_populates="logs")

    def __repr__(self):
        return f"<CommandLog(id={self.id}, level={self.level}, command_id={self.command_id})>"
