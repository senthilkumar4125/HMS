from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from typing import List, Optional
import structlog

from ..database import get_db
from ..models import User, UserRole
from ..schemas import (
    UserCreate, UserResponse, UserUpdate, UserListResponse,
    RoleUpdateRequest, UserPermissionsResponse, Permission,
    ActivityLogResponse, ActivityLogListResponse
)
from ..dependencies import (
    get_current_user, require_permissions, require_role,
    get_user_context, rate_limiter
)
from ..services.user_service import UserService
from ..services.activity_service import ActivityService
from shared.utils.security import get_password_hash
from shared.exceptions import (
    ValidationError, NotFoundError, ConflictError,
    DuplicateEmailError, AuthorizationError
)

logger = structlog.get_logger()
router = APIRouter()

@router.get("/", response_model=UserListResponse)
async def list_users(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    role: Optional[UserRole] = Query(None),
    is_active: Optional[bool] = Query(None),
    current_user: User = Depends(require_permissions(["users:read"])),
    db: AsyncSession = Depends(get_db)
):
    """List users with pagination and filtering."""
    try:
        user_service = UserService(db)
        users, total = await user_service.list_users(
            page=page,
            size=size,
            search=search,
            role=role,
            is_active=is_active
        )
        
        return UserListResponse(
            users=users,
            total=total,
            page=page,
            size=size
        )
        
    except Exception as e:
        logger.error("Failed to list users", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve users"
        )

@router.post("/", response_model=UserResponse)
async def create_user(
    user_data: UserCreate,
    current_user: User = Depends(require_permissions(["users:write"])),
    db: AsyncSession = Depends(get_db)
):
    """Create a new user."""
    try:
        user_service = UserService(db)
        user = await user_service.create_user(user_data)
        
        # Log activity
        activity_service = ActivityService(db)
        await activity_service.log_activity(
            user_id=current_user.id,
            action="user_created",
            resource="user",
            details={
                "created_user_id": user.id,
                "created_user_email": user.email,
                "created_user_role": user.role.value
            }
        )
        
        logger.info(
            "User created successfully",
            created_user_id=user.id,
            created_by=current_user.id
        )
        
        return user
        
    except DuplicateEmailError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except Exception as e:
        logger.error("Failed to create user", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create user"
        )

@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user by ID."""
    try:
        # Check permissions
        if current_user.role != UserRole.ADMIN and current_user.id != user_id:
            if not require_permissions(["users:read"]):
                raise AuthorizationError("Access denied")
        
        user_service = UserService(db)
        user = await user_service.get_user_by_id(user_id)
        
        if not user:
            raise NotFoundError(f"User with ID {user_id} not found")
        
        return user
        
    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except AuthorizationError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except Exception as e:
        logger.error("Failed to get user", user_id=user_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve user"
        )

@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    user_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update user."""
    try:
        # Check permissions
        if current_user.role != UserRole.ADMIN and current_user.id != user_id:
            if not require_permissions(["users:write"]):
                raise AuthorizationError("Access denied")
        
        user_service = UserService(db)
        user = await user_service.update_user(user_id, user_data)
        
        # Log activity
        activity_service = ActivityService(db)
        await activity_service.log_activity(
            user_id=current_user.id,
            action="user_updated",
            resource="user",
            details={
                "updated_user_id": user_id,
                "updated_fields": user_data.dict(exclude_unset=True)
            }
        )
        
        logger.info(
            "User updated successfully",
            updated_user_id=user_id,
            updated_by=current_user.id
        )
        
        return user
        
    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except AuthorizationError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except Exception as e:
        logger.error("Failed to update user", user_id=user_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update user"
        )

@router.delete("/{user_id}")
async def delete_user(
    user_id: int,
    current_user: User = Depends(require_permissions(["users:delete"])),
    db: AsyncSession = Depends(get_db)
):
    """Delete user (soft delete)."""
    try:
        if user_id == current_user.id:
            raise ValidationError("Cannot delete your own account")
        
        user_service = UserService(db)
        await user_service.delete_user(user_id)
        
        # Log activity
        activity_service = ActivityService(db)
        await activity_service.log_activity(
            user_id=current_user.id,
            action="user_deleted",
            resource="user",
            details={"deleted_user_id": user_id}
        )
        
        logger.info(
            "User deleted successfully",
            deleted_user_id=user_id,
            deleted_by=current_user.id
        )
        
        return {"message": "User deleted successfully"}
        
    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error("Failed to delete user", user_id=user_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete user"
        )

