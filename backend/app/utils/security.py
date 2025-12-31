"""
Security utilities for input sanitization and validation

Note: Password validation is deprecated since we now use Firebase Authentication.
Firebase handles password strength, hashing, and security on their side.
"""
import re
from typing import Optional, Tuple


def validate_password_strength(password: str) -> Tuple[bool, Optional[str]]:
    """
    DEPRECATED: Password validation is handled by Firebase Authentication
    
    This function is kept for compatibility but is not used in Firebase auth flow.
    Firebase enforces its own password requirements (min 6 chars by default).
    
    You can configure Firebase password requirements in:
    Firebase Console > Authentication > Settings > Password policy
    
    Requirements:
    - At least 8 characters
    - At least one lowercase letter
    - At least one uppercase letter
    - At least one digit
    - At least one special character
    - No more than 100 characters
    
    Returns: (is_valid, error_message)
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    
    if len(password) > 100:
        return False, "Password must be no more than 100 characters"
    
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter"
    
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter"
    
    if not re.search(r"\d", password):
        return False, "Password must contain at least one digit"
    
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        return False, "Password must contain at least one special character (!@#$%^&*(),.?\":{}|<>)"
    
    # Check for common patterns
    common_passwords = [
        "password", "12345678", "qwerty", "admin", "letmein",
        "welcome", "monkey", "dragon", "master", "sunshine"
    ]
    
    if password.lower() in common_passwords:
        return False, "Password is too common, please choose a stronger password"
    
    return True, None


def sanitize_input(text: str, max_length: int = 10000) -> str:
    """
    Sanitize user input to prevent injection attacks
    
    - Remove null bytes
    - Trim to max length
    - Strip leading/trailing whitespace
    """
    if not text:
        return ""
    
    # Remove null bytes
    text = text.replace('\x00', '')
    
    # Limit length
    if len(text) > max_length:
        text = text[:max_length]
    
    # Strip whitespace
    text = text.strip()
    
    return text


def is_safe_filename(filename: str) -> bool:
    """
    Check if filename is safe (no path traversal)
    """
    if not filename:
        return False
    
    # Check for path traversal attempts
    if '..' in filename or '/' in filename or '\\' in filename:
        return False
    
    # Check for null bytes
    if '\x00' in filename:
        return False
    
    # Check length
    if len(filename) > 255:
        return False
    
    return True


def validate_email(email: str) -> bool:
    """
    Validate email format
    """
    # Basic email regex
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def validate_username(username: str) -> Tuple[bool, Optional[str]]:
    """
    Validate username meets requirements
    
    Requirements:
    - 3-100 characters
    - Only alphanumeric, underscore, and hyphen
    - Must start with letter or number
    """
    if len(username) < 3:
        return False, "Username must be at least 3 characters"
    
    if len(username) > 100:
        return False, "Username must be no more than 100 characters"
    
    if not re.match(r'^[a-zA-Z0-9][a-zA-Z0-9_-]*$', username):
        return False, "Username must start with a letter or number and contain only letters, numbers, underscores, and hyphens"
    
    return True, None


def constant_time_compare(a: str, b: str) -> bool:
    """
    Compare two strings in constant time to prevent timing attacks
    """
    if len(a) != len(b):
        return False
    
    result = 0
    for x, y in zip(a, b):
        result |= ord(x) ^ ord(y)
    
    return result == 0
