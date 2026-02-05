from sqlalchemy import Column, String, Integer, Text, ForeignKey, Enum, Boolean, Float, Date, DateTime
from sqlalchemy.orm import relationship
from .database import Base
from shared.models.patient import Patient, BloodType, Gender
from shared.models.medical_record import MedicalRecord, Prescription, Allergy, Vaccination
from shared.models.user import User
import enum

class Patient(Base):
    __tablename__ = "patients"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    patient_id = Column(String(20), unique=True, index=True, nullable=False)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    date_of_birth = Column(Date, nullable=False)
    gender = Column(Enum(Gender), nullable=False)
    blood_type = Column(Enum(BloodType))
    phone = Column(String(20), nullable=False)
    email = Column(String(255))
    address = Column(Text)
    emergency_contact_name = Column(String(255))
    emergency_contact_phone = Column(String(20))
    allergies = Column(Text)
    medical_history = Column(Text)
    current_medications = Column(Text)
    insurance_provider = Column(String(255))
    insurance_policy_number = Column(String(100))
    height = Column(Float)  # in cm
    weight = Column(Float)  # in kg
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default="now()", nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default="now()", nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="patient_profile")
    medical_records = relationship("MedicalRecord", back_populates="patient")
    allergies_list = relationship("Allergy", back_populates="patient")
    vaccinations = relationship("Vaccination", back_populates="patient")
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    @property
    def age(self):
        from datetime import date
        today = date.today()
        return today.year - self.date_of_birth.year - ((today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day))
    
    def __repr__(self):
        return f"<Patient(patient_id={self.patient_id}, name={self.full_name})>"

class MedicalRecord(Base):
    __tablename__ = "medical_records"
    
    id = Column(Integer, primary_key=True, index=True)
    record_number = Column(String(50), unique=True, index=True, nullable=False)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=False)
    appointment_id = Column(Integer, ForeignKey("appointments.id"))
    record_type = Column(String(50), nullable=False)
    record_date = Column(DateTime(timezone=True), nullable=False)
    chief_complaint = Column(Text)
    history_of_present_illness = Column(Text)
    assessment = Column(Text)
    plan = Column(Text)
    diagnosis = Column(Text)
    icd10_codes = Column(Text)  # JSON array of ICD-10 codes
    notes = Column(Text)
    is_confidential = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default="now()", nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default="now()", nullable=False)
    
    # Relationships
    patient = relationship("Patient", back_populates="medical_records")
    doctor = relationship("Doctor")
    appointment = relationship("Appointment")
    prescriptions = relationship("Prescription", back_populates="medical_record")
    
    def __repr__(self):
        return f"<MedicalRecord(record_number={self.record_number}, patient_id={self.patient_id}, type={self.record_type})>"

class Allergy(Base):
    __tablename__ = "allergies"
    
    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    allergen = Column(String(200), nullable=False)
    allergy_type = Column(String(100))  # e.g., "Drug", "Food", "Environmental"
    severity = Column(String(50))  # e.g., "Mild", "Moderate", "Severe", "Life-threatening"
    reaction = Column(Text)
    onset_date = Column(Date)
    notes = Column(Text)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default="now()", nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default="now()", nullable=False)
    
    # Relationships
    patient = relationship("Patient", back_populates="allergies_list")
    
    def __repr__(self):
        return f"<Allergy(patient_id={self.patient_id}, allergen={self.allergen}, severity={self.severity})>"

class Vaccination(Base):
    __tablename__ = "vaccinations"
    
    id = Column(Integer, primary_key=True, index=True)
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
    created_at = Column(DateTime(timezone=True), server_default="now()", nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default="now()", nullable=False)
    
    # Relationships
    patient = relationship("Patient", back_populates="vaccinations")
    administered_by_doctor = relationship("Doctor")
    
    def __repr__(self):
        return f"<Vaccination(patient_id={self.patient_id}, vaccine={self.vaccine_name}, date={self.administration_date})>"
