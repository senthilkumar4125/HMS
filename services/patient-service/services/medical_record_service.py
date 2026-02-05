from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, and_, desc
from typing import Tuple, List, Optional
from datetime import datetime
import structlog

from ..models import MedicalRecord
from ..schemas import (
    MedicalRecordCreate, MedicalRecordUpdate, MedicalRecordResponse,
    MedicalRecordSearchRequest
)
from shared.exceptions import NotFoundError, ValidationError

logger = structlog.get_logger()

class MedicalRecordService:
    """Medical record service for patient medical record management."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_medical_record(self, record_data: MedicalRecordCreate) -> MedicalRecordResponse:
        """Create a new medical record."""
        # Generate unique record number if not provided
        if not record_data.record_number:
            record_data.record_number = await self._generate_record_number()
        
        # Check for duplicate record number
        existing_record = await self._get_record_by_number(record_data.record_number)
        if existing_record:
            raise ValidationError(f"Medical record with number {record_data.record_number} already exists")
        
        # Create medical record
        medical_record = MedicalRecord(
            record_number=record_data.record_number,
            patient_id=record_data.patient_id,
            doctor_id=record_data.doctor_id,
            appointment_id=record_data.appointment_id,
            record_type=record_data.record_type,
            record_date=record_data.record_date,
            chief_complaint=record_data.chief_complaint,
            history_of_present_illness=record_data.history_of_present_illness,
            assessment=record_data.assessment,
            plan=record_data.plan,
            diagnosis=record_data.diagnosis,
            icd10_codes=record_data.icd10_codes,
            notes=record_data.notes,
            is_confidential=record_data.is_confidential
        )
        
        self.db.add(medical_record)
        await self.db.commit()
        await self.db.refresh(medical_record)
        
        logger.info("Medical record created", record_id=medical_record.id, record_number=medical_record.record_number)
        
        return MedicalRecordResponse.from_orm(medical_record)
    
    async def get_medical_record_by_id(self, record_id: int) -> Optional[MedicalRecordResponse]:
        """Get medical record by ID."""
        medical_record = await self._get_medical_record_by_id(record_id)
        
        if not medical_record:
            return None
        
        return MedicalRecordResponse.from_orm(medical_record)
    
    async def _get_medical_record_by_id(self, record_id: int) -> Optional[MedicalRecord]:
        """Internal method to get medical record by ID."""
        result = await self.db.execute(
            select(MedicalRecord).where(MedicalRecord.id == record_id)
        )
        return result.scalar_one_or_none()
    
    async def _get_record_by_number(self, record_number: str) -> Optional[MedicalRecord]:
        """Internal method to get medical record by number."""
        result = await self.db.execute(
            select(MedicalRecord).where(MedicalRecord.record_number == record_number)
        )
        return result.scalar_one_or_none()
    
    async def _generate_record_number(self) -> str:
        """Generate unique medical record number."""
        # Get current count
        result = await self.db.execute(
            select(func.count(MedicalRecord.id))
        )
        count = result.scalar()
        
        # Generate record number with timestamp and count
        timestamp = datetime.now().strftime("%Y%m%d")
        return f"MR{timestamp}{count + 1:06d}"
    
    async def list_medical_records(
        self,
        page: int = 1,
        size: int = 20,
        patient_id: Optional[int] = None,
        doctor_id: Optional[int] = None,
        record_type: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        is_confidential: Optional[bool] = None
    ) -> Tuple[List[MedicalRecordResponse], int]:
        """List medical records with pagination and filtering."""
        # Build query
        query = select(MedicalRecord)
        count_query = select(func.count(MedicalRecord.id))
        
        # Apply filters
        conditions = []
        
        if patient_id:
            conditions.append(MedicalRecord.patient_id == patient_id)
        
        if doctor_id:
            conditions.append(MedicalRecord.doctor_id == doctor_id)
        
        if record_type:
            conditions.append(MedicalRecord.record_type.ilike(f"%{record_type}%"))
        
        if date_from:
            try:
                date_from_dt = datetime.fromisoformat(date_from.replace('Z', '+00:00'))
                conditions.append(MedicalRecord.record_date >= date_from_dt)
            except ValueError:
                pass  # Invalid date format, ignore filter
        
        if date_to:
            try:
                date_to_dt = datetime.fromisoformat(date_to.replace('Z', '+00:00'))
                conditions.append(MedicalRecord.record_date <= date_to_dt)
            except ValueError:
                pass  # Invalid date format, ignore filter
        
        if is_confidential is not None:
            conditions.append(MedicalRecord.is_confidential == is_confidential)
        
        if conditions:
            query = query.where(and_(*conditions))
            count_query = count_query.where(and_(*conditions))
        
        # Get total count
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()
        
        # Apply pagination and ordering
        offset = (page - 1) * size
        query = query.order_by(MedicalRecord.record_date.desc()).offset(offset).limit(size)
        
        # Execute query
        result = await self.db.execute(query)
        records = result.scalars().all()
        
        record_responses = [MedicalRecordResponse.from_orm(record) for record in records]
        
        return record_responses, total
    
    async def search_medical_records_advanced(
        self,
        search_request: MedicalRecordSearchRequest,
        page: int = 1,
        size: int = 20
    ) -> Tuple[List[MedicalRecordResponse], int]:
        """Advanced medical record search."""
        # Build query
        query = select(MedicalRecord)
        count_query = select(func.count(MedicalRecord.id))
        
        # Apply filters
        conditions = []
        
        if search_request.patient_id:
            conditions.append(MedicalRecord.patient_id == search_request.patient_id)
        
        if search_request.doctor_id:
            conditions.append(MedicalRecord.doctor_id == search_request.doctor_id)
        
        if search_request.record_type:
            conditions.append(MedicalRecord.record_type.ilike(f"%{search_request.record_type}%"))
        
        if search_request.date_from:
            try:
                date_from_dt = datetime.fromisoformat(search_request.date_from.replace('Z', '+00:00'))
                conditions.append(MedicalRecord.record_date >= date_from_dt)
            except ValueError:
                pass
        
        if search_request.date_to:
            try:
                date_to_dt = datetime.fromisoformat(search_request.date_to.replace('Z', '+00:00'))
                conditions.append(MedicalRecord.record_date <= date_to_dt)
            except ValueError:
                pass
        
        if search_request.is_confidential is not None:
            conditions.append(MedicalRecord.is_confidential == search_request.is_confidential)
        
        if search_request.diagnosis:
            conditions.append(MedicalRecord.diagnosis.ilike(f"%{search_request.diagnosis}%"))
        
        if conditions:
            query = query.where(and_(*conditions))
            count_query = count_query.where(and_(*conditions))
        
        # Get total count
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()
        
        # Apply pagination and ordering
        offset = (page - 1) * size
        query = query.order_by(MedicalRecord.record_date.desc()).offset(offset).limit(size)
        
        # Execute query
        result = await self.db.execute(query)
        records = result.scalars().all()
        
        record_responses = [MedicalRecordResponse.from_orm(record) for record in records]
        
        return record_responses, total
    
    async def get_patient_medical_records(
        self,
        patient_id: int,
        page: int = 1,
        size: int = 20,
        record_type: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None
    ) -> Tuple[List[MedicalRecordResponse], int]:
        """Get medical records for a specific patient."""
        return await self.list_medical_records(
            page=page,
            size=size,
            patient_id=patient_id,
            record_type=record_type,
            date_from=date_from,
            date_to=date_to
        )
    
    async def get_doctor_medical_records(
        self,
        doctor_id: int,
        page: int = 1,
        size: int = 20,
        record_type: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None
    ) -> Tuple[List[MedicalRecordResponse], int]:
        """Get medical records for a specific doctor."""
        return await self.list_medical_records(
            page=page,
            size=size,
            doctor_id=doctor_id,
            record_type=record_type,
            date_from=date_from,
            date_to=date_to
        )
    
    async def update_medical_record(
        self,
        record_id: int,
        record_data: MedicalRecordUpdate
    ) -> MedicalRecordResponse:
        """Update medical record."""
        # Get medical record
        medical_record = await self._get_medical_record_by_id(record_id)
        if not medical_record:
            raise NotFoundError(f"Medical record with ID {record_id} not found")
        
        # Update fields
        update_data = record_data.dict(exclude_unset=True)
        
        for field, value in update_data.items():
            if hasattr(medical_record, field):
                setattr(medical_record, field, value)
        
        medical_record.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(medical_record)
        
        logger.info("Medical record updated", record_id=record_id, updated_fields=list(update_data.keys()))
        
        return MedicalRecordResponse.from_orm(medical_record)
    
    async def delete_medical_record(self, record_id: int) -> None:
        """Delete medical record."""
        # Get medical record
        medical_record = await self._get_medical_record_by_id(record_id)
        if not medical_record:
            raise NotFoundError(f"Medical record with ID {record_id} not found")
        
        # Delete medical record
        await self.db.delete(medical_record)
        await self.db.commit()
        
        logger.info("Medical record deleted", record_id=record_id)
    
    async def toggle_confidential_status(self, record_id: int, is_confidential: bool) -> None:
        """Toggle confidential status of a medical record."""
        # Get medical record
        medical_record = await self._get_medical_record_by_id(record_id)
        if not medical_record:
            raise NotFoundError(f"Medical record with ID {record_id} not found")
        
        # Update confidential status
        medical_record.is_confidential = is_confidential
        medical_record.updated_at = datetime.utcnow()
        await self.db.commit()
        
        status_text = "marked as confidential" if is_confidential else "unmarked as confidential"
        logger.info(f"Medical record {status_text}", record_id=record_id)
    
    async def get_medical_record_stats(self, doctor_id: Optional[int] = None) -> dict:
        """Get medical record statistics."""
        query = select(func.count(MedicalRecord.id))
        
        if doctor_id:
            query = query.where(MedicalRecord.doctor_id == doctor_id)
        
        # Total records
        total_result = await self.db.execute(query)
        total_records = total_result.scalar()
        
        # Records by type
        type_stats = {}
        type_query = select(MedicalRecord.record_type, func.count(MedicalRecord.id))
        if doctor_id:
            type_query = type_query.where(MedicalRecord.doctor_id == doctor_id)
        
        type_query = type_query.group_by(MedicalRecord.record_type)
        type_result = await self.db.execute(type_query)
        
        for record_type, count in type_result:
            type_stats[record_type] = count
        
        # Confidential records
        confidential_query = select(func.count(MedicalRecord.id)).where(MedicalRecord.is_confidential == True)
        if doctor_id:
            confidential_query = confidential_query.where(MedicalRecord.doctor_id == doctor_id)
        
        confidential_result = await self.db.execute(confidential_query)
        confidential_records = confidential_result.scalar()
        
        # Records this month
        current_month_start = datetime.now().replace(day=1)
        monthly_query = select(func.count(MedicalRecord.id)).where(
            MedicalRecord.record_date >= current_month_start
        )
        if doctor_id:
            monthly_query = monthly_query.where(MedicalRecord.doctor_id == doctor_id)
        
        monthly_result = await self.db.execute(monthly_query)
        records_this_month = monthly_result.scalar()
        
        return {
            "total_records": total_records,
            "records_by_type": type_stats,
            "confidential_records": confidential_records,
            "records_this_month": records_this_month
        }
    
    async def search_medical_records(
        self,
        query: str,
        page: int = 1,
        size: int = 20
    ) -> Tuple[List[MedicalRecordResponse], int]:
        """Search medical records by text query."""
        search_term = f"%{query}%"
        
        # Build query
        db_query = select(MedicalRecord).where(
            or_(
                MedicalRecord.record_number.ilike(search_term),
                MedicalRecord.chief_complaint.ilike(search_term),
                MedicalRecord.assessment.ilike(search_term),
                MedicalRecord.diagnosis.ilike(search_term),
                MedicalRecord.notes.ilike(search_term)
            )
        )
        
        # Get total count
        count_query = select(func.count(MedicalRecord.id)).where(
            or_(
                MedicalRecord.record_number.ilike(search_term),
                MedicalRecord.chief_complaint.ilike(search_term),
                MedicalRecord.assessment.ilike(search_term),
                MedicalRecord.diagnosis.ilike(search_term),
                MedicalRecord.notes.ilike(search_term)
            )
        )
        
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()
        
        # Apply pagination and ordering
        offset = (page - 1) * size
        db_query = db_query.order_by(MedicalRecord.record_date.desc()).offset(offset).limit(size)
        
        # Execute query
        result = await self.db.execute(db_query)
        records = result.scalars().all()
        
        record_responses = [MedicalRecordResponse.from_orm(record) for record in records]
        
        return record_responses, total
