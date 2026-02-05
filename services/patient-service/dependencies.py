from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, Dict, Any
import structlog
import httpx

from .database import get_db
from shared.models import User, UserRole
from shared.utils.security import verify_token
from shared.utils.redis import rate_limit_check
from shared.exceptions import AuthenticationError, AuthorizationError, RateLimitError

logger = structlog.get_logger()

# Security scheme
security = HTTPBearer(auto_error=False)

# Auth service URL
AUTH_SERVICE_URL = "http://auth-service:8001"

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """Get current user from token."""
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
        
        # Get user from auth service
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{AUTH_SERVICE_URL}/api/v1/auth/me",
                headers={"Authorization": f"Bearer {credentials.credentials}"}
            )
            
            if response.status_code != 200:
                raise AuthenticationError("User not found or inactive")
            
            user_data = response.json()
            
            # Create user object
            user = User(
                id=user_data["id"],
                email=user_data["email"],
                username=user_data["username"],
                full_name=user_data["full_name"],
                phone=user_data.get("phone"),
                role=UserRole(user_data["role"]),
                is_active=user_data["is_active"],
                is_verified=user_data["is_verified"],
                two_factor_enabled=user_data.get("two_factor_enabled", False)
            )
            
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

async def rate_limiter(
    request: Request,
    limit: int = 100,
    window_seconds: int = 3600
):
    """Rate limiting dependency."""
    client_ip = request.client.host if request.client else "unknown"
    
    if not await rate_limit_check(client_ip, limit, window_seconds):
        raise RateLimitError(f"Rate limit exceeded. Maximum {limit} requests per {window_seconds} seconds.")

def require_permissions(permissions: list):
    """Decorator to require specific permissions."""
    async def permission_checker(
        current_user: User = Depends(get_current_user)
    ) -> User:
        # In a real implementation, you would check permissions against the auth service
        # For now, we'll use role-based checks
        
        user_permissions = get_role_permissions(current_user.role)
        
        if not all(perm in user_permissions for perm in permissions):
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

def require_role(roles: list):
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

def get_role_permissions(role: UserRole) -> list:
    """Get permissions for a given role."""
    permissions_map = {
        UserRole.ADMIN: [
            "patients:read", "patients:write", "patients:delete",
            "medical_records:read", "medical_records:write", "medical_records:delete"
        ],
        UserRole.DOCTOR: [
            "patients:read", "patients:write",
            "medical_records:read", "medical_records:write"
        ],
        UserRole.NURSE: [
            "patients:read", "patients:write",
            "medical_records:read", "medical_records:write"
        ],
        UserRole.PHARMACIST: [
            "patients:read",
            "medical_records:read"
        ],
        UserRole.RECEPTIONIST: [
            "patients:read", "patients:write"
        ],
        UserRole.PATIENT: [
            "own_profile:read", "own_profile:write",
            "own_medical_records:read"
        ]
    }
    
    return permissions_map.get(role, [])

async def check_patient_access(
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
    
    # Receptionist can access patient info
    if current_user.role == UserRole.RECEPTIONIST:
        return True
    
    # Patient can only access their own data
    if current_user.role == UserRole.PATIENT:
        # Check if this patient belongs to the current user
        from .models import Patient
        result = await db.execute(
            select(Patient).where(Patient.user_id == current_user.id)
        )
        patient = result.scalar_one_or_none()
        if patient and patient.id == patient_id:
            return True
    
    raise AuthorizationError("Access denied: You don't have permission to access this patient's data")

async def check_medical_record_access(
    medical_record_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> bool:
    """Check if user can access medical record."""
    # Admin can access any medical record
    if current_user.role == UserRole.ADMIN:
        return True
    
    # Get medical record
    from .models import MedicalRecord
    result = await db.execute(
        select(MedicalRecord).where(MedicalRecord.id == medical_record_id)
    )
    medical_record = result.scalar_one_or_none()
    
    if not medical_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medical record not found"
        )
    
    # Doctor who created the record can access it
    if current_user.role == UserRole.DOCTOR and medical_record.doctor_id == current_user.id:
        return True
    
    # Medical staff can access medical records
    if current_user.role in [UserRole.DOCTOR, UserRole.NURSE]:
        return True
    
    # Pharmacist can read medical records
    if current_user.role == UserRole.PHARMACIST:
        return True
    
    # Patient can access their own medical records
    if current_user.role == UserRole.PATIENT:
        # Check if this medical record belongs to the current user
        from .models import Patient
        result = await db.execute(
            select(Patient).where(Patient.user_id == current_user.id)
        )
        patient = result.scalar_one_or_none()
        if patient and patient.id == medical_record.patient_id:
            return True
    
    raise AuthorizationError("Access denied: You don't have permission to access this medical record")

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

# Patient-specific access control
async def require_patient_access(
    patient_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> bool:
    """Require patient access permission."""
    await check_patient_access(patient_id, current_user, db)
    return True

# Medical record-specific access control
async def require_medical_record_access(
    medical_record_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> bool:
    """Require medical record access permission."""
    await check_medical_record_access(medical_record_id, current_user, db)
    return True

# Data access validation
async def validate_patient_data_access(
    patient_data: dict,
    current_user: User = Depends(get_current_user)
) -> dict:
    """Validate and filter patient data based on user role."""
    if current_user.role == UserRole.ADMIN:
        return patient_data
    
    # Filter sensitive data for non-admin users
    filtered_data = patient_data.copy()
    
    if current_user.role == UserRole.PATIENT:
        # Patients can see their own basic info but not internal notes
        sensitive_fields = ['internal_notes', 'admin_notes']
        for field in sensitive_fields:
            filtered_data.pop(field, None)
    
    return filtered_data

async def validate_medical_record_data_access(
    medical_record_data: dict,
    current_user: User = Depends(get_current_user)
) -> dict:
    """Validate and filter medical record data based on user role."""
    if current_user.role == UserRole.ADMIN:
        return medical_record_data
    
    filtered_data = medical_record_data.copy()
    
    if current_user.role == UserRole.PATIENT:
        # Patients can see their medical records but not confidential notes
        if filtered_data.get('is_confidential'):
            raise AuthorizationError("Access denied: This medical record is confidential")
        
        # Filter internal medical staff notes
        sensitive_fields = ['internal_notes', 'staff_notes']
        for field in sensitive_fields:
            filtered_data.pop(field, None)
    
    return filtered_data
