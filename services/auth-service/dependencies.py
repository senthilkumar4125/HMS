from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, List, Dict, Any
import structlog

from .database import get_db
from .models import User, UserRole
from shared.utils.security import verify_token
from shared.utils.redis import rate_limit_check, get_user_session
from shared.exceptions import AuthenticationError, AuthorizationError, RateLimitError

logger = structlog.get_logger()

# Security scheme
security = HTTPBearer(auto_error=False)

# Role-based access control
class RBAC:
    """Role-Based Access Control helper class."""
    
    ROLE_PERMISSIONS = {
        UserRole.ADMIN: [
            "users:read", "users:write", "users:delete",
            "appointments:read", "appointments:write", "appointments:delete",
            "patients:read", "patients:write", "patients:delete",
            "doctors:read", "doctors:write", "doctors:delete",
            "billing:read", "billing:write", "billing:delete",
            "inventory:read", "inventory:write", "inventory:delete",
            "lab:read", "lab:write", "lab:delete",
            "admission:read", "admission:write", "admission:delete",
            "system:admin", "reports:read", "analytics:read"
        ],
        UserRole.DOCTOR: [
            "patients:read", "patients:write",
            "appointments:read", "appointments:write",
            "medical_records:read", "medical_records:write",
            "prescriptions:read", "prescriptions:write",
            "lab:read", "lab:write",
            "billing:read"
        ],
        UserRole.NURSE: [
            "patients:read", "patients:write",
            "appointments:read", "appointments:write",
            "vital_signs:read", "vital_signs:write",
            "medication_administration:read", "medication_administration:write",
            "lab:read", "billing:read"
        ],
        UserRole.PHARMACIST: [
            "inventory:read", "inventory:write",
            "prescriptions:read", "prescriptions:write",
            "medications:read", "medications:write",
            "billing:read"
        ],
        UserRole.RECEPTIONIST: [
            "patients:read", "patients:write",
            "appointments:read", "appointments:write",
            "billing:read", "billing:write",
            "doctors:read"
        ],
        UserRole.PATIENT: [
            "own_profile:read", "own_profile:write",
            "own_appointments:read", "own_appointments:write",
            "own_medical_records:read",
            "own_billing:read"
        ]
    }
    
    @classmethod
    def get_permissions(cls, role: UserRole) -> List[str]:
        """Get permissions for a given role."""
        return cls.ROLE_PERMISSIONS.get(role, [])
    
    @classmethod
    def has_permission(cls, role: UserRole, permission: str) -> bool:
        """Check if role has specific permission."""
        permissions = cls.get_permissions(role)
        return permission in permissions
    
    @classmethod
    def has_any_permission(cls, role: UserRole, permissions: List[str]) -> bool:
        """Check if role has any of the specified permissions."""
        role_permissions = cls.get_permissions(role)
        return any(perm in role_permissions for perm in permissions)
    
    @classmethod
    def has_all_permissions(cls, role: UserRole, permissions: List[str]) -> bool:
        """Check if role has all of the specified permissions."""
        role_permissions = cls.get_permissions(role)
        return all(perm in role_permissions for perm in permissions)

async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> Optional[User]:
    """Get current user from token (optional)."""
    if not credentials:
        return None
    
    try:
        # Verify token
        payload = verify_token(credentials.credentials, "access")
        if not payload:
            return None
        
        user_id = payload.get("sub")
        if not user_id:
            return None
        
        # Get user from database
        result = await db.execute(select(User).where(User.id == int(user_id)))
        user = result.scalar_one_or_none()
        
        if not user or not user.is_active:
            return None
        
        return user
        
    except Exception as e:
        logger.warning("Failed to get current user", error=str(e))
        return None

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """Get current user from token (required)."""
    if not credentials:
        raise AuthenticationError("Authentication credentials are required")
    
    try:
        # Verify token
        payload = verify_token(credentials.credentials, "access")
        if not payload:
            raise AuthenticationError("Invalid or expired token")
        
        user_id = payload.get("sub")
        if not user_id:
            raise AuthenticationError("Invalid token payload")
        
        # Get user from database
        result = await db.execute(select(User).where(User.id == int(user_id)))
        user = result.scalar_one_or_none()
        
        if not user:
            raise AuthenticationError("User not found")
        
        if not user.is_active:
            raise AuthenticationError("User account is inactive")
        
        return user
        
    except AuthenticationError:
        raise
    except Exception as e:
        logger.error("Authentication failed", error=str(e))
        raise AuthenticationError("Authentication failed")

