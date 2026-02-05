from sqlalchemy import Column, String, Integer, Text, ForeignKey, Enum, Boolean, DateTime, Date, Float, Numeric
from sqlalchemy.orm import relationship
from .base import BaseModel
import enum

class BillingStatus(enum.Enum):
    DRAFT = "draft"
    PENDING = "pending"
    PARTIALLY_PAID = "partially_paid"
    PAID = "paid"
    OVERDUE = "overdue"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"

class PaymentMethod(enum.Enum):
    CASH = "cash"
    CREDIT_CARD = "credit_card"
    DEBIT_CARD = "debit_card"
    BANK_TRANSFER = "bank_transfer"
    INSURANCE = "insurance"
    MOBILE_PAYMENT = "mobile_payment"
    ONLINE_PAYMENT = "online_payment"

class BillingType(enum.Enum):
    CONSULTATION = "consultation"
    PROCEDURE = "procedure"
    LAB_TEST = "lab_test"
    IMAGING = "imaging"
    MEDICATION = "medication"
    ROOM_CHARGE = "room_charge"
    EMERGENCY = "emergency"
    OTHER = "other"

class Billing(BaseModel):
    __tablename__ = "billing"
    
    invoice_number = Column(String(50), unique=True, index=True, nullable=False)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("doctors.id"))
    appointment_id = Column(Integer, ForeignKey("appointments.id"))
    billing_date = Column(Date, nullable=False)
    due_date = Column(Date, nullable=False)
    status = Column(Enum(BillingStatus), default=BillingStatus.DRAFT, nullable=False)
    subtotal = Column(Numeric(10, 2), nullable=False)
    tax_amount = Column(Numeric(10, 2), default=0.0)
    discount_amount = Column(Numeric(10, 2), default=0.0)
    total_amount = Column(Numeric(10, 2), nullable=False)
    paid_amount = Column(Numeric(10, 2), default=0.0)
    balance_amount = Column(Numeric(10, 2), nullable=False)
    payment_method = Column(Enum(PaymentMethod))
    insurance_claim_id = Column(String(100))
    notes = Column(Text)
    
    # Relationships
    patient = relationship("Patient", back_populates="bills")
    doctor = relationship("Doctor")
    appointment = relationship("Appointment", back_populates="billing")
    billing_items = relationship("BillingItem", back_populates="billing")
    payments = relationship("Payment", back_populates="billing")
    
    def __repr__(self):
        return f"<Billing(invoice_number={self.invoice_number}, patient_id={self.patient_id}, total={self.total_amount}, status={self.status.value})>"

class BillingItem(BaseModel):
    __tablename__ = "billing_items"
    
    billing_id = Column(Integer, ForeignKey("billing.id"), nullable=False)
    item_type = Column(Enum(BillingType), nullable=False)
    description = Column(String(500), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(10, 2), nullable=False)
    total_price = Column(Numeric(10, 2), nullable=False)
    
    # Relationships
    billing = relationship("Billing", back_populates="billing_items")
    
    def __repr__(self):
        return f"<BillingItem(description={self.description}, quantity={self.quantity}, total={self.total_price})>"

class Payment(BaseModel):
    __tablename__ = "payments"
    
    billing_id = Column(Integer, ForeignKey("billing.id"), nullable=False)
    payment_id = Column(String(50), unique=True, index=True, nullable=False)
    payment_date = Column(DateTime(timezone=True), nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    payment_method = Column(Enum(PaymentMethod), nullable=False)
    transaction_id = Column(String(100))
    payment_gateway = Column(String(100))
    notes = Column(Text)
    
    # Relationships
    billing = relationship("Billing", back_populates="payments")
    
    def __repr__(self):
        return f"<Payment(payment_id={self.payment_id}, amount={self.amount}, method={self.payment_method.value})>"
