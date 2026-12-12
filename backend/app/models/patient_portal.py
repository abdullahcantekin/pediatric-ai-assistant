from datetime import datetime
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from app.core.database import Base


class ApprovedCarePlan(Base):
    __tablename__ = "approved_care_plans"

    id = Column(Integer, primary_key=True, index=True)
    consultation_id = Column(
        Integer,
        ForeignKey("consultations.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    patient_id = Column(
        Integer,
        ForeignKey("patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    doctor_notes = Column(Text, nullable=True)
    approved_medications = Column(JSON, nullable=False, default=list)
    contraindication_warnings = Column(JSON, nullable=False, default=list)
    home_warning_signs = Column(JSON, nullable=False, default=list)
    is_published = Column(Boolean, nullable=False, default=True)
    approved_at = Column(DateTime, default=datetime.utcnow)


class HomeCareLog(Base):
    __tablename__ = "home_care_logs"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(
        Integer,
        ForeignKey("patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    consultation_id = Column(
        Integer,
        ForeignKey("consultations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    log_type = Column(String(30), nullable=False)  # "temperature", "medication_given", "symptom_update"
    temperature_c = Column(Float, nullable=True)
    medication_name = Column(String(120), nullable=True)
    dose_slot = Column(String(30), nullable=True)  # "Sabah", "Öğle", "Akşam", "Gece"
    symptom_status = Column(String(30), nullable=True)  # "improving", "same", "worsening"
    is_urgent_flag = Column(Boolean, nullable=False, default=False)
    parent_note = Column(Text, nullable=True)
    recorded_at = Column(DateTime, default=datetime.utcnow)


class PortalMessage(Base):
    __tablename__ = "portal_messages"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(
        Integer,
        ForeignKey("patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    consultation_id = Column(
        Integer,
        ForeignKey("consultations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    message_text = Column(Text, nullable=False)
    is_urgent_flag = Column(Boolean, nullable=False, default=False)
    doctor_reply = Column(Text, nullable=True)
    replied_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
