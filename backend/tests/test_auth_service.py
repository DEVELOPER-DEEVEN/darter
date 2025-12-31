"""
Authentication service tests
"""
import pytest
from app.services.auth_service import AuthService
from app.models.user import User, UserRole


def test_hash_password():
    """Test password hashing"""
    password = "TestPassword123!"
    hashed = AuthService.hash_password(password)
    
    assert hashed != password
    assert AuthService.verify_password(password, hashed)


def test_verify_password():
    """Test password verification"""
    password = "TestPassword123!"
    wrong_password = "WrongPassword"
    hashed = AuthService.hash_password(password)
    
    assert AuthService.verify_password(password, hashed)
    assert not AuthService.verify_password(wrong_password, hashed)


def test_register_user(test_db):
    """Test user registration"""
    user = AuthService.register_user(
        db=test_db,
        email="newuser@example.com",
        username="newuser",
        password="NewPassword123!",
        full_name="New User"
    )
    
    assert user.email == "newuser@example.com"
    assert user.username == "newuser"
    assert user.full_name == "New User"
    assert user.role == UserRole.USER
    assert user.is_active


def test_register_duplicate_user(test_db, test_user):
    """Test registering duplicate user fails"""
    with pytest.raises(ValueError):
        AuthService.register_user(
            db=test_db,
            email=test_user.email,
            username="differentusername",
            password="Password123!"
        )


def test_authenticate_user(test_db, test_user):
    """Test user authentication"""
    user = AuthService.authenticate_user(
        db=test_db,
        email=test_user.email,
        password="TestPassword123!"
    )
    
    assert user is not None
    assert user.id == test_user.id


def test_authenticate_wrong_password(test_db, test_user):
    """Test authentication with wrong password fails"""
    user = AuthService.authenticate_user(
        db=test_db,
        email=test_user.email,
        password="WrongPassword"
    )
    
    assert user is None


def test_create_access_token():
    """Test JWT token creation"""
    token_data = {
        "user_id": "123",
        "email": "test@example.com",
        "role": "user"
    }
    
    token = AuthService.create_access_token(token_data)
    
    assert token is not None
    assert isinstance(token, str)


def test_decode_token():
    """Test JWT token decoding"""
    token_data = {
        "user_id": "123",
        "email": "test@example.com",
        "role": "user"
    }
    
    token = AuthService.create_access_token(token_data)
    decoded = AuthService.decode_token(token)
    
    assert decoded is not None
    assert decoded["user_id"] == "123"
    assert decoded["email"] == "test@example.com"


def test_create_api_key(test_db, test_user):
    """Test API key creation"""
    key, api_key_obj = AuthService.create_api_key(
        db=test_db,
        user_id=str(test_user.id),
        name="Test API Key",
        scopes=["commands:execute"]
    )
    
    assert key.startswith("wcua_")
    assert api_key_obj.name == "Test API Key"
    assert api_key_obj.user_id == test_user.id


def test_verify_api_key(test_db, test_user):
    """Test API key verification"""
    key, api_key_obj = AuthService.create_api_key(
        db=test_db,
        user_id=str(test_user.id),
        name="Test Key"
    )
    
    user = AuthService.verify_api_key(test_db, key)
    
    assert user is not None
    assert user.id == test_user.id
