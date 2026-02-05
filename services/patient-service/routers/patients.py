from fastapi import APIRouter, Depends, HTTPException, status, Query, Path
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, and_, desc
from typing import List, Optional
import structlog

from ..database import get_db
from ..models import Patient, Allergy, Vaccination
from ..schemas import (
    PatientCreate, PatientResponse, PatientUpdate, PatientListResponse,
    PatientSearchRequest, PatientStatsResponse, PatientSummary,
    AllergyCreate, AllergyResponse, AllergyUpdate, AllergyListResponse,
    VaccinationCreate, VaccinationResponse, VaccinationUpdate, VaccinationListResponse,
    PatientDashboardResponse
)
from ..dependencies import (
    get_current_user, require_permissions, require_patient_access,
    rate_limiter, get_user_context
)
from ..services.patient_service import PatientService
from ..services.allergy_service import AllergyService
from ..services.vaccination_service import VaccinationService
from shared.exceptions import (
    ValidationError, NotFoundError, ConflictError,
    DuplicatePatientIdError, AuthorizationError
)

logger = structlog.get_logger()
router = APIRouter()

@router.get("/", response_model=PatientListResponse)
async def list_patients(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    patient_id: Optional[str] = Query(None),
    gender: Optional[str] = Query(None),
    blood_type: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    current_user = Depends(require_permissions(["patients:read"])),
    db: AsyncSession = Depends(get_db)
):
    """List patients with pagination and filtering."""
    try:
        patient_service = PatientService(db)
        patients, total = await patient_service.list_patients(
            page=page,
            size=size,
            search=search,
            patient_id=patient_id,
            gender=gender,
            blood_type=blood_type,
            is_active=is_active
        )
        
        return PatientListResponse(
            patients=patients,
            total=total,
            page=page,
            size=size
        )
        
    except Exception as e:
        logger.error("Failed to list patients", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve patients"
        )

@router.post("/", response_model=PatientResponse)
async def create_patient(
    patient_data: PatientCreate,
    request,
    current_user = Depends(require_permissions(["patients:write"])),
    db: AsyncSession = Depends(get_db)
):
    """Create a new patient."""
    try:
        await rate_limiter(request, limit=10, window_seconds=60)
        
        patient_service = PatientService(db)
        patient = await patient_service.create_patient(patient_data)
        
        logger.info(
            "Patient created successfully",
            patient_id=patient.patient_id,
            created_by=current_user.id
        )
        
        return patient
        
    except DuplicatePatientIdError as e:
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
        logger.error("Failed to create patient", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create patient"
        )

