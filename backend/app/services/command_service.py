"""
Command processing service for managing command lifecycle
"""
from uuid import UUID
from sqlalchemy.orm import Session
from datetime import datetime
from typing import Optional, List, Dict, Any
import logging
import json

from app.models.command import Command, CommandLog, CommandStatus, CommandSource
from app.models.user import User

logger = logging.getLogger(__name__)


class CommandService:
    """Service for processing and managing commands"""

    def __init__(self, db: Session):
        self.db = db

    def create_command(
        self,
        user_id: UUID,
        command_text: str,
        source: CommandSource,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Command:
        """Create a new command"""
        # Create command
        command = Command(
            user_id=user_id,
            command_text=command_text,
            source=source,
            status=CommandStatus.PENDING,
            metadata=metadata or {}
        )
        
        self.db.add(command)
        self.db.commit()
        self.db.refresh(command)
        
        # Log creation
        self.add_log(command.id, "INFO", f"Command created from {source.value}")
        
        logger.info(f"Command {command.id} created for user {user_id}")
        return command

    def get_command(self, command_id: UUID) -> Optional[Command]:
        """Get command by ID"""
        return self.db.query(Command).filter(Command.id == command_id).first()

    def get_user_commands(
        self,
        user_id: UUID,
        status: Optional[CommandStatus] = None,
        limit: int = 20,
        offset: int = 0
    ) -> List[Command]:
        """Get commands for a user with optional filtering"""
        query = self.db.query(Command).filter(Command.user_id == user_id)
        
        if status:
            query = query.filter(Command.status == status)
        
        query = query.order_by(Command.created_at.desc())
        query = query.offset(offset).limit(limit)
        
        return query.all()

    def update_status(
        self,
        command_id: UUID,
        status: CommandStatus,
        error_message: Optional[str] = None
    ) -> Optional[Command]:
        """Update command status"""
        command = self.get_command(command_id)
        
        if not command:
            return None
        
        old_status = command.status
        command.status = status
        
        # Update timestamps
        if status == CommandStatus.EXECUTING and not command.started_at:
            command.started_at = datetime.utcnow()
        elif status in [CommandStatus.COMPLETED, CommandStatus.FAILED, CommandStatus.CANCELLED]:
            command.completed_at = datetime.utcnow()
        
        if error_message:
            command.error_message = error_message
        
        self.db.commit()
        self.db.refresh(command)
        
        # Log status change
        self.add_log(
            command_id,
            "INFO" if status != CommandStatus.FAILED else "ERROR",
            f"Status changed from {old_status.value} to {status.value}",
            {"error": error_message} if error_message else None
        )
        
        logger.info(f"Command {command_id} status updated: {old_status} -> {status}")
        return command

    def set_actions(self, command_id: UUID, actions: List[Dict[str, Any]]) -> Optional[Command]:
        """Set actions for command execution"""
        command = self.get_command(command_id)
        
        if not command:
            return None
        
        command.actions = actions
        command.current_action_index = 0
        self.db.commit()
        self.db.refresh(command)
        
        self.add_log(command_id, "INFO", f"Actions set: {len(actions)} actions planned")
        
        return command

    def update_action_index(self, command_id: UUID, index: int) -> Optional[Command]:
        """Update current action index"""
        command = self.get_command(command_id)
        
        if not command:
            return None
        
        command.current_action_index = index
        self.db.commit()
        
        return command

    def set_result(
        self,
        command_id: UUID,
        result: Dict[str, Any],
        screenshots: Optional[List[str]] = None
    ) -> Optional[Command]:
        """Set command execution result"""
        command = self.get_command(command_id)
        
        if not command:
            return None
        
        command.result = result
        
        if screenshots:
            command.screenshots = screenshots
        
        self.db.commit()
        self.db.refresh(command)
        
        self.add_log(command_id, "INFO", "Execution result stored")
        
        return command

    def set_llm_info(
        self,
        command_id: UUID,
        provider: str,
        model: str,
        tokens_used: int
    ) -> Optional[Command]:
        """Set LLM usage information"""
        command = self.get_command(command_id)
        
        if not command:
            return None
        
        command.llm_provider = provider
        command.llm_model = model
        command.llm_tokens_used = tokens_used
        
        self.db.commit()
        
        return command

    def approve_command(self, command_id: UUID, approver_id: UUID) -> Optional[Command]:
        """Approve a command that requires approval"""
        command = self.get_command(command_id)
        
        if not command:
            return None
        
        command.status = CommandStatus.APPROVED
        command.approved_by = approver_id
        command.approved_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(command)
        
        self.add_log(command_id, "INFO", f"Command approved by user {approver_id}")
        
        return command

    def cancel_command(self, command_id: UUID) -> Optional[Command]:
        """Cancel a pending or executing command"""
        command = self.get_command(command_id)
        
        if not command:
            return None
        
        if command.status in [CommandStatus.COMPLETED, CommandStatus.FAILED, CommandStatus.CANCELLED]:
            return command  # Already finished
        
        return self.update_status(command_id, CommandStatus.CANCELLED)

    def add_log(
        self,
        command_id: UUID,
        level: str,
        message: str,
        data: Optional[Dict[str, Any]] = None
    ):
        """Add a log entry for a command"""
        log = CommandLog(
            command_id=command_id,
            level=level,
            message=message,
            data=data
        )
        
        self.db.add(log)
        self.db.commit()

    def get_logs(self, command_id: UUID) -> List[CommandLog]:
        """Get all logs for a command"""
        return self.db.query(CommandLog).filter(
            CommandLog.command_id == command_id
        ).order_by(CommandLog.timestamp.asc()).all()

    def delete_command(self, command_id: UUID) -> bool:
        """Delete a command and all its logs"""
        command = self.get_command(command_id)
        
        if not command:
            return False
        
        self.db.delete(command)
        self.db.commit()
        
        logger.info(f"Command {command_id} deleted")
        return True

    def get_command_statistics(self, user_id: UUID) -> Dict[str, Any]:
        """Get command statistics for a user"""
        total = self.db.query(Command).filter(Command.user_id == user_id).count()
        completed = self.db.query(Command).filter(
            Command.user_id == user_id,
            Command.status == CommandStatus.COMPLETED
        ).count()
        failed = self.db.query(Command).filter(
            Command.user_id == user_id,
            Command.status == CommandStatus.FAILED
        ).count()
        pending = self.db.query(Command).filter(
            Command.user_id == user_id,
            Command.status.in_([CommandStatus.PENDING, CommandStatus.APPROVED, CommandStatus.EXECUTING])
        ).count()
        
        return {
            "total": total,
            "completed": completed,
            "failed": failed,
            "pending": pending,
            "success_rate": (completed / total * 100) if total > 0 else 0
        }
