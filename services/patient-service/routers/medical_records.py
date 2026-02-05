from fastapi import APIRouter, Depends, HTTPException, status, Query, Path
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, and_, desc
from typing import List, Optional
import structlog

from ..database import get_db
from ..models import MedicalRecord
from ..schemas import (
    MedicalRecordCreate, MedicalRecordResponse, MedicalRecordUpdate,
    MedicalRecordListResponse, MedicalRecordSearchRequest
)
from ..dependencies import (
    get_current_user, require_permissions, require_medical_record_access,
    rate_limiter, get_user_context
)
from ..services.medical_record_service import MedicalRecordService
from shared.exceptions import (
    ValidationError, NotFoundError, ConflictError,
    AuthorizationError
)

logger = structlog.get_logger()
router = APIRouter()

@router.get("/", response_model=MedicalRecordListResponse)
async def list_medical_records(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    patient_id: Optional[int] = Query(None),
    doctor_id: Optional[int] = Query(None),
    record_type: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    is_confidential: Optional[bool] = Query(None),
    current_user = Depends(require_permissions(["medical_records:read"])),
    db: AsyncSession = Depends(get_db)
):
    """List medical records with pagination and filtering."""
    try:
        medical_record_service = MedicalRecordService(db)
        records, total = await medical_record_service.list_medical_records(
            page=page,
            size=size,
            patient_id=patient_id,
            doctor_id=doctor_id,
            record_type=record_type,
            date_from=date_from,
            date_to=date_to,
            is_confidential=is_confidential
        )
        
        return MedicalRecordListResponse(
            records=records,
            total=total,
            page=page,
            size=size
        )
        
    except Exception as e:
        logger.error("Failed to list medical records", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve medical records"
        )

@router.post("/", response_model=MedicalRecordResponse)
async def create_medical_record(
    record_data: MedicalRecordCreate,
    request,
    current_user = Depends(require_permissions(["medical_records:write"])),
    db: AsyncSession = Depends(get_db)
):
    """Create a new medical record."""
    try:
        await rate_limiter(request, limit=20, window_seconds=60)
        
        # Set doctor_id to current user if they're a doctor
        if current_user.role.value == "doctor":
            record_data.doctor_id = current_user.id
        
        medical_record_service = MedicalRecordService(db)
        record = await medical_record_service.create_medical_record(record_data)
        
        logger.info(
            "Medical record created successfully",
            record_id=record.id,
            patient_id=record.patient_id,
            created_by=current_user.id
        )
        
        return record
        
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except Exception as e:
        logger.error("Failed to create medical record", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create medical record"
        )

