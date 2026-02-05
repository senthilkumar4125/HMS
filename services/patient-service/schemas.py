from pydantic import BaseModel, Field, validator, EmailStr
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from enum import Enum

class BloodType(str, Enum):
    A_POSITIVE = "A+"
    A_NEGATIVE = "A-"
    B_POSITIVE = "B+"
    B_NEGATIVE = "B-"
    AB_POSITIVE = "AB+"
    AB_NEGATIVE = "AB-"
    O_POSITIVE = "O+"
    O_NEGATIVE = "O-"

class Gender(str, Enum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"

class AllergySeverity(str, Enum):
    MILD = "mild"
    MODERATE = "moderate"
    SEVERE = "severe"
    LIFE_THREATENING = "life_threatening"

class AllergyType(str, Enum):
    DRUG = "drug"
    FOOD = "food"
    ENVIRONMENTAL = "environmental"
    OTHER = "other"

# Base schemas
class BaseSchema(BaseModel):
    class Config:
        from_attributes = True

# Patient schemas
class PatientBase(BaseSchema):
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    date_of_birth: date
    gender: Gender
    blood_type: Optional[BloodType] = None
    phone: str = Field(..., min_length=10, max_length=20)
    email: Optional[EmailStr] = None
    address: Optional[str] = Field(None, max_length=500)
    emergency_contact_name: Optional[str] = Field(None, max_length=255)
    emergency_contact_phone: Optional[str] = Field(None, max_length=20)
    allergies: Optional[str] = Field(None, max_length=1000)
    medical_history: Optional[str] = Field(None, max_length=2000)
    current_medications: Optional[str] = Field(None, max_length=1000)
    insurance_provider: Optional[str] = Field(None, max_length=255)
    insurance_policy_number: Optional[str] = Field(None, max_length=100)
    height: Optional[float] = Field(None, ge=50, le=250)  # cm
    weight: Optional[float] = Field(None, ge=1, le=500)  # kg

class PatientCreate(PatientBase):
    user_id: int
    patient_id: str = Field(..., min_length=3, max_length=20)
    
    @validator('patient_id')
    def validate_patient_id(cls, v):
        if not v.isalnum():
            raise ValueError('Patient ID must contain only alphanumeric characters')
        return v
    
    @validator('phone')
    def validate_phone(cls, v):
        # Remove any non-digit characters for validation
        digits = ''.join(filter(str.isdigit, v))
        if len(digits) < 10:
            raise ValueError('Phone number must contain at least 10 digits')
        return v

class PatientUpdate(BaseSchema):
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    phone: Optional[str] = Field(None, min_length=10, max_length=20)
    email: Optional[EmailStr] = None
    address: Optional[str] = Field(None, max_length=500)
    emergency_contact_name: Optional[str] = Field(None, max_length=255)
    emergency_contact_phone: Optional[str] = Field(None, max_length=20)
    allergies: Optional[str] = Field(None, max_length=1000)
    medical_history: Optional[str] = Field(None, max_length=2000)
    current_medications: Optional[str] = Field(None, max_length=1000)
    insurance_provider: Optional[str] = Field(None, max_length=255)
    insurance_policy_number: Optional[str] = Field(None, max_length=100)
    height: Optional[float] = Field(None, ge=50, le=250)
    weight: Optional[float] = Field(None, ge=1, le=500)
    is_active: Optional[bool] = None

class PatientResponse(PatientBase):
    id: int
    user_id: int
    patient_id: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    @property
    def age(self):
        today = date.today()
        return today.year - self.date_of_birth.year - ((today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day))

class PatientListResponse(BaseSchema):
    patients: List[PatientResponse]
    total: int
    page: int
    size: int

class PatientSummary(BaseSchema):
    id: int
    patient_id: str
    first_name: str
    last_name: str
    date_of_birth: date
    gender: Gender
    phone: str
    blood_type: Optional[BloodType]
    is_active: bool

# Medical Record schemas
class MedicalRecordBase(BaseSchema):
    record_type: str = Field(..., min_length=1, max_length=50)
    chief_complaint: Optional[str] = Field(None, max_length=500)
    history_of_present_illness: Optional[str] = Field(None, max_length=2000)
    assessment: Optional[str] = Field(None, max_length=2000)
    plan: Optional[str] = Field(None, max_length=2000)
    diagnosis: Optional[str] = Field(None, max_length=1000)
    icd10_codes: Optional[str] = Field(None, max_length=500)  # JSON string
    notes: Optional[str] = Field(None, max_length=2000)
    is_confidential: bool = False

class MedicalRecordCreate(MedicalRecordBase):
    patient_id: int
    doctor_id: int
    appointment_id: Optional[int] = None
    record_number: str = Field(..., min_length=1, max_length=50)
    record_date: datetime

class MedicalRecordUpdate(BaseSchema):
    record_type: Optional[str] = Field(None, min_length=1, max_length=50)
    chief_complaint: Optional[str] = Field(None, max_length=500)
    history_of_present_illness: Optional[str] = Field(None, max_length=2000)
    assessment: Optional[str] = Field(None, max_length=2000)
    plan: Optional[str] = Field(None, max_length=2000)
    diagnosis: Optional[str] = Field(None, max_length=1000)
    icd10_codes: Optional[str] = Field(None, max_length=500)
    notes: Optional[str] = Field(None, max_length=2000)
    is_confidential: Optional[bool] = None

class MedicalRecordResponse(MedicalRecordBase):
    id: int
    record_number: str
    patient_id: int
    doctor_id: int
    appointment_id: Optional[int]
    record_date: datetime
    created_at: datetime
    updated_at: datetime

class MedicalRecordListResponse(BaseSchema):
    records: List[MedicalRecordResponse]
    total: int
    page: int
    size: int

# Allergy schemas
class AllergyBase(BaseSchema):
    allergen: str = Field(..., min_length=1, max_length=200)
    allergy_type: Optional[AllergyType] = None
    severity: Optional[AllergySeverity] = None
    reaction: Optional[str] = Field(None, max_length=1000)
    onset_date: Optional[date] = None
    notes: Optional[str] = Field(None, max_length=500)
    is_active: bool = True

class AllergyCreate(AllergyBase):
    patient_id: int

class AllergyUpdate(BaseSchema):
    allergen: Optional[str] = Field(None, min_length=1, max_length=200)
    allergy_type: Optional[AllergyType] = None
    severity: Optional[AllergySeverity] = None
    reaction: Optional[str] = Field(None, max_length=1000)
    onset_date: Optional[date] = None
    notes: Optional[str] = Field(None, max_length=500)
    is_active: Optional[bool] = None

class AllergyResponse(AllergyBase):
    id: int
    patient_id: int
    created_at: datetime
    updated_at: datetime

class AllergyListResponse(BaseSchema):
    allergies: List[AllergyResponse]
    total: int

# Vaccination schemas
class VaccinationBase(BaseSchema):
    vaccine_name: str = Field(..., min_length=1, max_length=200)
    vaccine_type: Optional[str] = Field(None, max_length=100)
    manufacturer: Optional[str] = Field(None, max_length=200)
    batch_number: Optional[str] = Field(None, max_length=100)
    administration_date: date
    dose_number: Optional[int] = Field(None, ge=1)
    total_doses: Optional[int] = Field(None, ge=1)
    next_due_date: Optional[date] = None
    site: Optional[str] = Field(None, max_length=100)
    notes: Optional[str] = Field(None, max_length=500)

class VaccinationCreate(VaccinationBase):
    patient_id: int
    administered_by: Optional[int] = None

class VaccinationUpdate(BaseSchema):
    vaccine_name: Optional[str] = Field(None, min_length=1, max_length=200)
    vaccine_type: Optional[str] = Field(None, max_length=100)
    manufacturer: Optional[str] = Field(None, max_length=200)
    batch_number: Optional[str] = Field(None, max_length=100)
    administration_date: Optional[date] = None
    dose_number: Optional[int] = Field(None, ge=1)
    total_doses: Optional[int] = Field(None, ge=1)
    next_due_date: Optional[date] = None
    administered_by: Optional[int] = None
    site: Optional[str] = Field(None, max_length=100)
    notes: Optional[str] = Field(None, max_length=500)

class VaccinationResponse(VaccinationBase):
    id: int
    patient_id: int
    administered_by: Optional[int]
    created_at: datetime
    updated_at: datetime

class VaccinationListResponse(BaseSchema):
    vaccinations: List[VaccinationResponse]
    total: int

# Patient search and filtering
class PatientSearchRequest(BaseSchema):
    query: Optional[str] = Field(None, max_length=100)
    patient_id: Optional[str] = Field(None, max_length=20)
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[EmailStr] = None
    gender: Optional[Gender] = None
    blood_type: Optional[BloodType] = None
    is_active: Optional[bool] = None
    date_of_birth_from: Optional[date] = None
    date_of_birth_to: Optional[date] = None

# Patient statistics
class PatientStatsResponse(BaseSchema):
    total_patients: int
    active_patients: int
    patients_by_gender: Dict[str, int]
    patients_by_blood_type: Dict[str, int]
    average_age: float
    age_distribution: Dict[str, int]
    new_patients_this_month: int
    patients_with_allergies: int
    patients_with_vaccinations: int

# Medical record search
class MedicalRecordSearchRequest(BaseSchema):
    patient_id: Optional[int] = None
    doctor_id: Optional[int] = None
    record_type: Optional[str] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    is_confidential: Optional[bool] = None
    diagnosis: Optional[str] = None

# Patient dashboard data
class PatientDashboardResponse(BaseSchema):
    patient: PatientResponse
    recent_medical_records: List[MedicalRecordResponse]
    active_allergies: List[AllergyResponse]
    upcoming_vaccinations: List[VaccinationResponse]
    vital_signs_summary: Optional[Dict[str, Any]]
