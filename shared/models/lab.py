from sqlalchemy import Column, String, Integer, Text, ForeignKey, Enum, Boolean, DateTime, Date, Float, Numeric
from sqlalchemy.orm import relationship
from .base import BaseModel
import enum

class TestCategory(enum.Enum):
    HEMATOLOGY = "hematology"
    BIOCHEMISTRY = "biochemistry"
    MICROBIOLOGY = "microbiology"
    PATHOLOGY = "pathology"
    RADIOLOGY = "radiology"
    CARDIOLOGY = "cardiology"
    NEUROLOGY = "neurology"
    ENDOCRINOLOGY = "endocrinology"
    IMMUNOLOGY = "immunology"
    GENETICS = "genetics"
    TOXICOLOGY = "toxicology"
    URINALYSIS = "urinalysis"
    STOOL_ANALYSIS = "stool_analysis"
    OTHER = "other"

class TestStatus(enum.Enum):
    ORDERED = "ordered"
    SAMPLE_COLLECTED = "sample_collected"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    REJECTED = "rejected"

class TestPriority(enum.Enum):
    ROUTINE = "routine"
    STAT = "stat"
    URGENT = "urgent"
    CRITICAL = "critical"

class LabTest(BaseModel):
    __tablename__ = "lab_tests"
    
    test_code = Column(String(20), unique=True, index=True, nullable=False)
    test_name = Column(String(200), nullable=False)
    category = Column(Enum(TestCategory), nullable=False)
    description = Column(Text)
    sample_type = Column(String(100))  # e.g., "Blood", "Urine", "Swab"
    preparation_instructions = Column(Text)
    normal_range = Column(Text)
    cost = Column(Numeric(10, 2), nullable=False)
    turnaround_time_hours = Column(Integer)
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Relationships
    lab_results = relationship("LabResult", back_populates="test")
    
    def __repr__(self):
        return f"<LabTest(test_code={self.test_code}, name={self.test_name}, category={self.category.value})>"

class LabResult(BaseModel):
    __tablename__ = "lab_results"
    
    result_id = Column(String(50), unique=True, index=True, nullable=False)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    test_id = Column(Integer, ForeignKey("lab_tests.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("doctors.id"))
    ordered_date = Column(DateTime(timezone=True), nullable=False)
    sample_collected_date = Column(DateTime(timezone=True))
    completed_date = Column(DateTime(timezone=True))
    status = Column(Enum(TestStatus), default=TestStatus.ORDERED, nullable=False)
    priority = Column(Enum(TestPriority), default=TestPriority.ROUTINE, nullable=False)
    result_value = Column(Text)
    interpretation = Column(Text)
    abnormal_flag = Column(Boolean, default=False, nullable=False)
    technician_notes = Column(Text)
    pathologist_notes = Column(Text)
    report_file_path = Column(String(500))
    
    # Relationships
    patient = relationship("Patient", back_populates="lab_results")
    test = relationship("LabTest", back_populates="lab_results")
    doctor = relationship("Doctor")
    
    def __repr__(self):
        return f"<LabResult(result_id={self.result_id}, patient_id={self.patient_id}, status={self.status.value})>"

class LabResultReference(BaseModel):
    __tablename__ = "lab_result_references"
    
    test_id = Column(Integer, ForeignKey("lab_tests.id"), nullable=False)
    age_group = Column(String(50), nullable=False)
    gender = Column(String(20), nullable=False)
    min_value = Column(Numeric(10, 4))
    max_value = Column(Numeric(10, 4))
    unit = Column(String(50))
    reference_text = Column(Text)
    
    # Relationships
    test = relationship("LabTest")
    
    def __repr__(self):
        return f"<LabResultReference(test={self.test.test_name}, age_group={self.age_group}, range={self.min_value}-{self.max_value})>"