@router.get("/{record_id}", response_model=MedicalRecordResponse)
async def get_medical_record(
    record_id: int = Path(..., description="Medical Record ID"),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get medical record by ID."""
    try:
        # Check access permissions
        await require_medical_record_access(record_id, current_user, db)
        
        medical_record_service = MedicalRecordService(db)
        record = await medical_record_service.get_medical_record_by_id(record_id)
        
        if not record:
            raise NotFoundError(f"Medical record with ID {record_id} not found")
        
        return record
        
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
        logger.error("Failed to get medical record", record_id=record_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve medical record"
        )

@router.put("/{record_id}", response_model=MedicalRecordResponse)
async def update_medical_record(
    record_id: int = Path(..., description="Medical Record ID"),
    record_data: MedicalRecordUpdate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update medical record."""
    try:
        # Check access permissions
        await require_medical_record_access(record_id, current_user, db)
        
        medical_record_service = MedicalRecordService(db)
        record = await medical_record_service.update_medical_record(record_id, record_data)
        
        logger.info(
            "Medical record updated successfully",
            record_id=record_id,
            updated_by=current_user.id
        )
        
        return record
        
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
        logger.error("Failed to update medical record", record_id=record_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update medical record"
        )

@router.delete("/{record_id}")
async def delete_medical_record(
    record_id: int = Path(..., description="Medical Record ID"),
    current_user = Depends(require_permissions(["medical_records:delete"])),
    db: AsyncSession = Depends(get_db)
):
    """Delete medical record."""
    try:
        medical_record_service = MedicalRecordService(db)
        await medical_record_service.delete_medical_record(record_id)
        
        logger.info(
            "Medical record deleted successfully",
            record_id=record_id,
            deleted_by=current_user.id
        )
        
        return {"message": "Medical record deleted successfully"}
        
    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error("Failed to delete medical record", record_id=record_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete medical record"
        )

@router.get("/search/advanced", response_model=MedicalRecordListResponse)
async def search_medical_records_advanced(
    search_request: MedicalRecordSearchRequest,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    current_user = Depends(require_permissions(["medical_records:read"])),
    db: AsyncSession = Depends(get_db)
):
    """Advanced medical record search."""
    try:
        medical_record_service = MedicalRecordService(db)
        records, total = await medical_record_service.search_medical_records_advanced(
            search_request=search_request,
            page=page,
            size=size
        )
        
        return MedicalRecordListResponse(
            records=records,
            total=total,
            page=page,
            size=size
        )
        
    except Exception as e:
        logger.error("Failed to search medical records", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to search medical records"
        )

@router.get("/patient/{patient_id}", response_model=MedicalRecordListResponse)
async def get_patient_medical_records(
    patient_id: int = Path(..., description="Patient ID"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    record_type: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get medical records for a specific patient."""
    try:
        # Check patient access permissions
        from ..dependencies import require_patient_access
        await require_patient_access(patient_id, current_user, db)
        
        medical_record_service = MedicalRecordService(db)
        records, total = await medical_record_service.get_patient_medical_records(
            patient_id=patient_id,
            page=page,
            size=size,
            record_type=record_type,
            date_from=date_from,
            date_to=date_to
        )
        
        return MedicalRecordListResponse(
            records=records,
            total=total,
            page=page,
            size=size
        )
        
    except AuthorizationError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except Exception as e:
        logger.error("Failed to get patient medical records", patient_id=patient_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve patient medical records"
        )

@router.get("/doctor/{doctor_id}", response_model=MedicalRecordListResponse)
async def get_doctor_medical_records(
    doctor_id: int = Path(..., description="Doctor ID"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    record_type: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get medical records for a specific doctor."""
    try:
        # Only doctors can view their own records, admins can view all
        if current_user.role.value != "admin" and current_user.id != doctor_id:
            raise AuthorizationError("Access denied: You can only view your own medical records")
        
        medical_record_service = MedicalRecordService(db)
        records, total = await medical_record_service.get_doctor_medical_records(
            doctor_id=doctor_id,
            page=page,
            size=size,
            record_type=record_type,
            date_from=date_from,
            date_to=date_to
        )
        
        return MedicalRecordListResponse(
            records=records,
            total=total,
            page=page,
            size=size
        )
        
    except AuthorizationError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except Exception as e:
        logger.error("Failed to get doctor medical records", doctor_id=doctor_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve doctor medical records"
        )

@router.post("/{record_id}/confidential")
async def toggle_confidential_status(
    record_id: int = Path(..., description="Medical Record ID"),
    is_confidential: bool = Query(..., description="Set to true to mark as confidential, false to unmark"),
    current_user = Depends(require_permissions(["medical_records:write"])),
    db: AsyncSession = Depends(get_db)
):
    """Toggle confidential status of a medical record."""
    try:
        # Check access permissions
        await require_medical_record_access(record_id, current_user, db)
        
        medical_record_service = MedicalRecordService(db)
        await medical_record_service.toggle_confidential_status(record_id, is_confidential)
        
        status_text = "marked as confidential" if is_confidential else "unmarked as confidential"
        logger.info(
            f"Medical record {status_text}",
            record_id=record_id,
            updated_by=current_user.id
        )
        
        return {"message": f"Medical record {status_text}"}
        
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
        logger.error("Failed to toggle confidential status", record_id=record_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update confidential status"
        )
