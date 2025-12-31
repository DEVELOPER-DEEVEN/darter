"""
Authentication endpoints tests
"""


def test_register_user(client):
    """Test user registration endpoint"""
    response = client.post("/api/v1/auth/register", json={
        "email": "newuser@example.com",
        "username": "newuser",
        "password": "NewPassword123!",
        "full_name": "New User"
    })
    
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "newuser@example.com"
    assert data["username"] == "newuser"


def test_login(client, test_user):
    """Test login endpoint"""
    response = client.post("/api/v1/auth/login", json={
        "email": "test@example.com",
        "password": "TestPassword123!"
    })
    
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password(client, test_user):
    """Test login with wrong password"""
    response = client.post("/api/v1/auth/login", json={
        "email": "test@example.com",
        "password": "WrongPassword"
    })
    
    assert response.status_code == 401


def test_get_current_user(client, auth_headers):
    """Test getting current user info"""
    response = client.get("/api/v1/auth/me", headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "test@example.com"


def test_create_api_key(client, auth_headers):
    """Test creating API key"""
    response = client.post(
        "/api/v1/auth/api-keys",
        headers=auth_headers,
        json={
            "name": "Test API Key",
            "scopes": ["commands:execute"]
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Test API Key"
    assert "key" in data
    assert data["key"].startswith("wcua_")


def test_list_api_keys(client, auth_headers):
    """Test listing API keys"""
    # Create an API key first
    client.post(
        "/api/v1/auth/api-keys",
        headers=auth_headers,
        json={"name": "Test Key"}
    )
    
    response = client.get("/api/v1/auth/api-keys", headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0


def test_unauthorized_access(client):
    """Test unauthorized access"""
    response = client.get("/api/v1/auth/me")
    
    assert response.status_code == 403
