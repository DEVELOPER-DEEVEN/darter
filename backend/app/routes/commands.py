"""
Command execution routes
"""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID

from app.database import get_db
from app.services.command_service import CommandService
from app.services.llm_service import LLMService
from app.services.action_executor import ActionExecutor
from app.models.command import Command, CommandStatus, CommandSource
from app.models.user import User
from app.middleware.auth_middleware import get_current_active_user

router = APIRouter(prefix="/api/v1/commands", tags=["Commands"])


# Request/Response Models
class CommandExecuteRequest(BaseModel):
    command_text: str = Field(..., min_length=1, max_length=5000)
    source: CommandSource = CommandSource.API
    include_screenshot: bool = False
    metadata: Optional[Dict[str, Any]] = None

    class Config:
        json_schema_extra = {
            "example": {
                "command_text": "Open Notepad and type 'Hello World'",
                "source": "mobile",
                "include_screenshot": True
            }
        }


class CommandResponse(BaseModel):
    id: str
    command_text: str
    status: str
    source: str
    actions: Optional[List[Dict[str, Any]]]
    result: Optional[Dict[str, Any]]
    error_message: Optional[str]
    screenshots: Optional[List[str]]
    llm_provider: Optional[str]
    llm_model: Optional[str]
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]

    class Config:
        from_attributes = True


class CommandListResponse(BaseModel):
    commands: List[CommandResponse]
    total: int
    page: int
    page_size: int


# Background task for command execution
async def execute_command_background(
    command_id: UUID,
    db: Session,
    include_screenshot: bool = False
):
    """Execute command in background"""
    import logging
    logger = logging.getLogger(__name__)
    
    command_service = CommandService(db)
    llm_service = LLMService()
    action_executor = ActionExecutor()
    
    try:
        # Update status to executing
        command_service.update_status(command_id, CommandStatus.EXECUTING)
        
        # Get command
        command = command_service.get_command(command_id)
        if not command:
            return
        
        # Capture screenshot if requested
        screenshot_base64 = None
        if include_screenshot:
            try:
                screenshot_base64 = await action_executor.capture_screen()
            except Exception as e:
                logger.warning(f"Screenshot capture failed: {e}")
        
        # Generate actions using LLM
        command_service.add_log(command_id, "INFO", "Generating action plan with LLM")
        
        actions, provider, model, tokens = await llm_service.generate_actions(
            command_text=command.command_text,
            screenshot_base64=screenshot_base64,
            context=command.metadata
        )
        
        # Store LLM info
        command_service.set_llm_info(command_id, provider, model, tokens)
        command_service.set_actions(command_id, actions)
        
        command_service.add_log(
            command_id,
            "INFO",
            f"Generated {len(actions)} actions using {provider}/{model}"
        )
        
        # Execute actions
        command_service.add_log(command_id, "INFO", "Executing actions")
        
        result = await action_executor.execute_actions(actions)
        
        # Store result
        command_service.set_result(
            command_id,
            result,
            screenshots=result.get("screenshots", [])
        )
        
        # Update final status
        if result["success"]:
            command_service.update_status(command_id, CommandStatus.COMPLETED)
            command_service.add_log(command_id, "INFO", "Command completed successfully")
        else:
            command_service.update_status(
                command_id,
                CommandStatus.FAILED,
                error_message=result.get("error")
            )
            command_service.add_log(command_id, "ERROR", f"Command failed: {result.get('error')}")
    
    except Exception as e:
        logger.exception(f"Command execution failed: {e}")
        command_service.update_status(command_id, CommandStatus.FAILED, error_message=str(e))
        command_service.add_log(command_id, "ERROR", f"Execution error: {str(e)}")


# Routes
@router.post("/execute", response_model=CommandResponse, status_code=status.HTTP_202_ACCEPTED)
async def execute_command(
    request: CommandExecuteRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Execute a command
    
    The command will be processed asynchronously in the background.
    Use GET /commands/{id} to check status and results.
    """
    # Create command service
    command_service = CommandService(db)
    
    # Create command
    command = command_service.create_command(
        user_id=current_user.id,
        command_text=request.command_text,
        source=request.source,
        metadata=request.metadata
    )
    
    # Add background task for execution
    background_tasks.add_task(
        execute_command_background,
        command.id,
        db,
        request.include_screenshot
    )
    
    return CommandResponse.from_orm(command)


@router.get("/{command_id}", response_model=CommandResponse)
async def get_command(
    command_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get command by ID
    """
    command_service = CommandService(db)
    command = command_service.get_command(command_id)
    
    if not command:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Command not found"
        )
    
    # Verify ownership
    if command.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    return CommandResponse.from_orm(command)


@router.get("/", response_model=CommandListResponse)
async def list_commands(
    status: Optional[CommandStatus] = None,
    page: int = 1,
    page_size: int = 20,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    List commands for current user
    """
    if page < 1:
        page = 1
    if page_size < 1 or page_size > 100:
        page_size = 20
    
    offset = (page - 1) * page_size
    
    command_service = CommandService(db)
    commands = command_service.get_user_commands(
        user_id=current_user.id,
        status=status,
        limit=page_size,
        offset=offset
    )
    
    # Get total count
    total = db.query(Command).filter(Command.user_id == current_user.id).count()
    
    return CommandListResponse(
        commands=[CommandResponse.from_orm(cmd) for cmd in commands],
        total=total,
        page=page,
        page_size=page_size
    )


@router.delete("/{command_id}")
async def cancel_command(
    command_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Cancel a pending or executing command
    """
    command_service = CommandService(db)
    command = command_service.get_command(command_id)
    
    if not command:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Command not found"
        )
    
    # Verify ownership
    if command.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    command = command_service.cancel_command(command_id)
    
    return {"message": "Command cancelled successfully"}


@router.post("/{command_id}/approve")
async def approve_command(
    command_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Approve a command that requires approval
    """
    command_service = CommandService(db)
    command = command_service.get_command(command_id)
    
    if not command:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Command not found"
        )
    
    # Verify ownership or admin
    if command.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    command = command_service.approve_command(command_id, current_user.id)
    
    return CommandResponse.from_orm(command)


@router.get("/{command_id}/logs")
async def get_command_logs(
    command_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get execution logs for a command
    """
    command_service = CommandService(db)
    command = command_service.get_command(command_id)
    
    if not command:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Command not found"
        )
    
    # Verify ownership
    if command.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    logs = command_service.get_logs(command_id)
    
    return [
        {
            "id": str(log.id),
            "level": log.level,
            "message": log.message,
            "data": log.data,
            "timestamp": log.timestamp
        }
        for log in logs
    ]


@router.get("/stats/summary")
async def get_statistics(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get command statistics for current user
    """
    command_service = CommandService(db)
    stats = command_service.get_command_statistics(current_user.id)
    
    return stats
