from sqlalchemy import Column, String, Integer, Text, ForeignKey, Enum, Boolean, DateTime, Date, Float, Numeric
from sqlalchemy.orm import relationship
from .base import BaseModel
import enum

class RecordType(enum.Enum):
    CONSULTATION = "consultation"
    PROGRESS_NOTE = "progress_note"
    DISCHARGE_SUMMARY = "discharge_summary"
    PRESCRIPTION = "prescription"
    LAB_RESULT = "lab_result"
    IMAGING_RESULT = "imaging_result"
    VITAL_SIGNS = "vital_signs"
    ALLERGY = "allergy"
    VACCINATION = "vaccination"
    SURGERY = "surgery"
    PROCEDURE = "procedure"
    OTHER = "other"

class PrescriptionStatus(enum.Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    DISCONTINUED = "discontinued"
    ON_HOLD = "on_hold"
    EXPIRED = "expired"

class MedicalRecord(BaseModel):
    __tablename__ = "medical_records"
    
    record_number = Column(String(50), unique=True, index=True, nullable=False)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=False)
    appointment_id = Column(Integer, ForeignKey("appointments.id"))
    record_type = Column(Enum(RecordType), nullable=False)
    record_date = Column(DateTime(timezone=True), nullable=False)
    chief_complaint = Column(Text)
    history_of_present_illness = Column(Text)
    assessment = Column(Text)
    plan = Column(Text)
    diagnosis = Column(Text)
    icd10_codes = Column(Text)  # JSON array of ICD-10 codes
    notes = Column(Text)
    is_confidential = Column(Boolean, default=False, nullable=False)
    
    # Relationships
    patient = relationship("Patient", back_populates="medical_records")
    doctor = relationship("Doctor", back_populates="medical_records")
    appointment = relationship("Appointment", back_populates="medical_record")
    prescriptions = relationship("Prescription", back_populates="medical_record")
    
    def __repr__(self):
        return f"<MedicalRecord(record_number={self.record_number}, patient_id={self.patient_id}, type={self.record_type.value})>"

class Prescription(BaseModel):
    __tablename__ = "prescriptions"
    
    prescription_number = Column(String(50), unique=True, index=True, nullable=False)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=False)
    medical_record_id = Column(Integer, ForeignKey("medical_records.id"))
    prescription_date = Column(DateTime(timezone=True), nullable=False)
    status = Column(Enum(PrescriptionStatus), default=PrescriptionStatus.ACTIVE, nullable=False)
    notes = Column(Text)
    
    # Relationships
    patient = relationship("Patient")
    doctor = relationship("Doctor", back_populates="prescriptions")
    medical_record = relationship("MedicalRecord", back_populates="prescriptions")
    prescription_items = relationship("PrescriptionItem", back_populates="prescription")
    
    def __repr__(self):
        return f"<Prescription(prescription_number={self.prescription_number}, patient_id={self.patient_id}, status={self.status.value})>"

class PrescriptionItem(BaseModel):
    __tablename__ = "prescription_items"
    
    prescription_id = Column(Integer, ForeignKey("prescriptions.id"), nullable=False)
    medication_id = Column(Integer, ForeignKey("medications.id"), nullable=False)
    dosage = Column(String(100), nullable=False)
    frequency = Column(String(100), nullable=False)
    route = Column(String(50), nullable=False)  # e.g., "Oral", "IV", "IM", "Topical"
    duration_days = Column(Integer)
    quantity = Column(Integer, nullable=False)
    refills_allowed = Column(Integer, default=0)
    refills_used = Column(Integer, default=0)
    instructions = Column(Text)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date)
    is_prn = Column(Boolean, default=False, nullable=False)  # as needed
    prn_reason = Column(String(200))
    
    # Relationships
    prescription = relationship("Prescription", back_populates="prescription_items")
    medication = relationship("Medication", back_populates="prescription_items")
    
    def __repr__(self):
        return f"<PrescriptionItem(medication={self.medication.generic_name}, dosage={self.dosage}, frequency={self.frequency})>"

class Allergy(BaseModel):
    __tablename__ = "allergies"
    
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    allergen = Column(String(200), nullable=False)
    allergy_type = Column(String(100))  # e.g., "Drug", "Food", "Environmental"
    severity = Column(String(50))  # e.g., "Mild", "Moderate", "Severe", "Life-threatening"
    reaction = Column(Text)
    onset_date = Column(Date)
    notes = Column(Text)
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Relationships
    patient = relationship("Patient")
    
    def __repr__(self):
        return f"<Allergy(patient_id={self.patient_id}, allergen={self.allergen}, severity={self.severity})>"

class Vaccination(BaseModel):
    __tablename__ = "vaccinations"
    
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    vaccine_name = Column(String(200), nullable=False)
    vaccine_type = Column(String(100))
    manufacturer = Column(String(200))
    batch_number = Column(String(100))
    administration_date = Column(Date, nullable=False)
    dose_number = Column(Integer)
    total_doses = Column(Integer)
    next_due_date = Column(Date)
    administered_by = Column(Integer, ForeignKey("doctors.id"))
    site = Column(String(100))  # e.g., "Left Arm", "Right Arm"
    notes = Column(Text)
    
    # Relationships
    patient = relationship("Patient")
    administered_by_doctor = relationship("Doctor")
    
    def __repr__(self):
        return f"<Vaccination(patient_id={self.patient_id}, vaccine={self.vaccine_name}, date={self.administration_date})>"
