"""
Command endpoints tests
"""


def test_execute_command(client, auth_headers):
    """Test command execution endpoint"""
    response = client.post(
        "/api/v1/commands/execute",
        headers=auth_headers,
        json={
            "command_text": "Open Notepad",
            "source": "api"
        }
    )
    
    assert response.status_code == 202
    data = response.json()
    assert data["command_text"] == "Open Notepad"
    assert data["status"] == "pending"


def test_get_command(client, auth_headers):
    """Test getting command by ID"""
    # Create command first
    create_response = client.post(
        "/api/v1/commands/execute",
        headers=auth_headers,
        json={
            "command_text": "Test command",
            "source": "api"
        }
    )
    
    command_id = create_response.json()["id"]
    
    # Get command
    response = client.get(f"/api/v1/commands/{command_id}", headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == command_id


def test_list_commands(client, auth_headers):
    """Test listing commands"""
    # Create some commands
    client.post(
        "/api/v1/commands/execute",
        headers=auth_headers,
        json={"command_text": "Test 1", "source": "api"}
    )
    
    response = client.get("/api/v1/commands/", headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert "commands" in data
    assert "total" in data
    assert isinstance(data["commands"], list)


def test_cancel_command(client, auth_headers):
    """Test cancelling command"""
    # Create command
    create_response = client.post(
        "/api/v1/commands/execute",
        headers=auth_headers,
        json={"command_text": "Test", "source": "api"}
    )
    
    command_id = create_response.json()["id"]
    
    # Cancel command
    response = client.delete(f"/api/v1/commands/{command_id}", headers=auth_headers)
    
    assert response.status_code == 200


def test_get_command_logs(client, auth_headers):
    """Test getting command logs"""
    # Create command
    create_response = client.post(
        "/api/v1/commands/execute",
        headers=auth_headers,
        json={"command_text": "Test", "source": "api"}
    )
    
    command_id = create_response.json()["id"]
    
    # Get logs
    response = client.get(f"/api/v1/commands/{command_id}/logs", headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


def test_get_statistics(client, auth_headers):
    """Test getting command statistics"""
    response = client.get("/api/v1/commands/stats/summary", headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert "completed" in data
    assert "failed" in data
