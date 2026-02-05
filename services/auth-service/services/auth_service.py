from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta
from typing import Tuple, Dict, Any, Optional
import structlog
import secrets

from ..models import User
from ..schemas import UserResponse
from shared.utils.security import (
    verify_password, create_access_token, create_refresh_token,
    verify_token, generate_password_reset_token, verify_password_reset_token,
    get_password_hash
)
from shared.utils.redis import cache_user_session, invalidate_user_session
from shared.exceptions import AuthenticationError, ValidationError, NotFoundError

logger = structlog.get_logger()

class AuthService:
    """Authentication service for user authentication and token management."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def authenticate(
        self,
        email: str,
        password: str,
        remember_me: bool = False,
        request: Any = None
    ) -> Tuple[UserResponse, Dict[str, Any]]:
        """Authenticate user and return tokens."""
        # Find user by email
        result = await self.db.execute(
            select(User).where(User.email == email)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise AuthenticationError("Invalid email or password")
        
        if not user.is_active:
            raise AuthenticationError("Account is inactive")
        
        # Verify password
        if not verify_password(password, user.password_hash):
            raise AuthenticationError("Invalid email or password")
        
        # Check two-factor authentication
        if user.two_factor_enabled:
            # In a real implementation, you'd require 2FA verification here
            pass
        
        # Update last login
        user.last_login = datetime.utcnow()
        await self.db.commit()
        
        # Generate tokens
        tokens = await self._generate_tokens(user, remember_me)
        
        # Store refresh token
        user.refresh_token = tokens["refresh_token"]
        await self.db.commit()
        
        return UserResponse.from_orm(user), tokens
    
    async def _generate_tokens(self, user: User, remember_me: bool = False) -> Dict[str, Any]:
        """Generate access and refresh tokens."""
        # Token payload
        access_payload = {
            "sub": str(user.id),
            "email": user.email,
            "role": user.role.value,
            "username": user.username
        }
        
        refresh_payload = {
            "sub": str(user.id),
            "type": "refresh"
        }
        
        # Token expiration
        access_expires = timedelta(minutes=30)
        refresh_expires = timedelta(days=7 if remember_me else 1)
        
        # Generate tokens
        access_token = create_access_token(access_payload, access_expires)
        refresh_token = create_refresh_token(refresh_payload, refresh_expires)
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "expires_in": int(access_expires.total_seconds()),
            "token_type": "bearer"
        }
    
    async def refresh_access_token(
        self,
        refresh_token: str,
        request: Any = None
    ) -> Dict[str, Any]:
        """Refresh access token using refresh token."""
        # Verify refresh token
        payload = verify_token(refresh_token, "refresh")
        if not payload:
            raise AuthenticationError("Invalid or expired refresh token")
        
        user_id = payload.get("sub")
        if not user_id:
            raise AuthenticationError("Invalid refresh token")
        
        # Find user
        result = await self.db.execute(
            select(User).where(User.id == int(user_id))
        )
        user = result.scalar_one_or_none()
        
        if not user or not user.is_active:
            raise AuthenticationError("User not found or inactive")
        
        # Check if refresh token matches
        if user.refresh_token != refresh_token:
            raise AuthenticationError("Invalid refresh token")
        
        # Generate new tokens
        tokens = await self._generate_tokens(user)
        
        # Update refresh token
        user.refresh_token = tokens["refresh_token"]
        await self.db.commit()
        
        return tokens
    
    async def generate_password_reset_token(self, email: str) -> str:
        """Generate password reset token."""
        # Find user
        result = await self.db.execute(
            select(User).where(User.email == email)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            # Don't reveal that user doesn't exist
            return None
        
        # Generate reset token
        reset_token = generate_password_reset_token(email)
        
        # Store reset token in cache (with expiration)
        await cache_user_session(
            user_id=f"reset_token:{email}",
            session_data={"token": reset_token},
            expire_hours=1
        )
        
        return reset_token
    
    async def reset_password(self, token: str, new_password: str) -> None:
        """Reset password using reset token."""
        # Verify token
        email = verify_password_reset_token(token)
        if not email:
            raise AuthenticationError("Invalid or expired reset token")
        
        # Find user
        result = await self.db.execute(
            select(User).where(User.email == email)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise NotFoundError("User not found")
        
        # Update password
        user.password_hash = get_password_hash(new_password)
        await self.db.commit()
        
        # Invalidate all sessions for this user
        await invalidate_user_session(user.id)
        
        # Clear reset token from cache
        await invalidate_user_session(f"reset_token:{email}")
        
        logger.info("Password reset completed", user_id=user.id, email=email)
    
    async def change_password(
        self,
        user_id: int,
        current_password: str,
        new_password: str
    ) -> None:
        """Change user password."""
        # Find user
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise NotFoundError("User not found")
        
        # Verify current password
        if not verify_password(current_password, user.password_hash):
            raise AuthenticationError("Current password is incorrect")
        
        # Update password
        user.password_hash = get_password_hash(new_password)
        await self.db.commit()
        
        # Invalidate all sessions for this user
        await invalidate_user_session(user.id)
        
        logger.info("Password changed", user_id=user_id)
    
    async def validate_token(self, token: str) -> Optional[User]:
        """Validate access token and return user."""
        payload = verify_token(token, "access")
        if not payload:
            return None
        
        user_id = payload.get("sub")
        if not user_id:
            return None
        
        # Find user
        result = await self.db.execute(
            select(User).where(User.id == int(user_id))
        )
        user = result.scalar_one_or_none()
        
        if not user or not user.is_active:
            return None
        
        return user
    
    async def logout(self, user_id: int) -> None:
        """Logout user and invalidate sessions."""
        # Find user
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if user:
            # Clear refresh token
            user.refresh_token = None
            await self.db.commit()
        
        # Invalidate user session
        await invalidate_user_session(user_id)
        
        logger.info("User logged out", user_id=user_id)
    
    async def logout_all_sessions(self, user_id: int) -> None:
        """Logout user from all sessions."""
        # Find user
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if user:
            # Clear refresh token
            user.refresh_token = None
            await self.db.commit()
        
        # Invalidate all sessions for this user
        await invalidate_user_session(user_id)
        
        logger.info("User logged out from all sessions", user_id=user_id)