async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """Get current active user."""
    if not current_user.is_active:
        raise AuthenticationError("User account is inactive")
    return current_user

async def get_current_verified_user(
    current_user: User = Depends(get_current_active_user)
) -> User:
    """Get current verified user."""
    if not current_user.is_verified:
        raise AuthenticationError("User account is not verified")
    return current_user

def require_permissions(permissions: List[str]):
    """Decorator to require specific permissions."""
    async def permission_checker(
        current_user: User = Depends(get_current_user)
    ) -> User:
        user_permissions = RBAC.get_permissions(current_user.role)
        
        if not RBAC.has_all_permissions(current_user.role, permissions):
            logger.warning(
                "Access denied - insufficient permissions",
                user_id=current_user.id,
                user_role=current_user.role.value,
                required_permissions=permissions,
                user_permissions=user_permissions
            )
            raise AuthorizationError(
                f"Insufficient permissions. Required: {', '.join(permissions)}"
            )
        
        return current_user
    
    return permission_checker

def require_any_permission(permissions: List[str]):
    """Decorator to require any of the specified permissions."""
    async def permission_checker(
        current_user: User = Depends(get_current_user)
    ) -> User:
        if not RBAC.has_any_permission(current_user.role, permissions):
            logger.warning(
                "Access denied - no sufficient permissions",
                user_id=current_user.id,
                user_role=current_user.role.value,
                required_permissions=permissions
            )
            raise AuthorizationError(
                f"Insufficient permissions. Required any of: {', '.join(permissions)}"
            )
        
        return current_user
    
    return permission_checker

def require_role(roles: List[UserRole]):
    """Decorator to require specific roles."""
    async def role_checker(
        current_user: User = Depends(get_current_user)
    ) -> User:
        if current_user.role not in roles:
            logger.warning(
                "Access denied - insufficient role",
                user_id=current_user.id,
                user_role=current_user.role.value,
                required_roles=[role.value for role in roles]
            )
            raise AuthorizationError(
                f"Access denied. Required role: {', '.join(role.value for role in roles)}"
            )
        
        return current_user
    
    return role_checker

def require_admin():
    """Decorator to require admin role."""
    return require_role([UserRole.ADMIN])

def require_doctor_or_nurse():
    """Decorator to require doctor or nurse role."""
    return require_role([UserRole.DOCTOR, UserRole.NURSE])

def require_medical_staff():
    """Decorator to require any medical staff role."""
    return require_role([UserRole.DOCTOR, UserRole.NURSE, UserRole.PHARMACIST])

async def rate_limiter(
    request: Request,
    limit: int = 100,
    window_seconds: int = 3600
):
    """Rate limiting dependency."""
    client_ip = request.client.host if request.client else "unknown"
    
    if not await rate_limit_check(client_ip, limit, window_seconds):
        raise RateLimitError(f"Rate limit exceeded. Maximum {limit} requests per {window_seconds} seconds.")

async def get_user_context(
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get user context for logging and auditing."""
    return {
        "user_id": current_user.id,
        "user_email": current_user.email,
        "user_role": current_user.role.value,
        "username": current_user.username
    }

# Resource ownership checker
async def check_resource_ownership(
    resource_user_id: int,
    current_user: User = Depends(get_current_user)
) -> bool:
    """Check if current user owns the resource or has admin privileges."""
    # Admin can access any resource
    if current_user.role == UserRole.ADMIN:
        return True
    
    # User can access their own resources
    if resource_user_id == current_user.id:
        return True
    
    raise AuthorizationError("Access denied: You don't have permission to access this resource")

# Patient-specific access control
async def require_patient_access(
    patient_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> bool:
    """Check if user can access patient data."""
    # Admin can access any patient
    if current_user.role == UserRole.ADMIN:
        return True
    
    # Medical staff can access any patient
    if current_user.role in [UserRole.DOCTOR, UserRole.NURSE, UserRole.PHARMACIST]:
        return True
    
    # Receptionist can access patient info for appointments and billing
    if current_user.role == UserRole.RECEPTIONIST:
        return True
    
    # Patient can only access their own data
    if current_user.role == UserRole.PATIENT:
        # Check if this patient belongs to the current user
        from shared.models import Patient
        result = await db.execute(
            select(Patient).where(Patient.user_id == current_user.id)
        )
        patient = result.scalar_one_or_none()
        if patient and patient.id == patient_id:
            return True
    
    raise AuthorizationError("Access denied: You don't have permission to access this patient's data")
