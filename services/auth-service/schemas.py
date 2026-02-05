from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum

class UserRole(str, Enum):
    ADMIN = "admin"
    DOCTOR = "doctor"
    NURSE = "nurse"
    PHARMACIST = "pharmacist"
    RECEPTIONIST = "receptionist"
    PATIENT = "patient"

# Base schemas
class BaseSchema(BaseModel):
    class Config:
        from_attributes = True

# User schemas
class UserBase(BaseSchema):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    full_name: str = Field(..., min_length=1, max_length=255)
    phone: Optional[str] = Field(None, max_length=20)
    role: UserRole

class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=128)
    
    @validator('password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.islower() for c in v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one digit')
        return v
    
    @validator('username')
    def validate_username(cls, v):
        if not v.isalnum() and '_' not in v:
            raise ValueError('Username must contain only alphanumeric characters and underscores')
        return v

class UserUpdate(BaseSchema):
    full_name: Optional[str] = Field(None, min_length=1, max_length=255)
    phone: Optional[str] = Field(None, max_length=20)
    is_active: Optional[bool] = None

class UserResponse(UserBase):
    id: int
    is_active: bool
    is_verified: bool
    last_login: Optional[datetime]
    two_factor_enabled: bool
    created_at: datetime
    updated_at: datetime

class UserListResponse(BaseSchema):
    users: List[UserResponse]
    total: int
    page: int
    size: int

# Authentication schemas
class LoginRequest(BaseSchema):
    email: EmailStr
    password: str
    remember_me: bool = False

class LoginResponse(BaseSchema):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse

class RefreshTokenRequest(BaseSchema):
    refresh_token: str

class TokenResponse(BaseSchema):
    access_token: str
    token_type: str = "bearer"
    expires_in: int

class PasswordChangeRequest(BaseSchema):
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=128)
    
    @validator('new_password')
    def validate_new_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.islower() for c in v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one digit')
        return v

class PasswordResetRequest(BaseSchema):
    email: EmailStr

class PasswordResetConfirm(BaseSchema):
    token: str
    new_password: str = Field(..., min_length=8, max_length=128)
    
    @validator('new_password')
    def validate_new_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.islower() for c in v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one digit')
        return v

# Two-factor authentication schemas
class TwoFactorSetupResponse(BaseSchema):
    secret: str
    qr_code_url: str
    backup_codes: List[str]

class TwoFactorVerifyRequest(BaseSchema):
    token: str

class TwoFactorEnableRequest(BaseSchema):
    token: str

class TwoFactorDisableRequest(BaseSchema):
    password: str

# API Key schemas
class ApiKeyCreate(BaseSchema):
    name: str = Field(..., min_length=1, max_length=100)
    permissions: List[str] = Field(default=["read"])

class ApiKeyResponse(BaseSchema):
    id: int
    name: str
    api_key: str
    permissions: List[str]
    created_at: datetime
    last_used: Optional[datetime]
    is_active: bool

class ApiKeyListResponse(BaseSchema):
    api_keys: List[ApiKeyResponse]
    total: int

# Session management schemas
class SessionResponse(BaseSchema):
    session_id: str
    created_at: datetime
    last_accessed: datetime
    ip_address: str
    user_agent: str
    is_active: bool

class SessionListResponse(BaseSchema):
    sessions: List[SessionResponse]
    total: int

# Role management schemas
class RoleUpdateRequest(BaseSchema):
    role: UserRole

# Permission schemas
class Permission(BaseSchema):
    resource: str
    actions: List[str]

class UserPermissionsResponse(BaseSchema):
    user_id: int
    permissions: List[Permission]

# Activity logging schemas
class ActivityLogResponse(BaseSchema):
    id: int
    user_id: int
    action: str
    resource: str
    details: dict
    ip_address: str
    user_agent: str
    timestamp: datetime

class ActivityLogListResponse(BaseSchema):
    logs: List[ActivityLogResponse]
    total: int
    page: int
    size: int
