from sqlalchemy import Column, String, Integer, Text, ForeignKey, Enum, Boolean, Float, DateTime, Date, Time
from sqlalchemy.orm import relationship
from .database import Base
from shared.models.doctor import Doctor, DoctorSpecialization, DoctorStatus
import enum

class Doctor(Base):
    __tablename__ = "doctors"
    
    id = Column(Integer, primary_key=True, index=True)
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
    created_at = Column(DateTime(timezone=True), server_default="now()", nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default="now()", nullable=False)
    
    # Relationships
    schedules = relationship("DoctorSchedule", back_populates="doctor")
    
    @property
    def full_name(self):
        return f"Dr. {self.first_name} {self.last_name}"
    
    def __repr__(self):
        return f"<Doctor(doctor_id={self.doctor_id}, name={self.full_name}, specialization={self.specialization.value})>"

class DayOfWeek(enum.Enum):
    MONDAY = "monday"
    TUESDAY = "tuesday"
    WEDNESDAY = "wednesday"
    THURSDAY = "thursday"
    FRIDAY = "friday"
    SATURDAY = "saturday"
    SUNDAY = "sunday"

class DoctorSchedule(Base):
    __tablename__ = "doctor_schedules"
    
    id = Column(Integer, primary_key=True, index=True)
    doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=False)
    day_of_week = Column(Enum(DayOfWeek), nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    is_available = Column(Boolean, default=True, nullable=False)
    max_appointments = Column(Integer, default=10)
    consultation_duration = Column(Integer, default=30)  # minutes
    created_at = Column(DateTime(timezone=True), server_default="now()", nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default="now()", nullable=False)
    
    # Relationships
    doctor = relationship("Doctor", back_populates="schedules")
    
    def __repr__(self):
        return f"<DoctorSchedule(doctor_id={self.doctor_id}, day={self.day_of_week.value}, time={self.start_time}-{self.end_time})>"

class DoctorAvailability(Base):
    __tablename__ = "doctor_availability"
    
    id = Column(Integer, primary_key=True, index=True)
    doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=False)
    date = Column(Date, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    is_available = Column(Boolean, default=True, nullable=False)
    reason = Column(Text)  # Reason for unavailability (e.g., vacation, conference)
    created_at = Column(DateTime(timezone=True), server_default="now()", nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default="now()", nullable=False)
    
    # Relationships
    doctor = relationship("Doctor")
    
    def __repr__(self):
        return f"<DoctorAvailability(doctor_id={self.doctor_id}, date={self.date}, available={self.is_available})>"
