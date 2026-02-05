from sqlalchemy import Column, String, Integer, Text, ForeignKey, Enum, Boolean, DateTime, Date
from sqlalchemy.orm import relationship
from .base import BaseModel
import enum

class AppointmentStatus(enum.Enum):
    SCHEDULED = "scheduled"
    CONFIRMED = "confirmed"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"
    RESCHEDULED = "rescheduled"

class AppointmentType(enum.Enum):
    CONSULTATION = "consultation"
    FOLLOW_UP = "follow_up"
    EMERGENCY = "emergency"
    SURGERY = "surgery"
    LAB_TEST = "lab_test"
    IMAGING = "imaging"
    VACCINATION = "vaccination"
    TELEmedicine = "telemedicine"

class AppointmentPriority(enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"

class Appointment(BaseModel):
    __tablename__ = "appointments"
    
    appointment_id = Column(String(20), unique=True, index=True, nullable=False)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=False)
    appointment_date = Column(Date, nullable=False)
    start_time = Column(DateTime(timezone=True), nullable=False)
    end_time = Column(DateTime(timezone=True), nullable=False)
    duration_minutes = Column(Integer, nullable=False)
    appointment_type = Column(Enum(AppointmentType), nullable=False)
    status = Column(Enum(AppointmentStatus), default=AppointmentStatus.SCHEDULED, nullable=False)
    priority = Column(Enum(AppointmentPriority), default=AppointmentPriority.MEDIUM, nullable=False)
    reason_for_visit = Column(Text)
    symptoms = Column(Text)
    notes = Column(Text)
    is_telemedicine = Column(Boolean, default=False, nullable=False)
    meeting_link = Column(String(500))
    reminder_sent = Column(Boolean, default=False, nullable=False)
    cancellation_reason = Column(Text)
    rescheduled_from = Column(Integer, ForeignKey("appointments.id"))
    
    # Relationships
    patient = relationship("Patient", back_populates="appointments")
    doctor = relationship("Doctor", back_populates="appointments")
    medical_record = relationship("MedicalRecord", back_populates="appointment", uselist=False)
    billing = relationship("Billing", back_populates="appointment", uselist=False)
    
    def __repr__(self):
        return f"<Appointment(appointment_id={self.appointment_id}, patient_id={self.patient_id}, doctor_id={self.doctor_id}, status={self.status.value})>"
