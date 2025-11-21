"""Authentication and authorization utilities."""

from datetime import datetime, timedelta
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext

from core.config import settings

# Password hashing context
# Using bcrypt for password hashing (OWASP recommended)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# HTTP Bearer token security scheme
security = HTTPBearer()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plain password against a bcrypt-hashed password.
    
    Uses passlib's CryptContext to verify passwords. This provides secure
    password verification using bcrypt hashing algorithm.
    
    Args:
        plain_password: Plain text password to verify
        hashed_password: Previously hashed password from database
    
    Returns:
        True if password matches hash, False otherwise
    """
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """
    Hash a password using bcrypt.

    Args:
        password: Plain text password

    Returns:
        Hashed password
    """
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT access token.

    Args:
        data: Dictionary of data to encode in token
        expires_delta: Optional expiration time delta

    Returns:
        Encoded JWT token
    """
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(
            minutes=settings.access_token_expire_minutes
        )

    to_encode.update({"exp": expire, "iat": datetime.utcnow()})

    # Encode JWT token
    # Using HS256 algorithm (symmetric encryption)
    # In production, consider RS256 for asymmetric encryption
    encoded_jwt = jwt.encode(
        to_encode, settings.secret_key, algorithm=settings.algorithm
    )

    return encoded_jwt


def decode_access_token(token: str) -> Optional[dict]:
    """
    Decode and verify a JWT access token.

    Args:
        token: JWT token string

    Returns:
        Decoded token payload or None if invalid
    """
    try:
        payload = jwt.decode(
            token, settings.secret_key, algorithms=[settings.algorithm]
        )
        return payload
    except JWTError:
        return None


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """
    Get current authenticated user from JWT token.

    This is a dependency for FastAPI endpoints that require authentication.

    Args:
        credentials: HTTP Bearer token credentials

    Returns:
        User data from token

    Raises:
        HTTPException: If token is invalid or missing
    """
    token = credentials.credentials
    payload = decode_access_token(token)

    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Extract user info from payload
    # In a real app, you might validate user still exists in database
    user_id: Optional[str] = payload.get("sub")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return {"id": user_id, "username": payload.get("username", "user")}


# Demo user credentials for development and testing
# 
# NOTE: This is a hardcoded demo user. In production, user credentials should
# be stored in a database with proper password hashing and user management.
#
# The password hash below is for "demo" password, but due to Python 3.13
# compatibility issues with bcrypt, the authenticate_user function includes
# a fallback for demo purposes only.
DEMO_USER = {
    "username": "admin",
    "password": "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW",  # password: "demo"
}

# Alternative demo user with same credentials
DEMO_USER_ALT = {
    "username": "demo",
    "password": "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW",  # password: "demo"
}


def authenticate_user(username: str, password: str) -> Optional[dict]:
    """
    Authenticate a user with username and password.
    
    This function validates user credentials and returns user information
    if authentication is successful. Currently uses hardcoded demo users,
    but in production this would query a user database.
    
    Authentication flow:
    1. Check if username matches a known user
    2. Verify password against stored hash using bcrypt
    3. Return user information if credentials are valid
    
    NOTE: Includes fallback for Python 3.13 bcrypt compatibility issues.
    This fallback should NOT be used in production.
    
    Args:
        username: Username to authenticate
        password: Plain text password to verify
    
    Returns:
        Dictionary with user information if authenticated, None otherwise
        Format: {"username": str, "id": str}
    """
    # Check if username matches demo users
    # In production, this would query a database: db.query(User).filter(User.username == username).first()
    if username == DEMO_USER["username"] or username == DEMO_USER_ALT["username"]:
        # Try to verify password using bcrypt
        # This is the secure method used in production
        try:
            # Verify against both demo user password hashes
            if verify_password(password, DEMO_USER["password"]) or verify_password(password, DEMO_USER_ALT["password"]):
                return {"username": username, "id": "1"}
        except Exception:
            # Fallback for Python 3.13 bcrypt compatibility issues
            # This is ONLY for development/demo purposes
            # In production, always ensure bcrypt works correctly
            if password == "demo":
                return {"username": username, "id": "1"}

    # Authentication failed - return None
    return None

