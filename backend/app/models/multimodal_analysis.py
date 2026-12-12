from datetime import datetime
from sqlalchemy import Column, DateTime, ForeignKey, Integer, JSON, Text
from app.core.database import Base


class MultimodalAnalysis(Base):
    __tablename__ = "multimodal_analyses"

    id = Column(Integer, primary_key=True, index=True)
    consultation_id = Column(
        Integer,
        ForeignKey("consultations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    audio_files_count = Column(Integer, nullable=False, default=0)
    image_files_count = Column(Integer, nullable=False, default=0)
    audio_findings = Column(JSON, nullable=False, default=list)
    image_findings = Column(JSON, nullable=False, default=list)
    clinical_summary = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