@router.get("/{patient_id}", response_model=PatientResponse)
async def get_patient(
    patient_id: int = Path(..., description="Patient ID"),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get patient by ID."""
    try:
        # Check access permissions
        await require_patient_access(patient_id, current_user, db)
        
        patient_service = PatientService(db)
        patient = await patient_service.get_patient_by_id(patient_id)
        
        if not patient:
            raise NotFoundError(f"Patient with ID {patient_id} not found")
        
        return patient
        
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
        logger.error("Failed to get patient", patient_id=patient_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve patient"
        )

@router.put("/{patient_id}", response_model=PatientResponse)
async def update_patient(
    patient_id: int = Path(..., description="Patient ID"),
    patient_data: PatientUpdate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update patient."""
    try:
        # Check access permissions
        await require_patient_access(patient_id, current_user, db)
        
        patient_service = PatientService(db)
        patient = await patient_service.update_patient(patient_id, patient_data)
        
        logger.info(
            "Patient updated successfully",
            patient_id=patient_id,
            updated_by=current_user.id
        )
        
        return patient
        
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
        logger.error("Failed to update patient", patient_id=patient_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update patient"
        )

@router.delete("/{patient_id}")
async def delete_patient(
    patient_id: int = Path(..., description="Patient ID"),
    current_user = Depends(require_permissions(["patients:delete"])),
    db: AsyncSession = Depends(get_db)
):
    """Delete patient (soft delete by deactivating)."""
    try:
        patient_service = PatientService(db)
        await patient_service.delete_patient(patient_id)
        
        logger.info(
            "Patient deleted successfully",
            patient_id=patient_id,
            deleted_by=current_user.id
        )
        
        return {"message": "Patient deleted successfully"}
        
    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error("Failed to delete patient", patient_id=patient_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete patient"
        )

@router.get("/{patient_id}/dashboard", response_model=PatientDashboardResponse)
async def get_patient_dashboard(
    patient_id: int = Path(..., description="Patient ID"),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get patient dashboard data."""
    try:
        # Check access permissions
        await require_patient_access(patient_id, current_user, db)
        
        patient_service = PatientService(db)
        dashboard_data = await patient_service.get_patient_dashboard(patient_id)
        
        return dashboard_data
        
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
        logger.error("Failed to get patient dashboard", patient_id=patient_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve patient dashboard"
        )

@router.get("/search/advanced", response_model=PatientListResponse)
async def search_patients_advanced(
    search_request: PatientSearchRequest,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    current_user = Depends(require_permissions(["patients:read"])),
    db: AsyncSession = Depends(get_db)
):
    """Advanced patient search."""
    try:
        patient_service = PatientService(db)
        patients, total = await patient_service.search_patients_advanced(
            search_request=search_request,
            page=page,
            size=size
        )
        
        return PatientListResponse(
            patients=patients,
            total=total,
            page=page,
            size=size
        )
        
    except Exception as e:
        logger.error("Failed to search patients", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to search patients"
        )

@router.get("/stats/summary", response_model=PatientStatsResponse)
async def get_patient_stats(
    current_user = Depends(require_permissions(["patients:read"])),
    db: AsyncSession = Depends(get_db)
):
    """Get patient statistics."""
    try:
        patient_service = PatientService(db)
        stats = await patient_service.get_patient_stats()
        
        return stats
        
    except Exception as e:
        logger.error("Failed to get patient stats", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve patient statistics"
        )

# Allergy endpoints
@router.get("/{patient_id}/allergies", response_model=AllergyListResponse)
async def get_patient_allergies(
    patient_id: int = Path(..., description="Patient ID"),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get patient allergies."""
    try:
        # Check access permissions
        await require_patient_access(patient_id, current_user, db)
        
        allergy_service = AllergyService(db)
        allergies = await allergy_service.get_patient_allergies(patient_id)
        
        return AllergyListResponse(
            allergies=allergies,
            total=len(allergies)
        )
        
    except AuthorizationError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except Exception as e:
        logger.error("Failed to get patient allergies", patient_id=patient_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve patient allergies"
        )

@router.post("/{patient_id}/allergies", response_model=AllergyResponse)
async def create_patient_allergy(
    patient_id: int = Path(..., description="Patient ID"),
    allergy_data: AllergyCreate,
    current_user = Depends(require_permissions(["patients:write"])),
    db: AsyncSession = Depends(get_db)
):
    """Create patient allergy."""
    try:
        # Check access permissions
        await require_patient_access(patient_id, current_user, db)
        
        allergy_data.patient_id = patient_id
        allergy_service = AllergyService(db)
        allergy = await allergy_service.create_allergy(allergy_data)
        
        logger.info(
            "Patient allergy created successfully",
            patient_id=patient_id,
            allergy_id=allergy.id,
            created_by=current_user.id
        )
        
        return allergy
        
    except AuthorizationError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except Exception as e:
        logger.error("Failed to create patient allergy", patient_id=patient_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create patient allergy"
        )

@router.put("/{patient_id}/allergies/{allergy_id}", response_model=AllergyResponse)
async def update_patient_allergy(
    patient_id: int = Path(..., description="Patient ID"),
    allergy_id: int = Path(..., description="Allergy ID"),
    allergy_data: AllergyUpdate,
    current_user = Depends(require_permissions(["patients:write"])),
    db: AsyncSession = Depends(get_db)
):
    """Update patient allergy."""
    try:
        # Check access permissions
        await require_patient_access(patient_id, current_user, db)
        
        allergy_service = AllergyService(db)
        allergy = await allergy_service.update_allergy(allergy_id, allergy_data)
        
        logger.info(
            "Patient allergy updated successfully",
            patient_id=patient_id,
            allergy_id=allergy_id,
            updated_by=current_user.id
        )
        
        return allergy
        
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
        logger.error("Failed to update patient allergy", allergy_id=allergy_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update patient allergy"
        )

@router.delete("/{patient_id}/allergies/{allergy_id}")
async def delete_patient_allergy(
    patient_id: int = Path(..., description="Patient ID"),
    allergy_id: int = Path(..., description="Allergy ID"),
    current_user = Depends(require_permissions(["patients:write"])),
    db: AsyncSession = Depends(get_db)
):
    """Delete patient allergy."""
    try:
        # Check access permissions
        await require_patient_access(patient_id, current_user, db)
        
        allergy_service = AllergyService(db)
        await allergy_service.delete_allergy(allergy_id)
        
        logger.info(
            "Patient allergy deleted successfully",
            patient_id=patient_id,
            allergy_id=allergy_id,
            deleted_by=current_user.id
        )
        
        return {"message": "Allergy deleted successfully"}
        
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
        logger.error("Failed to delete patient allergy", allergy_id=allergy_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete patient allergy"
        )

# Vaccination endpoints
@router.get("/{patient_id}/vaccinations", response_model=VaccinationListResponse)
async def get_patient_vaccinations(
    patient_id: int = Path(..., description="Patient ID"),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get patient vaccinations."""
    try:
        # Check access permissions
        await require_patient_access(patient_id, current_user, db)
        
        vaccination_service = VaccinationService(db)
        vaccinations = await vaccination_service.get_patient_vaccinations(patient_id)
        
        return VaccinationListResponse(
            vaccinations=vaccinations,
            total=len(vaccinations)
        )
        
    except AuthorizationError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except Exception as e:
        logger.error("Failed to get patient vaccinations", patient_id=patient_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve patient vaccinations"
        )

@router.post("/{patient_id}/vaccinations", response_model=VaccinationResponse)
async def create_patient_vaccination(
    patient_id: int = Path(..., description="Patient ID"),
    vaccination_data: VaccinationCreate,
    current_user = Depends(require_permissions(["patients:write"])),
    db: AsyncSession = Depends(get_db)
):
    """Create patient vaccination."""
    try:
        # Check access permissions
        await require_patient_access(patient_id, current_user, db)
        
        vaccination_data.patient_id = patient_id
        vaccination_service = VaccinationService(db)
        vaccination = await vaccination_service.create_vaccination(vaccination_data)
        
        logger.info(
            "Patient vaccination created successfully",
            patient_id=patient_id,
            vaccination_id=vaccination.id,
            created_by=current_user.id
        )
        
        return vaccination
        
    except AuthorizationError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except Exception as e:
        logger.error("Failed to create patient vaccination", patient_id=patient_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create patient vaccination"
        )
