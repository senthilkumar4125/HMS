from sqlalchemy import Column, String, Integer, Text, ForeignKey, Enum, Boolean, DateTime, Date, Float, Numeric
from sqlalchemy.orm import relationship
from .base import BaseModel
import enum

class WardType(enum.Enum):
    GENERAL = "general"
    PRIVATE = "private"
    SEMI_PRIVATE = "semi_private"
    ICU = "icu"
    NICU = "nicu"
    PICU = "picu"
    MATERNITY = "maternity"
    ISOLATION = "isolation"
    EMERGENCY = "emergency"
    OPERATING_THEATER = "operating_theater"

class AdmissionStatus(enum.Enum):
    ADMITTED = "admitted"
    UNDER_OBSERVATION = "under_observation"
    IN_SURGERY = "in_surgery"
    RECOVERING = "recovering"
    DISCHARGED = "discharged"
    TRANSFERRED = "transferred"
    EXPIRED = "expired"

class AdmissionPriority(enum.Enum):
    ROUTINE = "routine"
    URGENT = "urgent"
    EMERGENCY = "emergency"
    CRITICAL = "critical"

class Bed(BaseModel):
    __tablename__ = "beds"
    
    bed_number = Column(String(20), unique=True, index=True, nullable=False)
    ward_type = Column(Enum(WardType), nullable=False)
    floor = Column(Integer, nullable=False)
    room_number = Column(String(20))
    is_occupied = Column(Boolean, default=False, nullable=False)
    is_maintenance = Column(Boolean, default=False, nullable=False)
    bed_type = Column(String(50))  # e.g., "Standard", "Electric", "Bariatric"
    hourly_rate = Column(Numeric(10, 2), default=0.0)
    daily_rate = Column(Numeric(10, 2), default=0.0)
    equipment = Column(Text)  # JSON string of equipment available
    
    # Relationships
    admissions = relationship("Admission", back_populates="bed")
    
    def __repr__(self):
        return f"<Bed(bed_number={self.bed_number}, ward={self.ward_type.value}, occupied={self.is_occupied})>"

class Admission(BaseModel):
    __tablename__ = "admissions"
    
    admission_number = Column(String(50), unique=True, index=True, nullable=False)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    bed_id = Column(Integer, ForeignKey("beds.id"))
    admitting_doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=False)
    admission_date = Column(DateTime(timezone=True), nullable=False)
    discharge_date = Column(DateTime(timezone=True))
    status = Column(Enum(AdmissionStatus), default=AdmissionStatus.ADMITTED, nullable=False)
    priority = Column(Enum(AdmissionPriority), default=AdmissionPriority.ROUTINE, nullable=False)
    diagnosis = Column(Text)
    admission_reason = Column(Text)
    treatment_plan = Column(Text)
    allergies = Column(Text)
    emergency_contact_notified = Column(Boolean, default=False, nullable=False)
    insurance_approved = Column(Boolean, default=False, nullable=False)
    discharge_instructions = Column(Text)
    follow_up_instructions = Column(Text)
    
    # Relationships
    patient = relationship("Patient")
    bed = relationship("Bed", back_populates="admissions")
    admitting_doctor = relationship("Doctor")
    vital_signs = relationship("VitalSigns", back_populates="admission")
    medication_administrations = relationship("MedicationAdministration", back_populates="admission")
    
    @property
    def length_of_stay_days(self):
        if self.discharge_date:
            return (self.discharge_date - self.admission_date).days
        from datetime import datetime
        return (datetime.utcnow() - self.admission_date).days
    
    def __repr__(self):
        return f"<Admission(admission_number={self.admission_number}, patient_id={self.patient_id}, status={self.status.value})>"

class VitalSigns(BaseModel):
    __tablename__ = "vital_signs"
    
    admission_id = Column(Integer, ForeignKey("admissions.id"), nullable=False)
    recorded_by = Column(Integer, ForeignKey("doctors.id"))
    recorded_at = Column(DateTime(timezone=True), nullable=False)
    temperature = Column(Float)  # Celsius
    blood_pressure_systolic = Column(Integer)
    blood_pressure_diastolic = Column(Integer)
    heart_rate = Column(Integer)  # bpm
    respiratory_rate = Column(Integer)  # breaths per minute
    oxygen_saturation = Column(Float)  # percentage
    blood_glucose = Column(Float)  # mg/dL
    weight = Column(Float)  # kg
    height = Column(Float)  # cm
    pain_scale = Column(Integer)  # 0-10
    notes = Column(Text)
    
    # Relationships
    admission = relationship("Admission", back_populates="vital_signs")
    recorded_by_doctor = relationship("Doctor")
    
    def __repr__(self):
        return f"<VitalSigns(admission_id={self.admission_id}, recorded_at={self.recorded_at}, temp={self.temperature})>"

class MedicationAdministration(BaseModel):
    __tablename__ = "medication_administrations"
    
    admission_id = Column(Integer, ForeignKey("admissions.id"), nullable=False)
    medication_id = Column(Integer, ForeignKey("medications.id"), nullable=False)
    administered_by = Column(Integer, ForeignKey("doctors.id"), nullable=False)
    scheduled_time = Column(DateTime(timezone=True), nullable=False)
    administered_time = Column(DateTime(timezone=True))
    dosage = Column(String(50), nullable=False)
    route = Column(String(50))  # e.g., "Oral", "IV", "IM"
    frequency = Column(String(50))
    status = Column(Enum(AdmissionStatus), default=AdmissionStatus.ADMITTED, nullable=False)
    notes = Column(Text)
    
    # Relationships
    admission = relationship("Admission", back_populates="medication_administrations")
    medication = relationship("Medication")
    administered_by_doctor = relationship("Doctor")
    
    def __repr__(self):
        return f"<MedicationAdministration(admission_id={self.admission_id}, medication={self.medication.generic_name}, status={self.status.value})>"
