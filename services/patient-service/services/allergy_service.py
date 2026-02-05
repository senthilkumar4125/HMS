from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from typing import List, Optional
from datetime import datetime
import structlog

from ..models import Allergy
from ..schemas import AllergyCreate, AllergyUpdate, AllergyResponse
from shared.exceptions import NotFoundError, ValidationError

logger = structlog.get_logger()

class AllergyService:
    """Allergy service for patient allergy management."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_allergy(self, allergy_data: AllergyCreate) -> AllergyResponse:
        """Create a new allergy."""
        # Check for duplicate active allergies
        existing_allergy = await self._get_active_allergy(
            allergy_data.patient_id, 
            allergy_data.allergen
        )
        if existing_allergy:
            raise ValidationError(f"Active allergy for '{allergy_data.allergen}' already exists")
        
        # Create allergy
        allergy = Allergy(
            patient_id=allergy_data.patient_id,
            allergen=allergy_data.allergen,
            allergy_type=allergy_data.allergy_type,
            severity=allergy_data.severity,
            reaction=allergy_data.reaction,
            onset_date=allergy_data.onset_date,
            notes=allergy_data.notes,
            is_active=allergy_data.is_active
        )
        
        self.db.add(allergy)
        await self.db.commit()
        await self.db.refresh(allergy)
        
        logger.info("Allergy created", allergy_id=allergy.id, patient_id=allergy.patient_id)
        
        return AllergyResponse.from_orm(allergy)
    
    async def get_allergy_by_id(self, allergy_id: int) -> Optional[AllergyResponse]:
        """Get allergy by ID."""
        allergy = await self._get_allergy_by_id(allergy_id)
        
        if not allergy:
            return None
        
        return AllergyResponse.from_orm(allergy)
    
    async def _get_allergy_by_id(self, allergy_id: int) -> Optional[Allergy]:
        """Internal method to get allergy by ID."""
        result = await self.db.execute(
            select(Allergy).where(Allergy.id == allergy_id)
        )
        return result.scalar_one_or_none()
    
    async def _get_active_allergy(self, patient_id: int, allergen: str) -> Optional[Allergy]:
        """Get active allergy for patient and allergen."""
        result = await self.db.execute(
            select(Allergy).where(
                and_(
                    Allergy.patient_id == patient_id,
                    Allergy.allergen == allergen,
                    Allergy.is_active == True
                )
            )
        )
        return result.scalar_one_or_none()
    
    async def get_patient_allergies(self, patient_id: int) -> List[AllergyResponse]:
        """Get all allergies for a patient."""
        result = await self.db.execute(
            select(Allergy)
            .where(Allergy.patient_id == patient_id)
            .order_by(Allergy.created_at.desc())
        )
        allergies = result.scalars().all()
        
        return [AllergyResponse.from_orm(allergy) for allergy in allergies]
    
    async def get_patient_active_allergies(self, patient_id: int) -> List[AllergyResponse]:
        """Get active allergies for a patient."""
        result = await self.db.execute(
            select(Allergy)
            .where(
                and_(
                    Allergy.patient_id == patient_id,
                    Allergy.is_active == True
                )
            )
            .order_by(Allergy.created_at.desc())
        )
        allergies = result.scalars().all()
        
        return [AllergyResponse.from_orm(allergy) for allergy in allergies]
    
    async def update_allergy(
        self,
        allergy_id: int,
        allergy_data: AllergyUpdate
    ) -> AllergyResponse:
        """Update allergy."""
        # Get allergy
        allergy = await self._get_allergy_by_id(allergy_id)
        if not allergy:
            raise NotFoundError(f"Allergy with ID {allergy_id} not found")
        
        # Update fields
        update_data = allergy_data.dict(exclude_unset=True)
        
        for field, value in update_data.items():
            if hasattr(allergy, field):
                setattr(allergy, field, value)
        
        allergy.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(allergy)
        
        logger.info("Allergy updated", allergy_id=allergy_id, updated_fields=list(update_data.keys()))
        
        return AllergyResponse.from_orm(allergy)
    
    async def delete_allergy(self, allergy_id: int) -> None:
        """Delete allergy (soft delete by deactivating)."""
        # Get allergy
        allergy = await self._get_allergy_by_id(allergy_id)
        if not allergy:
            raise NotFoundError(f"Allergy with ID {allergy_id} not found")
        
        # Soft delete (deactivate)
        allergy.is_active = False
        allergy.updated_at = datetime.utcnow()
        await self.db.commit()
        
        logger.info("Allergy deleted (soft)", allergy_id=allergy_id)
    
    async def get_allergy_stats(self, patient_id: Optional[int] = None) -> dict:
        """Get allergy statistics."""
        query = select(func.count(Allergy.id))
        
        if patient_id:
            query = query.where(Allergy.patient_id == patient_id)
        
        # Total allergies
        total_result = await self.db.execute(query)
        total_allergies = total_result.scalar()
        
        # Active allergies
        active_query = select(func.count(Allergy.id)).where(Allergy.is_active == True)
        if patient_id:
            active_query = active_query.where(Allergy.patient_id == patient_id)
        
        active_result = await self.db.execute(active_query)
        active_allergies = active_result.scalar()
        
        # Allergies by severity
        severity_stats = {}
        for severity in ['mild', 'moderate', 'severe', 'life_threatening']:
            severity_query = select(func.count(Allergy.id)).where(
                and_(
                    Allergy.severity == severity,
                    Allergy.is_active == True
                )
            )
            if patient_id:
                severity_query = severity_query.where(Allergy.patient_id == patient_id)
            
            severity_result = await self.db.execute(severity_query)
            severity_stats[severity] = severity_result.scalar()
        
        # Allergies by type
        type_stats = {}
        for allergy_type in ['drug', 'food', 'environmental', 'other']:
            type_query = select(func.count(Allergy.id)).where(
                and_(
                    Allergy.allergy_type == allergy_type,
                    Allergy.is_active == True
                )
            )
            if patient_id:
                type_query = type_query.where(Allergy.patient_id == patient_id)
            
            type_result = await self.db.execute(type_query)
            type_stats[allergy_type] = type_result.scalar()
        
        return {
            "total_allergies": total_allergies,
            "active_allergies": active_allergies,
            "allergies_by_severity": severity_stats,
            "allergies_by_type": type_stats
        }
    
    async def search_allergies(
        self,
        patient_id: Optional[int] = None,
        allergen: Optional[str] = None,
        severity: Optional[str] = None,
        allergy_type: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> List[AllergyResponse]:
        """Search allergies with filters."""
        query = select(Allergy)
        conditions = []
        
        if patient_id:
            conditions.append(Allergy.patient_id == patient_id)
        
        if allergen:
            conditions.append(Allergy.allergen.ilike(f"%{allergen}%"))
        
        if severity:
            conditions.append(Allergy.severity == severity)
        
        if allergy_type:
            conditions.append(Allergy.allergy_type == allergy_type)
        
        if is_active is not None:
            conditions.append(Allergy.is_active == is_active)
        
        if conditions:
            query = query.where(and_(*conditions))
        
        query = query.order_by(Allergy.created_at.desc())
        
        result = await self.db.execute(query)
        allergies = result.scalars().all()
        
        return [AllergyResponse.from_orm(allergy) for allergy in allergies]
