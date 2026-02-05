from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, and_, desc
from typing import Tuple, List, Optional, Dict, Any
from datetime import datetime, date
import structlog

from ..models import Patient, Allergy, Vaccination
from ..schemas import (
    PatientCreate, PatientUpdate, PatientResponse, PatientSummary,
    PatientSearchRequest, PatientStatsResponse, PatientDashboardResponse
)
from shared.exceptions import (
    NotFoundError, ValidationError, DuplicatePatientIdError,
    ConflictError
)

logger = structlog.get_logger()

class PatientService:
    """Patient service for patient management operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_patient(self, patient_data: PatientCreate) -> PatientResponse:
        """Create a new patient."""
        # Check if patient ID already exists
        existing_patient = await self._get_patient_by_patient_id(patient_data.patient_id)
        if existing_patient:
            raise DuplicatePatientIdError(patient_data.patient_id)
        
        # Check if user already has a patient profile
        existing_user_patient = await self._get_patient_by_user_id(patient_data.user_id)
        if existing_user_patient:
            raise ValidationError("User already has a patient profile")
        
        # Create patient
        patient = Patient(
            user_id=patient_data.user_id,
            patient_id=patient_data.patient_id,
            first_name=patient_data.first_name,
            last_name=patient_data.last_name,
            date_of_birth=patient_data.date_of_birth,
            gender=patient_data.gender,
            blood_type=patient_data.blood_type,
            phone=patient_data.phone,
            email=patient_data.email,
            address=patient_data.address,
            emergency_contact_name=patient_data.emergency_contact_name,
            emergency_contact_phone=patient_data.emergency_contact_phone,
            allergies=patient_data.allergies,
            medical_history=patient_data.medical_history,
            current_medications=patient_data.current_medications,
            insurance_provider=patient_data.insurance_provider,
            insurance_policy_number=patient_data.insurance_policy_number,
            height=patient_data.height,
            weight=patient_data.weight,
            is_active=True
        )
        
        self.db.add(patient)
        await self.db.commit()
        await self.db.refresh(patient)
        
        logger.info("Patient created", patient_id=patient.patient_id, user_id=patient.user_id)
        
        return PatientResponse.from_orm(patient)
    
    async def get_patient_by_id(self, patient_id: int) -> Optional[PatientResponse]:
        """Get patient by ID."""
        patient = await self._get_patient_by_id(patient_id)
        
        if not patient:
            return None
        
        return PatientResponse.from_orm(patient)
    
    async def get_patient_by_user_id(self, user_id: int) -> Optional[PatientResponse]:
        """Get patient by user ID."""
        patient = await self._get_patient_by_user_id(user_id)
        
        if not patient:
            return None
        
        return PatientResponse.from_orm(patient)
    
    async def _get_patient_by_id(self, patient_id: int) -> Optional[Patient]:
        """Internal method to get patient by ID."""
        result = await self.db.execute(
            select(Patient).where(Patient.id == patient_id)
        )
        return result.scalar_one_or_none()
    
    async def _get_patient_by_patient_id(self, patient_id: str) -> Optional[Patient]:
        """Internal method to get patient by patient ID."""
        result = await self.db.execute(
            select(Patient).where(Patient.patient_id == patient_id)
        )
        return result.scalar_one_or_none()
    
    async def _get_patient_by_user_id(self, user_id: int) -> Optional[Patient]:
        """Internal method to get patient by user ID."""
        result = await self.db.execute(
            select(Patient).where(Patient.user_id == user_id)
        )
        return result.scalar_one_or_none()
    
    async def list_patients(
        self,
        page: int = 1,
        size: int = 20,
        search: Optional[str] = None,
        patient_id: Optional[str] = None,
        gender: Optional[str] = None,
        blood_type: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> Tuple[List[PatientResponse], int]:
        """List patients with pagination and filtering."""
        # Build query
        query = select(Patient)
        count_query = select(func.count(Patient.id))
        
        # Apply filters
        conditions = []
        
        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    Patient.patient_id.ilike(search_term),
                    Patient.first_name.ilike(search_term),
                    Patient.last_name.ilike(search_term),
                    Patient.email.ilike(search_term),
                    Patient.phone.ilike(search_term)
                )
            )
        
        if patient_id:
            conditions.append(Patient.patient_id == patient_id)
        
        if gender:
            conditions.append(Patient.gender == gender)
        
        if blood_type:
            conditions.append(Patient.blood_type == blood_type)
        
        if is_active is not None:
            conditions.append(Patient.is_active == is_active)
        
        if conditions:
            query = query.where(and_(*conditions))
            count_query = count_query.where(and_(*conditions))
        
        # Get total count
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()
        
        # Apply pagination and ordering
        offset = (page - 1) * size
        query = query.order_by(Patient.created_at.desc()).offset(offset).limit(size)
        
        # Execute query
        result = await self.db.execute(query)
        patients = result.scalars().all()
        
        patient_responses = [PatientResponse.from_orm(patient) for patient in patients]
        
        return patient_responses, total
    
    async def search_patients_advanced(
        self,
        search_request: PatientSearchRequest,
        page: int = 1,
        size: int = 20
    ) -> Tuple[List[PatientResponse], int]:
        """Advanced patient search."""
        # Build query
        query = select(Patient)
        count_query = select(func.count(Patient.id))
        
        # Apply filters
        conditions = []
        
        if search_request.query:
            search_term = f"%{search_request.query}%"
            conditions.append(
                or_(
                    Patient.patient_id.ilike(search_term),
                    Patient.first_name.ilike(search_term),
                    Patient.last_name.ilike(search_term),
                    Patient.email.ilike(search_term),
                    Patient.phone.ilike(search_term)
                )
            )
        
        if search_request.patient_id:
            conditions.append(Patient.patient_id == search_request.patient_id)
        
        if search_request.phone:
            conditions.append(Patient.phone.ilike(f"%{search_request.phone}%"))
        
        if search_request.email:
            conditions.append(Patient.email.ilike(f"%{search_request.email}%"))
        
        if search_request.gender:
            conditions.append(Patient.gender == search_request.gender)
        
        if search_request.blood_type:
            conditions.append(Patient.blood_type == search_request.blood_type)
        
        if search_request.is_active is not None:
            conditions.append(Patient.is_active == search_request.is_active)
        
        if search_request.date_of_birth_from:
            conditions.append(Patient.date_of_birth >= search_request.date_of_birth_from)
        
        if search_request.date_of_birth_to:
            conditions.append(Patient.date_of_birth <= search_request.date_of_birth_to)
        
        if conditions:
            query = query.where(and_(*conditions))
            count_query = count_query.where(and_(*conditions))
        
        # Get total count
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()
        
        # Apply pagination and ordering
        offset = (page - 1) * size
        query = query.order_by(Patient.created_at.desc()).offset(offset).limit(size)
        
        # Execute query
        result = await self.db.execute(query)
        patients = result.scalars().all()
        
        patient_responses = [PatientResponse.from_orm(patient) for patient in patients]
        
        return patient_responses, total
    
    async def update_patient(
        self,
        patient_id: int,
        patient_data: PatientUpdate
    ) -> PatientResponse:
        """Update patient."""
        # Get patient
        patient = await self._get_patient_by_id(patient_id)
        if not patient:
            raise NotFoundError(f"Patient with ID {patient_id} not found")
        
        # Update fields
        update_data = patient_data.dict(exclude_unset=True)
        
        for field, value in update_data.items():
            if hasattr(patient, field):
                setattr(patient, field, value)
        
        patient.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(patient)
        
        logger.info("Patient updated", patient_id=patient_id, updated_fields=list(update_data.keys()))
        
        return PatientResponse.from_orm(patient)
    
    async def delete_patient(self, patient_id: int) -> None:
        """Delete patient (soft delete by deactivating)."""
        # Get patient
        patient = await self._get_patient_by_id(patient_id)
        if not patient:
            raise NotFoundError(f"Patient with ID {patient_id} not found")
        
        # Soft delete (deactivate)
        patient.is_active = False
        patient.updated_at = datetime.utcnow()
        await self.db.commit()
        
        logger.info("Patient deleted (soft)", patient_id=patient_id)
    
    async def get_patient_dashboard(self, patient_id: int) -> PatientDashboardResponse:
        """Get patient dashboard data."""
        # Get patient
        patient = await self._get_patient_by_id(patient_id)
        if not patient:
            raise NotFoundError(f"Patient with ID {patient_id} not found")
        
        patient_response = PatientResponse.from_orm(patient)
        
        # Get recent medical records (mock data for now)
        recent_medical_records = []
        
        # Get active allergies
        result = await self.db.execute(
            select(Allergy).where(
                Allergy.patient_id == patient_id,
                Allergy.is_active == True
            ).order_by(Allergy.created_at.desc())
        )
        allergies = result.scalars().all()
        
        # Get upcoming vaccinations
        today = date.today()
        result = await self.db.execute(
            select(Vaccination).where(
                Vaccination.patient_id == patient_id,
                Vaccination.next_due_date >= today
            ).order_by(Vaccination.next_due_date.asc())
        )
        vaccinations = result.scalars().all()
        
        return PatientDashboardResponse(
            patient=patient_response,
            recent_medical_records=recent_medical_records,
            active_allergies=[AllergyResponse.from_orm(allergy) for allergy in allergies],
            upcoming_vaccinations=[VaccinationResponse.from_orm(vaccination) for vaccination in vaccinations],
            vital_signs_summary=None
        )
    
    async def get_patient_stats(self) -> PatientStatsResponse:
        """Get patient statistics."""
        # Total patients
        total_result = await self.db.execute(select(func.count(Patient.id)))
        total_patients = total_result.scalar()
        
        # Active patients
        active_result = await self.db.execute(
            select(func.count(Patient.id)).where(Patient.is_active == True)
        )
        active_patients = active_result.scalar()
        
        # Patients by gender
        gender_stats = {}
        for gender in ['male', 'female', 'other']:
            gender_result = await self.db.execute(
                select(func.count(Patient.id)).where(Patient.gender == gender)
            )
            gender_stats[gender] = gender_result.scalar()
        
        # Patients by blood type
        blood_type_stats = {}
        for blood_type in ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']:
            blood_type_result = await self.db.execute(
                select(func.count(Patient.id)).where(Patient.blood_type == blood_type)
            )
            blood_type_stats[blood_type] = blood_type_result.scalar()
        
        # Average age
        age_result = await self.db.execute(
            select(func.avg(func.age(Patient.date_of_birth)))
        )
        avg_age = age_result.scalar()
        average_age = float(avg_age.days / 365.25) if avg_age else 0.0
        
        # Age distribution
        age_distribution = {
            "0-18": 0,
            "19-35": 0,
            "36-50": 0,
            "51-65": 0,
            "65+": 0
        }
        
        # New patients this month
        current_month_start = date.today().replace(day=1)
        new_patients_result = await self.db.execute(
            select(func.count(Patient.id)).where(Patient.created_at >= current_month_start)
        )
        new_patients_this_month = new_patients_result.scalar()
        
        # Patients with allergies
        allergies_result = await self.db.execute(
            select(func.count(func.distinct(Allergy.patient_id))).where(Allergy.is_active == True)
        )
        patients_with_allergies = allergies_result.scalar()
        
        # Patients with vaccinations
        vaccinations_result = await self.db.execute(
            select(func.count(func.distinct(Vaccination.patient_id)))
        )
        patients_with_vaccinations = vaccinations_result.scalar()
        
        return PatientStatsResponse(
            total_patients=total_patients,
            active_patients=active_patients,
            patients_by_gender=gender_stats,
            patients_by_blood_type=blood_type_stats,
            average_age=average_age,
            age_distribution=age_distribution,
            new_patients_this_month=new_patients_this_month,
            patients_with_allergies=patients_with_allergies,
            patients_with_vaccinations=patients_with_vaccinations
        )
