"""
Integration tests for the complete API
"""
import pytest


def test_complete_workflow(client):
    """Test complete user workflow"""
    # 1. Register user
    register_response = client.post("/api/v1/auth/register", json={
        "email": "workflow@example.com",
        "username": "workflowuser",
        "password": "WorkflowPassword123!",
        "full_name": "Workflow User"
    })
    assert register_response.status_code == 201
    
    # 2. Login
    login_response = client.post("/api/v1/auth/login", json={
        "email": "workflow@example.com",
        "password": "WorkflowPassword123!"
    })
    assert login_response.status_code == 200
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    # 3. Get user profile
    profile_response = client.get("/api/v1/auth/me", headers=headers)
    assert profile_response.status_code == 200
    assert profile_response.json()["email"] == "workflow@example.com"
    
    # 4. Create API key
    api_key_response = client.post(
        "/api/v1/auth/api-keys",
        headers=headers,
        json={"name": "Test Key"}
    )
    assert api_key_response.status_code == 200
    
    # 5. Execute command
    command_response = client.post(
        "/api/v1/commands/execute",
        headers=headers,
        json={
            "command_text": "Open Notepad",
            "source": "api"
        }
    )
    assert command_response.status_code == 202
    command_id = command_response.json()["id"]
    
    # 6. Get command status
    status_response = client.get(f"/api/v1/commands/{command_id}", headers=headers)
    assert status_response.status_code == 200
    
    # 7. Get statistics
    stats_response = client.get("/api/v1/commands/stats/summary", headers=headers)
    assert stats_response.status_code == 200
    assert stats_response.json()["total"] >= 1


def test_health_check(client):
    """Test health check endpoint"""
    response = client.get("/health")
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data
    assert "timestamp" in data


def test_root_endpoint(client):
    """Test root endpoint"""
    response = client.get("/")
    
    assert response.status_code == 200
    data = response.json()
    assert "name" in data
    assert "version" in data
    assert "endpoints" in data


def test_openapi_schema(client):
    """Test OpenAPI schema is accessible"""
    response = client.get("/openapi.json")
    
    assert response.status_code == 200
    data = response.json()
    assert "openapi" in data
    assert "paths" in data
    assert "components" in data
