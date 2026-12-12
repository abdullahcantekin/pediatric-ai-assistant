from datetime import datetime
from sqlalchemy import Column, DateTime, ForeignKey, Integer, JSON, String
from app.core.database import Base


class CDSReport(Base):
    __tablename__ = "cds_reports"

    id = Column(Integer, primary_key=True, index=True)
    consultation_id = Column(
        Integer,
        ForeignKey("consultations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    patient_id = Column(
        Integer,
        ForeignKey("patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    pews_score = Column(Integer, nullable=True)
    triage_color = Column(String(20), nullable=False, default="Yeşil")
    clinical_risk = Column(String(50), nullable=False, default="Düşük Risk")
    report_payload = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
