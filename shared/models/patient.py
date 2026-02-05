from sqlalchemy import Column, String, Integer, Date, Text, ForeignKey, Enum, Boolean, Float
from sqlalchemy.orm import relationship
from .base import BaseModel
from datetime import date
import enum

class BloodType(enum.Enum):
    A_POSITIVE = "A+"
    A_NEGATIVE = "A-"
    B_POSITIVE = "B+"
    B_NEGATIVE = "B-"
    AB_POSITIVE = "AB+"
    AB_NEGATIVE = "AB-"
    O_POSITIVE = "O+"
    O_NEGATIVE = "O-"

class Gender(enum.Enum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"

class Patient(BaseModel):
    __tablename__ = "patients"
    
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
    
    # Relationships
    user = relationship("User", back_populates="patient_profile")
    appointments = relationship("Appointment", back_populates="patient")
    medical_records = relationship("MedicalRecord", back_populates="patient")
    bills = relationship("Billing", back_populates="patient")
    lab_results = relationship("LabResult", back_populates="patient")
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    @property
    def age(self):
        today = date.today()
        return today.year - self.date_of_birth.year - ((today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day))
    
    def __repr__(self):
        return f"<Patient(patient_id={self.patient_id}, name={self.full_name})>"
