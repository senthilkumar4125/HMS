from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, and_
from typing import Tuple, List, Optional, Dict, Any
import structlog

from ..models import User, UserRole
from ..schemas import UserCreate, UserUpdate, UserResponse, Permission
from shared.utils.security import get_password_hash
from shared.exceptions import (
    NotFoundError, ValidationError, DuplicateEmailError,
    ConflictError
)

logger = structlog.get_logger()

class UserService:
    """User service for user management operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_user(self, user_data: UserCreate) -> UserResponse:
        """Create a new user."""
        # Check if email already exists
        existing_user = await self._get_user_by_email(user_data.email)
        if existing_user:
            raise DuplicateEmailError(user_data.email)
        
        # Check if username already exists
        existing_username = await self._get_user_by_username(user_data.username)
        if existing_username:
            raise ValidationError(f"Username {user_data.username} already exists")
        
        # Create user
        user = User(
            email=user_data.email,
            username=user_data.username,
            password_hash=get_password_hash(user_data.password),
            full_name=user_data.full_name,
            phone=user_data.phone,
            role=user_data.role,
            is_active=True,
            is_verified=False
        )
        
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        
        logger.info("User created", user_id=user.id, email=user.email, role=user.role.value)
        
        return UserResponse.from_orm(user)
    
    async def get_user_by_id(self, user_id: int) -> Optional[UserResponse]:
        """Get user by ID."""
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            return None
        
        return UserResponse.from_orm(user)
    
    async def get_user_by_email(self, email: str) -> Optional[UserResponse]:
        """Get user by email."""
        user = await self._get_user_by_email(email)
        
        if not user:
            return None
        
        return UserResponse.from_orm(user)
    
    async def _get_user_by_email(self, email: str) -> Optional[User]:
        """Internal method to get user by email."""
        result = await self.db.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()
    
    async def _get_user_by_username(self, username: str) -> Optional[User]:
        """Internal method to get user by username."""
        result = await self.db.execute(
            select(User).where(User.username == username)
        )
        return result.scalar_one_or_none()
    
    async def list_users(
        self,
        page: int = 1,
        size: int = 20,
        search: Optional[str] = None,
        role: Optional[UserRole] = None,
        is_active: Optional[bool] = None
    ) -> Tuple[List[UserResponse], int]:
        """List users with pagination and filtering."""
        # Build query
        query = select(User)
        count_query = select(func.count(User.id))
        
        # Apply filters
        conditions = []
        
        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    User.email.ilike(search_term),
                    User.username.ilike(search_term),
                    User.full_name.ilike(search_term)
                )
            )
        
        if role:
            conditions.append(User.role == role)
        
        if is_active is not None:
            conditions.append(User.is_active == is_active)
        
        if conditions:
            query = query.where(and_(*conditions))
            count_query = count_query.where(and_(*conditions))
        
        # Get total count
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()
        
        # Apply pagination and ordering
        offset = (page - 1) * size
        query = query.order_by(User.created_at.desc()).offset(offset).limit(size)
        
        # Execute query
        result = await self.db.execute(query)
        users = result.scalars().all()
        
        user_responses = [UserResponse.from_orm(user) for user in users]
        
        return user_responses, total
    
    async def update_user(
        self,
        user_id: int,
        user_data: UserUpdate
    ) -> UserResponse:
        """Update user."""
        # Get user
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise NotFoundError(f"User with ID {user_id} not found")
        
        # Update fields
        update_data = user_data.dict(exclude_unset=True)
        
        for field, value in update_data.items():
            if hasattr(user, field):
                setattr(user, field, value)
        
        await self.db.commit()
        await self.db.refresh(user)
        
        logger.info("User updated", user_id=user_id, updated_fields=list(update_data.keys()))
        
        return UserResponse.from_orm(user)
    
    async def delete_user(self, user_id: int) -> None:
        """Delete user (soft delete by deactivating)."""
        # Get user
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise NotFoundError(f"User with ID {user_id} not found")
        
        # Soft delete (deactivate)
        user.is_active = False
        await self.db.commit()
        
        logger.info("User deleted (soft)", user_id=user_id)
    
    async def update_user_role(self, user_id: int, new_role: UserRole) -> UserResponse:
        """Update user role."""
        # Get user
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise NotFoundError(f"User with ID {user_id} not found")
        
        # Update role
        old_role = user.role
        user.role = new_role
        await self.db.commit()
        await self.db.refresh(user)
        
        logger.info(
            "User role updated",
            user_id=user_id,
            old_role=old_role.value,
            new_role=new_role.value
        )
        
        return UserResponse.from_orm(user)
    
    async def activate_user(self, user_id: int) -> None:
        """Activate user account."""
        # Get user
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise NotFoundError(f"User with ID {user_id} not found")
        
        if user.is_active:
            raise ValidationError("User is already active")
        
        user.is_active = True
        await self.db.commit()
        
        logger.info("User activated", user_id=user_id)
    
    async def deactivate_user(self, user_id: int) -> None:
        """Deactivate user account."""
        # Get user
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise NotFoundError(f"User with ID {user_id} not found")
        
        if not user.is_active:
            raise ValidationError("User is already inactive")
        
        user.is_active = False
        await self.db.commit()
        
        logger.info("User deactivated", user_id=user_id)
    
    async def get_user_permissions(self, user_id: int) -> List[Permission]:
        """Get user permissions based on role."""
        # Get user
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise NotFoundError(f"User with ID {user_id} not found")
        
        # Get permissions based on role
        from ..dependencies import RBAC
        permissions_list = RBAC.get_permissions(user.role)
        
        # Group permissions by resource
        permissions_dict = {}
        for permission in permissions_list:
            resource, action = permission.split(":", 1)
            if resource not in permissions_dict:
                permissions_dict[resource] = []
            permissions_dict[resource].append(action)
        
        # Convert to Permission objects
        permissions = [
            Permission(resource=resource, actions=actions)
            for resource, actions in permissions_dict.items()
        ]
        
        return permissions
    
    async def verify_user(self, user_id: int) -> None:
        """Verify user account."""
        # Get user
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise NotFoundError(f"User with ID {user_id} not found")
        
        if user.is_verified:
            raise ValidationError("User is already verified")
        
        user.is_verified = True
        await self.db.commit()
        
        logger.info("User verified", user_id=user_id)
    
    async def get_user_stats(self) -> Dict[str, Any]:
        """Get user statistics."""
        # Total users
        total_result = await self.db.execute(select(func.count(User.id)))
        total_users = total_result.scalar()
        
        # Active users
        active_result = await self.db.execute(
            select(func.count(User.id)).where(User.is_active == True)
        )
        active_users = active_result.scalar()
        
        # Users by role
        role_stats = {}
        for role in UserRole:
            role_result = await self.db.execute(
                select(func.count(User.id)).where(User.role == role)
            )
            role_stats[role.value] = role_result.scalar()
        
        # Verified users
        verified_result = await self.db.execute(
            select(func.count(User.id)).where(User.is_verified == True)
        )
        verified_users = verified_result.scalar()
        
        # Users with 2FA
        two_fa_result = await self.db.execute(
            select(func.count(User.id)).where(User.two_factor_enabled == True)
        )
        two_fa_users = two_fa_result.scalar()
        
        return {
            "total_users": total_users,
            "active_users": active_users,
            "verified_users": verified_users,
            "two_fa_users": two_fa_users,
            "users_by_role": role_stats
        }