@router.put("/{user_id}/role")
async def update_user_role(
    user_id: int,
    role_data: RoleUpdateRequest,
    current_user: User = Depends(require_role([UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db)
):
    """Update user role."""
    try:
        if user_id == current_user.id:
            raise ValidationError("Cannot change your own role")
        
        user_service = UserService(db)
        user = await user_service.update_user_role(user_id, role_data.role)
        
        # Log activity
        activity_service = ActivityService(db)
        await activity_service.log_activity(
            user_id=current_user.id,
            action="user_role_updated",
            resource="user",
            details={
                "updated_user_id": user_id,
                "new_role": role_data.role.value
            }
        )
        
        logger.info(
            "User role updated successfully",
            updated_user_id=user_id,
            new_role=role_data.role.value,
            updated_by=current_user.id
        )
        
        return {"message": "User role updated successfully"}
        
    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error("Failed to update user role", user_id=user_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update user role"
        )

@router.post("/{user_id}/activate")
async def activate_user(
    user_id: int,
    current_user: User = Depends(require_permissions(["users:write"])),
    db: AsyncSession = Depends(get_db)
):
    """Activate user account."""
    try:
        user_service = UserService(db)
        await user_service.activate_user(user_id)
        
        # Log activity
        activity_service = ActivityService(db)
        await activity_service.log_activity(
            user_id=current_user.id,
            action="user_activated",
            resource="user",
            details={"activated_user_id": user_id}
        )
        
        logger.info(
            "User activated successfully",
            activated_user_id=user_id,
            activated_by=current_user.id
        )
        
        return {"message": "User activated successfully"}
        
    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error("Failed to activate user", user_id=user_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to activate user"
        )

@router.post("/{user_id}/deactivate")
async def deactivate_user(
    user_id: int,
    current_user: User = Depends(require_permissions(["users:write"])),
    db: AsyncSession = Depends(get_db)
):
    """Deactivate user account."""
    try:
        if user_id == current_user.id:
            raise ValidationError("Cannot deactivate your own account")
        
        user_service = UserService(db)
        await user_service.deactivate_user(user_id)
        
        # Log activity
        activity_service = ActivityService(db)
        await activity_service.log_activity(
            user_id=current_user.id,
            action="user_deactivated",
            resource="user",
            details={"deactivated_user_id": user_id}
        )
        
        logger.info(
            "User deactivated successfully",
            deactivated_user_id=user_id,
            deactivated_by=current_user.id
        )
        
        return {"message": "User deactivated successfully"}
        
    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error("Failed to deactivate user", user_id=user_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to deactivate user"
        )

@router.get("/{user_id}/permissions", response_model=UserPermissionsResponse)
async def get_user_permissions(
    user_id: int,
    current_user: User = Depends(require_permissions(["users:read"])),
    db: AsyncSession = Depends(get_db)
):
    """Get user permissions."""
    try:
        user_service = UserService(db)
        permissions = await user_service.get_user_permissions(user_id)
        
        return UserPermissionsResponse(
            user_id=user_id,
            permissions=permissions
        )
        
    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error("Failed to get user permissions", user_id=user_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve user permissions"
        )

@router.get("/{user_id}/activity", response_model=ActivityLogListResponse)
async def get_user_activity(
    user_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_permissions(["users:read"])),
    db: AsyncSession = Depends(get_db)
):
    """Get user activity logs."""
    try:
        activity_service = ActivityService(db)
        logs, total = await activity_service.get_user_activity(
            user_id=user_id,
            page=page,
            size=size
        )
        
        return ActivityLogListResponse(
            logs=logs,
            total=total,
            page=page,
            size=size
        )
        
    except Exception as e:
        logger.error("Failed to get user activity", user_id=user_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve user activity"
        )
