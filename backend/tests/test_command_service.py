"""
Command service tests
"""
import pytest
from app.services.command_service import CommandService
from app.models.command import CommandStatus, CommandSource


def test_create_command(test_db, test_user):
    """Test command creation"""
    service = CommandService(test_db)
    
    command = service.create_command(
        user_id=test_user.id,
        command_text="Open Notepad",
        source=CommandSource.API
    )
    
    assert command.command_text == "Open Notepad"
    assert command.source == CommandSource.API
    assert command.status == CommandStatus.PENDING
    assert command.user_id == test_user.id


def test_get_command(test_db, test_user):
    """Test getting command by ID"""
    service = CommandService(test_db)
    
    created_command = service.create_command(
        user_id=test_user.id,
        command_text="Test command",
        source=CommandSource.WEB
    )
    
    retrieved_command = service.get_command(created_command.id)
    
    assert retrieved_command is not None
    assert retrieved_command.id == created_command.id
    assert retrieved_command.command_text == "Test command"


def test_update_status(test_db, test_user):
    """Test updating command status"""
    service = CommandService(test_db)
    
    command = service.create_command(
        user_id=test_user.id,
        command_text="Test",
        source=CommandSource.API
    )
    
    updated = service.update_status(command.id, CommandStatus.EXECUTING)
    
    assert updated.status == CommandStatus.EXECUTING
    assert updated.started_at is not None


def test_set_actions(test_db, test_user):
    """Test setting command actions"""
    service = CommandService(test_db)
    
    command = service.create_command(
        user_id=test_user.id,
        command_text="Test",
        source=CommandSource.API
    )
    
    actions = [
        {"type": "click", "x": 100, "y": 200},
        {"type": "type", "text": "Hello"}
    ]
    
    updated = service.set_actions(command.id, actions)
    
    assert updated.actions == actions
    assert updated.current_action_index == 0


def test_cancel_command(test_db, test_user):
    """Test cancelling command"""
    service = CommandService(test_db)
    
    command = service.create_command(
        user_id=test_user.id,
        command_text="Test",
        source=CommandSource.API
    )
    
    cancelled = service.cancel_command(command.id)
    
    assert cancelled.status == CommandStatus.CANCELLED


def test_add_log(test_db, test_user):
    """Test adding command log"""
    service = CommandService(test_db)
    
    command = service.create_command(
        user_id=test_user.id,
        command_text="Test",
        source=CommandSource.API
    )
    
    service.add_log(command.id, "INFO", "Test log message", {"key": "value"})
    
    logs = service.get_logs(command.id)
    
    assert len(logs) > 0
    assert any(log.message == "Test log message" for log in logs)


def test_get_command_statistics(test_db, test_user):
    """Test getting command statistics"""
    service = CommandService(test_db)
    
    # Create some commands
    service.create_command(test_user.id, "Test 1", CommandSource.API)
    cmd2 = service.create_command(test_user.id, "Test 2", CommandSource.API)
    service.update_status(cmd2.id, CommandStatus.COMPLETED)
    
    stats = service.get_command_statistics(test_user.id)
    
    assert stats["total"] == 2
    assert stats["completed"] == 1
    assert stats["pending"] == 1
