from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from typing import List, Optional
from datetime import datetime, date
import structlog

from ..models import Vaccination
from ..schemas import VaccinationCreate, VaccinationUpdate, VaccinationResponse
from shared.exceptions import NotFoundError, ValidationError

logger = structlog.get_logger()

class VaccinationService:
    """Vaccination service for patient vaccination management."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_vaccination(self, vaccination_data: VaccinationCreate) -> VaccinationResponse:
        """Create a new vaccination record."""
        # Validate dose numbers
        if vaccination_data.dose_number and vaccination_data.total_doses:
            if vaccination_data.dose_number > vaccination_data.total_doses:
                raise ValidationError("Dose number cannot be greater than total doses")
        
        # Create vaccination
        vaccination = Vaccination(
            patient_id=vaccination_data.patient_id,
            vaccine_name=vaccination_data.vaccine_name,
            vaccine_type=vaccination_data.vaccine_type,
            manufacturer=vaccination_data.manufacturer,
            batch_number=vaccination_data.batch_number,
            administration_date=vaccination_data.administration_date,
            dose_number=vaccination_data.dose_number,
            total_doses=vaccination_data.total_doses,
            next_due_date=vaccination_data.next_due_date,
            administered_by=vaccination_data.administered_by,
            site=vaccination_data.site,
            notes=vaccination_data.notes
        )
        
        self.db.add(vaccination)
        await self.db.commit()
        await self.db.refresh(vaccination)
        
        logger.info("Vaccination created", vaccination_id=vaccination.id, patient_id=vaccination.patient_id)
        
        return VaccinationResponse.from_orm(vaccination)
    
    async def get_vaccination_by_id(self, vaccination_id: int) -> Optional[VaccinationResponse]:
        """Get vaccination by ID."""
        vaccination = await self._get_vaccination_by_id(vaccination_id)
        
        if not vaccination:
            return None
        
        return VaccinationResponse.from_orm(vaccination)
    
    async def _get_vaccination_by_id(self, vaccination_id: int) -> Optional[Vaccination]:
        """Internal method to get vaccination by ID."""
        result = await self.db.execute(
            select(Vaccination).where(Vaccination.id == vaccination_id)
        )
        return result.scalar_one_or_none()
    
    async def get_patient_vaccinations(self, patient_id: int) -> List[VaccinationResponse]:
        """Get all vaccinations for a patient."""
        result = await self.db.execute(
            select(Vaccination)
            .where(Vaccination.patient_id == patient_id)
            .order_by(Vaccination.administration_date.desc())
        )
        vaccinations = result.scalars().all()
        
        return [VaccinationResponse.from_orm(vaccination) for vaccination in vaccinations]
    
    async def get_upcoming_vaccinations(self, patient_id: int) -> List[VaccinationResponse]:
        """Get upcoming vaccinations for a patient."""
        today = date.today()
        result = await self.db.execute(
            select(Vaccination)
            .where(
                and_(
                    Vaccination.patient_id == patient_id,
                    Vaccination.next_due_date >= today
                )
            )
            .order_by(Vaccination.next_due_date.asc())
        )
        vaccinations = result.scalars().all()
        
        return [VaccinationResponse.from_orm(vaccination) for vaccination in vaccinations]
    
    async def get_overdue_vaccinations(self, patient_id: Optional[int] = None) -> List[VaccinationResponse]:
        """Get overdue vaccinations."""
        today = date.today()
        query = select(Vaccination).where(Vaccination.next_due_date < today)
        
        if patient_id:
            query = query.where(Vaccination.patient_id == patient_id)
        
        query = query.order_by(Vaccination.next_due_date.asc())
        
        result = await self.db.execute(query)
        vaccinations = result.scalars().all()
        
        return [VaccinationResponse.from_orm(vaccination) for vaccination in vaccinations]
    
    async def update_vaccination(
        self,
        vaccination_id: int,
        vaccination_data: VaccinationUpdate
    ) -> VaccinationResponse:
        """Update vaccination."""
        # Get vaccination
        vaccination = await self._get_vaccination_by_id(vaccination_id)
        if not vaccination:
            raise NotFoundError(f"Vaccination with ID {vaccination_id} not found")
        
        # Validate dose numbers if provided
        update_data = vaccination_data.dict(exclude_unset=True)
        
        if 'dose_number' in update_data or 'total_doses' in update_data:
            dose_number = update_data.get('dose_number', vaccination.dose_number)
            total_doses = update_data.get('total_doses', vaccination.total_doses)
            
            if dose_number and total_doses and dose_number > total_doses:
                raise ValidationError("Dose number cannot be greater than total doses")
        
        # Update fields
        for field, value in update_data.items():
            if hasattr(vaccination, field):
                setattr(vaccination, field, value)
        
        vaccination.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(vaccination)
        
        logger.info("Vaccination updated", vaccination_id=vaccination_id, updated_fields=list(update_data.keys()))
        
        return VaccinationResponse.from_orm(vaccination)
    
    async def delete_vaccination(self, vaccination_id: int) -> None:
        """Delete vaccination."""
        # Get vaccination
        vaccination = await self._get_vaccination_by_id(vaccination_id)
        if not vaccination:
            raise NotFoundError(f"Vaccination with ID {vaccination_id} not found")
        
        # Delete vaccination
        await self.db.delete(vaccination)
        await self.db.commit()
        
        logger.info("Vaccination deleted", vaccination_id=vaccination_id)
    
    async def get_vaccination_schedule(self, patient_id: int) -> dict:
        """Get vaccination schedule for a patient."""
        # Get all vaccinations for the patient
        vaccinations = await self.get_patient_vaccinations(patient_id)
        
        # Group by vaccine type
        schedule = {}
        for vaccination in vaccinations:
            vaccine_name = vaccination.vaccine_name
            
            if vaccine_name not in schedule:
                schedule[vaccine_name] = {
                    "vaccine_type": vaccination.vaccine_type,
                    "manufacturer": vaccination.manufacturer,
                    "total_doses": vaccination.total_doses,
                    "administered_doses": [],
                    "next_due": None,
                    "is_complete": False
                }
            
            schedule[vaccine_name]["administered_doses"].append({
                "dose_number": vaccination.dose_number,
                "administration_date": vaccination.administration_date,
                "batch_number": vaccination.batch_number,
                "administered_by": vaccination.administered_by,
                "site": vaccination.site
            })
            
            if vaccination.next_due_date:
                schedule[vaccine_name]["next_due"] = vaccination.next_due_date
        
        # Check if vaccination series are complete
        for vaccine_name, data in schedule.items():
            if data["total_doses"]:
                data["is_complete"] = len(data["administered_doses"]) >= data["total_doses"]
        
        return schedule
    
    async def get_vaccination_stats(self, patient_id: Optional[int] = None) -> dict:
        """Get vaccination statistics."""
        query = select(func.count(Vaccination.id))
        
        if patient_id:
            query = query.where(Vaccination.patient_id == patient_id)
        
        # Total vaccinations
        total_result = await self.db.execute(query)
        total_vaccinations = total_result.scalar()
        
        # Vaccinations by type
        type_stats = {}
        type_query = select(Vaccination.vaccine_type, func.count(Vaccination.id))
        if patient_id:
            type_query = type_query.where(Vaccination.patient_id == patient_id)
        
        type_query = type_query.group_by(Vaccination.vaccine_type)
        type_result = await self.db.execute(type_query)
        
        for vaccine_type, count in type_result:
            type_stats[vaccine_type or "unknown"] = count
        
        # Vaccinations this month
        current_month_start = date.today().replace(day=1)
        monthly_query = select(func.count(Vaccination.id)).where(
            Vaccination.administration_date >= current_month_start
        )
        if patient_id:
            monthly_query = monthly_query.where(Vaccination.patient_id == patient_id)
        
        monthly_result = await self.db.execute(monthly_query)
        vaccinations_this_month = monthly_result.scalar()
        
        # Overdue vaccinations
        overdue_vaccinations = await self.get_overdue_vaccinations(patient_id)
        overdue_count = len(overdue_vaccinations)
        
        # Upcoming vaccinations (next 30 days)
        today = date.today()
        thirty_days_later = today.replace(day=today.day + 30) if today.day <= 28 else today.replace(month=today.month + 1, day=1)
        
        upcoming_query = select(func.count(Vaccination.id)).where(
            and_(
                Vaccination.next_due_date >= today,
                Vaccination.next_due_date <= thirty_days_later
            )
        )
        if patient_id:
            upcoming_query = upcoming_query.where(Vaccination.patient_id == patient_id)
        
        upcoming_result = await self.db.execute(upcoming_query)
        upcoming_count = upcoming_result.scalar()
        
        return {
            "total_vaccinations": total_vaccinations,
            "vaccinations_by_type": type_stats,
            "vaccinations_this_month": vaccinations_this_month,
            "overdue_vaccinations": overdue_count,
            "upcoming_vaccinations": upcoming_count
        }
    
    async def search_vaccinations(
        self,
        patient_id: Optional[int] = None,
        vaccine_name: Optional[str] = None,
        vaccine_type: Optional[str] = None,
        manufacturer: Optional[str] = None,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None
    ) -> List[VaccinationResponse]:
        """Search vaccinations with filters."""
        query = select(Vaccination)
        conditions = []
        
        if patient_id:
            conditions.append(Vaccination.patient_id == patient_id)
        
        if vaccine_name:
            conditions.append(Vaccination.vaccine_name.ilike(f"%{vaccine_name}%"))
        
        if vaccine_type:
            conditions.append(Vaccination.vaccine_type == vaccine_type)
        
        if manufacturer:
            conditions.append(Vaccination.manufacturer.ilike(f"%{manufacturer}%"))
        
        if date_from:
            conditions.append(Vaccination.administration_date >= date_from)
        
        if date_to:
            conditions.append(Vaccination.administration_date <= date_to)
        
        if conditions:
            query = query.where(and_(*conditions))
        
        query = query.order_by(Vaccination.administration_date.desc())
        
        result = await self.db.execute(query)
        vaccinations = result.scalars().all()
        
        return [VaccinationResponse.from_orm(vaccination) for vaccination in vaccinations]
