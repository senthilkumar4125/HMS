from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import JWTError, jwt
from passlib.context import CryptContext
from passlib.hash import bcrypt
import secrets
import os

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT Configuration
SECRET_KEY = os.getenv("SECRET_KEY", secrets.token_urlsafe(32))
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    """Generate password hash."""
    return pwd_context.hash(password)

def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT access token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire, "type": "access"})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def create_refresh_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT refresh token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    
    to_encode.update({"exp": expire, "type": "refresh"})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_token(token: str, token_type: str = "access") -> Optional[Dict[str, Any]]:
    """Verify and decode JWT token."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        
        # Check token type
        if payload.get("type") != token_type:
            return None
            
        # Check expiration
        exp = payload.get("exp")
        if exp is None or datetime.fromtimestamp(exp) < datetime.utcnow():
            return None
            
        return payload
    except JWTError:
        return None

def generate_two_factor_secret() -> str:
    """Generate a secret for two-factor authentication."""
    return secrets.token_urlsafe(32)

def verify_two_factor_token(secret: str, token: str) -> bool:
    """Verify two-factor authentication token."""
    # This is a simplified implementation
    # In production, use pyotp or similar library
    import hashlib
    import time
    
    # Generate time-based token (simplified)
    current_time = int(time.time() // 30)  # 30-second window
    expected_token = hashlib.sha256(f"{secret}{current_time}".encode()).hexdigest()[:6]
    
    # Allow for time drift (check current and previous window)
    previous_time = current_time - 1
    expected_token_prev = hashlib.sha256(f"{secret}{previous_time}".encode()).hexdigest()[:6]
    
    return token in [expected_token, expected_token_prev]

def generate_password_reset_token(email: str) -> str:
    """Generate password reset token."""
    delta = timedelta(hours=1)  # Token expires in 1 hour
    now = datetime.utcnow()
    expires = now + delta
    exp = expires.timestamp()
    encoded_jwt = jwt.encode(
        {"exp": exp, "nbf": now, "sub": email, "type": "password_reset"},
        SECRET_KEY,
        algorithm=ALGORITHM,
    )
    return encoded_jwt

def verify_password_reset_token(token: str) -> Optional[str]:
    """Verify password reset token."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        
        # Check token type
        if payload.get("type") != "password_reset":
            return None
            
        # Check expiration
        exp = payload.get("exp")
        if exp is None or datetime.fromtimestamp(exp) < datetime.utcnow():
            return None
            
        return payload.get("sub")
    except JWTError:
        return None

def generate_api_key(user_id: int, name: str) -> str:
    """Generate API key for external integrations."""
    timestamp = str(int(datetime.utcnow().timestamp()))
    data = f"{user_id}:{name}:{timestamp}"
    signature = hashlib.sha256(f"{data}{SECRET_KEY}".encode()).hexdigest()
    return f"hms_{signature[:32]}"

def validate_api_key(api_key: str) -> Optional[Dict[str, Any]]:
    """Validate API key and return user info."""
    if not api_key.startswith("hms_"):
        return None
    
    # This is a simplified implementation
    # In production, store API keys in database with proper validation
    try:
        signature = api_key[4:]  # Remove "hms_" prefix
        # In production, look up the API key in database
        # For now, return a mock user
        return {
            "user_id": 1,
            "name": "API User",
            "permissions": ["read", "write"]
        }
    except Exception:
        return None
