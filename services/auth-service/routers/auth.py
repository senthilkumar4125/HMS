from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta
import structlog

from ..database import get_db
from ..models import User
from ..schemas import (
    LoginRequest, LoginResponse, RefreshTokenRequest, TokenResponse,
    PasswordChangeRequest, PasswordResetRequest, PasswordResetConfirm,
    TwoFactorSetupResponse, TwoFactorVerifyRequest, TwoFactorEnableRequest,
    TwoFactorDisableRequest
)
from ..dependencies import get_current_user, get_current_active_user, rate_limiter
from ..services.auth_service import AuthService
from ..services.two_factor_service import TwoFactorService
from ..services.email_service import EmailService
from shared.utils.security import verify_password, get_password_hash
from shared.utils.redis import cache_user_session, invalidate_user_session
from shared.exceptions import AuthenticationError, ValidationError, BusinessLogicError

logger = structlog.get_logger()
router = APIRouter()
security = HTTPBearer()

@router.post("/login", response_model=LoginResponse)
async def login(
    login_data: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """Authenticate user and return tokens."""
    try:
        # Rate limiting
        await rate_limiter(request, limit=5, window_seconds=300)  # 5 attempts per 5 minutes
        
        # Authenticate user
        auth_service = AuthService(db)
        user, tokens = await auth_service.authenticate(
            email=login_data.email,
            password=login_data.password,
            remember_me=login_data.remember_me,
            request=request
        )
        
        # Cache user session
        await cache_user_session(
            user_id=user.id,
            session_data={
                "user_id": user.id,
                "email": user.email,
                "role": user.role.value,
                "last_login": datetime.utcnow().isoformat(),
                "ip_address": request.client.host if request.client else None,
                "user_agent": request.headers.get("user-agent")
            },
            expire_hours=24 if login_data.remember_me else 1
        )
        
        logger.info(
            "User logged in successfully",
            user_id=user.id,
            email=user.email,
            ip_address=request.client.host if request.client else None
        )
        
        return LoginResponse(
            access_token=tokens["access_token"],
            refresh_token=tokens["refresh_token"],
            expires_in=tokens["expires_in"],
            user=user
        )
        
    except AuthenticationError as e:
        logger.warning(
            "Login failed",
            email=login_data.email,
            ip_address=request.client.host if request.client else None,
            error=str(e)
        )
        raise
    except Exception as e:
        logger.error("Login error", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication failed"
        )

@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    refresh_data: RefreshTokenRequest,
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """Refresh access token using refresh token."""
    try:
        auth_service = AuthService(db)
        tokens = await auth_service.refresh_access_token(
            refresh_token=refresh_data.refresh_token,
            request=request
        )
        
        logger.info(
            "Token refreshed successfully",
            ip_address=request.client.host if request.client else None
        )
        
        return TokenResponse(
            access_token=tokens["access_token"],
            expires_in=tokens["expires_in"]
        )
        
    except AuthenticationError as e:
        logger.warning(
            "Token refresh failed",
            ip_address=request.client.host if request.client else None,
            error=str(e)
        )
        raise
    except Exception as e:
        logger.error("Token refresh error", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Token refresh failed"
        )

@router.post("/logout")
async def logout(
    current_user: User = Depends(get_current_user),
    request: Request = None
):
    """Logout user and invalidate session."""
    try:
        # Invalidate user session
        await invalidate_user_session(current_user.id)
        
        # Clear refresh token in database
        current_user.refresh_token = None
        # Note: In a real implementation, you'd save this to the database
        
        logger.info(
            "User logged out successfully",
            user_id=current_user.id,
            ip_address=request.client.host if request.client else None
        )
        
        return {"message": "Logged out successfully"}
        
    except Exception as e:
        logger.error("Logout error", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Logout failed"
        )

@router.post("/change-password")
async def change_password(
    password_data: PasswordChangeRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Change user password."""
    try:
        # Verify current password
        if not verify_password(password_data.current_password, current_user.password_hash):
            raise AuthenticationError("Current password is incorrect")
        
        # Update password
        current_user.password_hash = get_password_hash(password_data.new_password)
        await db.commit()
        
        # Invalidate all sessions for this user
        await invalidate_user_session(current_user.id)
        
        logger.info(
            "Password changed successfully",
            user_id=current_user.id
        )
        
        return {"message": "Password changed successfully"}
        
    except AuthenticationError:
        raise
    except Exception as e:
        logger.error("Password change error", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Password change failed"
        )

@router.post("/forgot-password")
async def forgot_password(
    reset_data: PasswordResetRequest,
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """Send password reset email."""
    try:
        # Rate limiting
        await rate_limiter(request, limit=3, window_seconds=3600)  # 3 attempts per hour
        
        # Find user
        result = await db.execute(
            select(User).where(User.email == reset_data.email)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            # Don't reveal that user doesn't exist
            return {"message": "If the email exists, a reset link has been sent"}
        
        # Generate reset token
        auth_service = AuthService(db)
        reset_token = await auth_service.generate_password_reset_token(user.email)
        
        # Send email
        email_service = EmailService()
        await email_service.send_password_reset_email(
            email=user.email,
            reset_token=reset_token,
            user_name=user.full_name
        )
        
        logger.info(
            "Password reset email sent",
            user_id=user.id,
            email=user.email
        )
        
        return {"message": "If the email exists, a reset link has been sent"}
        
    except Exception as e:
        logger.error("Password reset request error", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Password reset request failed"
        )

@router.post("/reset-password")
async def reset_password(
    reset_data: PasswordResetConfirm,
    db: AsyncSession = Depends(get_db)
):
    """Reset password using reset token."""
    try:
        auth_service = AuthService(db)
        await auth_service.reset_password(
            token=reset_data.token,
            new_password=reset_data.new_password
        )
        
        logger.info("Password reset completed successfully")
        
        return {"message": "Password reset successfully"}
        
    except AuthenticationError as e:
        logger.warning("Password reset failed", error=str(e))
        raise
    except Exception as e:
        logger.error("Password reset error", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Password reset failed"
        )

@router.post("/2fa/setup", response_model=TwoFactorSetupResponse)
async def setup_two_factor(
    current_user: User = Depends(get_current_active_user)
):
    """Setup two-factor authentication."""
    try:
        if current_user.two_factor_enabled:
            raise BusinessLogicError("Two-factor authentication is already enabled")
        
        two_factor_service = TwoFactorService()
        setup_data = await two_factor_service.setup_two_factor(current_user.id)
        
        return TwoFactorSetupResponse(**setup_data)
        
    except BusinessLogicError:
        raise
    except Exception as e:
        logger.error("2FA setup error", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Two-factor setup failed"
        )

@router.post("/2fa/verify")
async def verify_two_factor_setup(
    verify_data: TwoFactorVerifyRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Verify two-factor authentication setup."""
    try:
        two_factor_service = TwoFactorService()
        await two_factor_service.verify_two_factor_setup(
            user_id=current_user.id,
            token=verify_data.token
        )
        
        # Enable 2FA for user
        current_user.two_factor_enabled = True
        await db.commit()
        
        logger.info(
            "2FA setup verified and enabled",
            user_id=current_user.id
        )
        
        return {"message": "Two-factor authentication enabled successfully"}
        
    except AuthenticationError as e:
        logger.warning("2FA verification failed", user_id=current_user.id, error=str(e))
        raise
    except Exception as e:
        logger.error("2FA verification error", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Two-factor verification failed"
        )

@router.post("/2fa/enable")
async def enable_two_factor(
    enable_data: TwoFactorEnableRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Enable two-factor authentication with verification token."""
    try:
        two_factor_service = TwoFactorService()
        await two_factor_service.enable_two_factor(
            user_id=current_user.id,
            token=enable_data.token
        )
        
        current_user.two_factor_enabled = True
        await db.commit()
        
        logger.info(
            "2FA enabled",
            user_id=current_user.id
        )
        
        return {"message": "Two-factor authentication enabled"}
        
    except AuthenticationError as e:
        logger.warning("2FA enable failed", user_id=current_user.id, error=str(e))
        raise
    except Exception as e:
        logger.error("2FA enable error", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Two-factor enable failed"
        )

@router.post("/2fa/disable")
async def disable_two_factor(
    disable_data: TwoFactorDisableRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Disable two-factor authentication."""
    try:
        # Verify password
        if not verify_password(disable_data.password, current_user.password_hash):
            raise AuthenticationError("Password is incorrect")
        
        # Disable 2FA
        current_user.two_factor_enabled = False
        current_user.two_factor_secret = None
        await db.commit()
        
        logger.info(
            "2FA disabled",
            user_id=current_user.id
        )
        
        return {"message": "Two-factor authentication disabled"}
        
    except AuthenticationError:
        raise
    except Exception as e:
        logger.error("2FA disable error", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Two-factor disable failed"
        )

@router.get("/me")
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """Get current user information."""
    return {
        "id": current_user.id,
        "email": current_user.email,
        "username": current_user.username,
        "full_name": current_user.full_name,
        "phone": current_user.phone,
        "role": current_user.role.value,
        "is_active": current_user.is_active,
        "is_verified": current_user.is_verified,
        "two_factor_enabled": current_user.two_factor_enabled,
        "last_login": current_user.last_login,
        "created_at": current_user.created_at,
        "updated_at": current_user.updated_at
    }
