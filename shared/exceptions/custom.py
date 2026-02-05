from fastapi import HTTPException, status
from typing import Any, Dict, Optional

class HMSException(Exception):
    """Base exception for Hospital Management System."""
    
    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)

class AuthenticationError(HMSException):
    """Authentication related errors."""
    
    def __init__(self, message: str = "Authentication failed", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
            details=details
        )

class AuthorizationError(HMSException):
    """Authorization related errors."""
    
    def __init__(self, message: str = "Access denied", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_403_FORBIDDEN,
            details=details
        )

class ValidationError(HMSException):
    """Validation related errors."""
    
    def __init__(self, message: str = "Validation failed", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            details=details
        )

class NotFoundError(HMSException):
    """Resource not found errors."""
    
    def __init__(self, message: str = "Resource not found", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
            details=details
        )

class ConflictError(HMSException):
    """Conflict errors (e.g., duplicate resources)."""
    
    def __init__(self, message: str = "Resource conflict", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_409_CONFLICT,
            details=details
        )

class RateLimitError(HMSException):
    """Rate limiting errors."""
    
    def __init__(self, message: str = "Rate limit exceeded", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            details=details
        )

class DatabaseError(HMSException):
    """Database related errors."""
    
    def __init__(self, message: str = "Database operation failed", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            details=details
        )

class ExternalServiceError(HMSException):
    """External service integration errors."""
    
    def __init__(self, message: str = "External service error", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_502_BAD_GATEWAY,
            details=details
        )

class BusinessLogicError(HMSException):
    """Business logic validation errors."""
    
    def __init__(self, message: str = "Business rule violation", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            details=details
        )

class PatientError(HMSException):
    """Patient related errors."""
    
    def __init__(self, message: str = "Patient operation failed", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            details=details
        )

class DoctorError(HMSException):
    """Doctor related errors."""
    
    def __init__(self, message: str = "Doctor operation failed", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            details=details
        )

class AppointmentError(HMSException):
    """Appointment related errors."""
    
    def __init__(self, message: str = "Appointment operation failed", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            details=details
        )

class BillingError(HMSException):
    """Billing related errors."""
    
    def __init__(self, message: str = "Billing operation failed", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            details=details
        )

class InventoryError(HMSException):
    """Inventory related errors."""
    
    def __init__(self, message: str = "Inventory operation failed", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            details=details
        )

class LabError(HMSException):
    """Laboratory related errors."""
    
    def __init__(self, message: str = "Lab operation failed", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            details=details
        )

class AdmissionError(HMSException):
    """Admission related errors."""
    
    def __init__(self, message: str = "Admission operation failed", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            details=details
        )

# Specific business rule exceptions
class DuplicateEmailError(ConflictError):
    def __init__(self, email: str):
        super().__init__(
            message=f"Email {email} already exists",
            details={"field": "email", "value": email}
        )

class DuplicatePatientIdError(ConflictError):
    def __init__(self, patient_id: str):
        super().__init__(
            message=f"Patient ID {patient_id} already exists",
            details={"field": "patient_id", "value": patient_id}
        )

class DuplicateDoctorIdError(ConflictError):
    def __init__(self, doctor_id: str):
        super().__init__(
            message=f"Doctor ID {doctor_id} already exists",
            details={"field": "doctor_id", "value": doctor_id}
        )

class InvalidAppointmentTimeError(BusinessLogicError):
    def __init__(self, message: str = "Invalid appointment time"):
        super().__init__(message=message)

class DoctorNotAvailableError(BusinessLogicError):
    def __init__(self, doctor_id: int, time_slot: str):
        super().__init__(
            message=f"Doctor {doctor_id} is not available at {time_slot}",
            details={"doctor_id": doctor_id, "time_slot": time_slot}
        )

class InsufficientInventoryError(BusinessLogicError):
    def __init__(self, medication_id: int, requested: int, available: int):
        super().__init__(
            message=f"Insufficient inventory. Requested: {requested}, Available: {available}",
            details={
                "medication_id": medication_id,
                "requested": requested,
                "available": available
            }
        )

class BedNotAvailableError(BusinessLogicError):
    def __init__(self, ward_type: str):
        super().__init__(
            message=f"No available beds in {ward_type} ward",
            details={"ward_type": ward_type}
        )

class InvalidMedicalRecordError(BusinessLogicError):
    def __init__(self, message: str = "Invalid medical record data"):
        super().__init__(message=message)

class ExpiredMedicationError(BusinessLogicError):
    def __init__(self, medication_id: int, batch_number: str):
        super().__init__(
            message=f"Medication {medication_id} (batch {batch_number}) has expired",
            details={"medication_id": medication_id, "batch_number": batch_number}
        )
