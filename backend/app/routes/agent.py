"""
Agent-specific routes for Windows Agent communication
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID

from app.database import get_db
from app.services.command_service import CommandService
from app.models.command import Command, CommandStatus
from app.models.user import User
from app.middleware.auth_middleware import get_current_user_from_api_key

router = APIRouter(prefix="/api/v1/agent", tags=["Agent"])


# Request/Response Models
class AgentStatusRequest(BaseModel):
    status: str
    version: str
    last_poll: datetime


class CommandStatusUpdate(BaseModel):
    status: CommandStatus
    error_message: Optional[str] = None


class CommandResultRequest(BaseModel):
    status: CommandStatus
    result: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    screenshots: Optional[List[str]] = []
    completed_at: Optional[datetime] = None
    failed_at: Optional[datetime] = None


class ScreenshotUpload(BaseModel):
    index: int
    data: str  # base64 encoded


class PendingCommandsResponse(BaseModel):
    commands: List[Dict[str, Any]]
    count: int


# Routes
@router.get("/commands/pending", response_model=PendingCommandsResponse)
async def get_pending_commands(
    limit: int = 10,
    user: User = Depends(get_current_user_from_api_key),
    db: Session = Depends(get_db)
):
    """
    Get pending commands for the agent to execute
    
    This endpoint is polled by Windows agents to fetch new commands.
    Only returns commands in PENDING or APPROVED status.
    """
    command_service = CommandService(db)
    
    # Get pending/approved commands for this user
    commands = db.query(Command).filter(
        Command.user_id == user.id,
        Command.status.in_([CommandStatus.PENDING, CommandStatus.APPROVED])
    ).order_by(
        Command.priority.asc(),
        Command.created_at.asc()
    ).limit(limit).all()
    
    # Convert to dict
    command_list = []
    for cmd in commands:
        command_list.append({
            "id": str(cmd.id),
            "command_text": cmd.command_text,
            "actions": cmd.actions,
            "source": cmd.source.value,
            "priority": cmd.priority,
            "created_at": cmd.created_at.isoformat()
        })
    
    return PendingCommandsResponse(
        commands=command_list,
        count=len(command_list)
    )


@router.patch("/commands/{command_id}/status")
async def update_command_status(
    command_id: UUID,
    request: CommandStatusUpdate,
    user: User = Depends(get_current_user_from_api_key),
    db: Session = Depends(get_db)
):
    """
    Update command execution status
    
    Called by agent to update status during execution
    """
    command_service = CommandService(db)
    
    # Verify command belongs to user
    command = command_service.get_command(command_id)
    if not command:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Command not found"
        )
    
    if command.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this command"
        )
    
    # Update status
    command_service.update_status(
        command_id,
        request.status,
        request.error_message
    )
    
    return {"message": "Status updated successfully"}


@router.post("/commands/{command_id}/result")
async def report_command_result(
    command_id: UUID,
    request: CommandResultRequest,
    user: User = Depends(get_current_user_from_api_key),
    db: Session = Depends(get_db)
):
    """
    Report final command execution result
    
    Called by agent after command execution completes (success or failure)
    """
    command_service = CommandService(db)
    
    # Verify command belongs to user
    command = command_service.get_command(command_id)
    if not command:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Command not found"
        )
    
    if command.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this command"
        )
    
    # Update command
    command.status = request.status
    command.result = request.result
    command.error_message = request.error_message
    command.screenshots = request.screenshots or []
    
    if request.status == CommandStatus.COMPLETED:
        command.completed_at = request.completed_at or datetime.utcnow()
        command_service.add_log(command_id, "INFO", "Command completed successfully")
    elif request.status == CommandStatus.FAILED:
        command.completed_at = request.failed_at or datetime.utcnow()
        command_service.add_log(
            command_id,
            "ERROR",
            f"Command failed: {request.error_message}"
        )
    
    db.commit()
    
    return {"message": "Result reported successfully"}


@router.post("/commands/{command_id}/screenshots")
async def upload_screenshot(
    command_id: UUID,
    request: ScreenshotUpload,
    user: User = Depends(get_current_user_from_api_key),
    db: Session = Depends(get_db)
):
    """
    Upload screenshot from command execution
    
    Accepts base64 encoded screenshot data
    """
    import base64
    import uuid as uuid_lib
    from pathlib import Path
    
    # Verify command belongs to user
    command = db.query(Command).filter(Command.id == command_id).first()
    if not command:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Command not found"
        )
    
    if command.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized"
        )
    
    # Save screenshot
    try:
        # Decode base64
        screenshot_data = base64.b64decode(request.data)
        
        # Create screenshots directory
        screenshots_dir = Path("screenshots") / str(command_id)
        screenshots_dir.mkdir(parents=True, exist_ok=True)
        
        # Save file
        filename = f"screenshot_{request.index}_{uuid_lib.uuid4().hex[:8]}.png"
        filepath = screenshots_dir / filename
        
        with open(filepath, 'wb') as f:
            f.write(screenshot_data)
        
        # Return URL
        url = f"/screenshots/{command_id}/{filename}"
        
        return {
            "message": "Screenshot uploaded",
            "url": url,
            "index": request.index
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload screenshot: {str(e)}"
        )


@router.post("/heartbeat")
async def agent_heartbeat(
    request: AgentStatusRequest,
    user: User = Depends(get_current_user_from_api_key),
    db: Session = Depends(get_db)
):
    """
    Agent heartbeat to indicate it's alive and polling
    
    Can be used for monitoring and detecting offline agents
    """
    # Update user's last activity
    user.last_login = datetime.utcnow()
    db.commit()
    
    return {
        "message": "Heartbeat received",
        "server_time": datetime.utcnow().isoformat(),
        "agent_version_ok": request.version >= "2.0.0"
    }
