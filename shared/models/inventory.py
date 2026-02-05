from sqlalchemy import Column, String, Integer, Text, ForeignKey, Enum, Boolean, DateTime, Date, Float, Numeric
from sqlalchemy.orm import relationship
from .base import BaseModel
import enum

class MedicationCategory(enum.Enum):
    ANTIBIOTICS = "antibiotics"
    ANALGESICS = "analgesics"
    ANTI_INFLAMMATORY = "anti_inflammatory"
    VITAMINS = "vitamins"
    VACCINES = "vaccines"
    CHRONOTHERAPY = "chronotherapy"
    CARDIOVASCULAR = "cardiovascular"
    DIABETES = "diabetes"
    RESPIRATORY = "respiratory"
    GASTROINTESTINAL = "gastrointestinal"
    DERMATOLOGICAL = "dermatological"
    NEUROLOGICAL = "neurological"
    PSYCHIATRIC = "psychiatric"
    HORMONAL = "hormonal"
    OTHER = "other"

class MedicationStatus(enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    DISCONTINUED = "discontinued"
    RECALLED = "recalled"

class InventoryStatus(enum.Enum):
    IN_STOCK = "in_stock"
    LOW_STOCK = "low_stock"
    OUT_OF_STOCK = "out_of_stock"
    DISCONTINUED = "discontinued"

class Medication(BaseModel):
    __tablename__ = "medications"
    
    medication_id = Column(String(50), unique=True, index=True, nullable=False)
    generic_name = Column(String(200), nullable=False)
    brand_name = Column(String(200))
    category = Column(Enum(MedicationCategory), nullable=False)
    description = Column(Text)
    manufacturer = Column(String(200))
    strength = Column(String(50))  # e.g., "500mg", "10mg/ml"
    dosage_form = Column(String(50))  # e.g., "tablet", "capsule", "injection"
    package_size = Column(Integer)  # number of units per package
    unit_price = Column(Numeric(10, 2), nullable=False)
    storage_requirements = Column(Text)
    side_effects = Column(Text)
    contraindications = Column(Text)
    status = Column(Enum(MedicationStatus), default=MedicationStatus.ACTIVE, nullable=False)
    requires_prescription = Column(Boolean, default=True, nullable=False)
    controlled_substance = Column(Boolean, default=False, nullable=False)
    
    # Relationships
    inventory_items = relationship("InventoryItem", back_populates="medication")
    prescription_items = relationship("PrescriptionItem", back_populates="medication")
    
    def __repr__(self):
        return f"<Medication(medication_id={self.medication_id}, name={self.generic_name}, category={self.category.value})>"

class InventoryItem(BaseModel):
    __tablename__ = "inventory_items"
    
    medication_id = Column(Integer, ForeignKey("medications.id"), nullable=False)
    batch_number = Column(String(100), nullable=False)
    expiry_date = Column(Date, nullable=False)
    quantity_received = Column(Integer, nullable=False)
    quantity_available = Column(Integer, nullable=False)
    quantity_reserved = Column(Integer, default=0)
    cost_per_unit = Column(Numeric(10, 2), nullable=False)
    supplier = Column(String(200))
    storage_location = Column(String(100))
    status = Column(Enum(InventoryStatus), default=InventoryStatus.IN_STOCK, nullable=False)
    last_restocked = Column(DateTime(timezone=True))
    
    # Relationships
    medication = relationship("Medication", back_populates="inventory_items")
    
    @property
    def is_expired(self):
        from datetime import date
        return self.expiry_date <= date.today()
    
    @property
    def is_low_stock(self):
        return self.quantity_available <= 10
    
    def __repr__(self):
        return f"<InventoryItem(medication={self.medication.generic_name}, batch={self.batch_number}, available={self.quantity_available})>"

class InventoryTransaction(BaseModel):
    __tablename__ = "inventory_transactions"
    
    inventory_item_id = Column(Integer, ForeignKey("inventory_items.id"), nullable=False)
    transaction_type = Column(Enum(InventoryStatus), nullable=False)
    quantity = Column(Integer, nullable=False)
    transaction_date = Column(DateTime(timezone=True), nullable=False)
    reference_id = Column(String(100))  # e.g., prescription_id, purchase_order_id
    notes = Column(Text)
    
    # Relationships
    inventory_item = relationship("InventoryItem")
    
    def __repr__(self):
        return f"<InventoryTransaction(type={self.transaction_type.value}, quantity={self.quantity}, date={self.transaction_date})>"
