from sqlalchemy import Column, String, Integer, Text, ForeignKey, Enum, Boolean, Float, DateTime
from sqlalchemy.orm import relationship
from .base import BaseModel
import enum

class DoctorSpecialization(enum.Enum):
    GENERAL_PRACTICE = "general_practice"
    CARDIOLOGY = "cardiology"
    NEUROLOGY = "neurology"
    PEDIATRICS = "pediatrics"
    ORTHOPEDICS = "orthopedics"
    DERMATOLOGY = "dermatology"
    PSYCHIATRY = "psychiatry"
    ONCOLOGY = "oncology"
    GYNECOLOGY = "gynecology"
    OPHTHALMOLOGY = "ophthalmology"
    ENDOCRINOLOGY = "endocrinology"
    GASTROENTEROLOGY = "gastroenterology"
    PULMONOLOGY = "pulmonology"
    NEPHROLOGY = "nephrology"
    UROLOGY = "urology"
    ANESTHESIOLOGY = "anesthesiology"
    RADIOLOGY = "radiology"
    PATHOLOGY = "pathology"
    SURGERY = "surgery"
    EMERGENCY_MEDICINE = "emergency_medicine"

class DoctorStatus(enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ON_LEAVE = "on_leave"
    RETIRED = "retired"

class Doctor(BaseModel):
    __tablename__ = "doctors"
    
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    doctor_id = Column(String(20), unique=True, index=True, nullable=False)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    specialization = Column(Enum(DoctorSpecialization), nullable=False)
    license_number = Column(String(100), unique=True, nullable=False)
    phone = Column(String(20), nullable=False)
    email = Column(String(255))
    department = Column(String(100))
    room_number = Column(String(20))
    consultation_fee = Column(Float, default=0.0)
    experience_years = Column(Integer)
    education = Column(Text)
    certifications = Column(Text)
    bio = Column(Text)
    status = Column(Enum(DoctorStatus), default=DoctorStatus.ACTIVE, nullable=False)
    is_available = Column(Boolean, default=True, nullable=False)
    rating = Column(Float, default=0.0)
    total_patients = Column(Integer, default=0)
    
    # Relationships
    user = relationship("User", back_populates="doctor_profile")
    appointments = relationship("Appointment", back_populates="doctor")
    medical_records = relationship("MedicalRecord", back_populates="doctor")
    prescriptions = relationship("Prescription", back_populates="doctor")
    
    @property
    def full_name(self):
        return f"Dr. {self.first_name} {self.last_name}"
    
    def __repr__(self):
        return f"<Doctor(doctor_id={self.doctor_id}, name={self.full_name}, specialization={self.specialization.value})>"
