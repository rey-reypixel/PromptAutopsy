import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from app.db import Base


def _utcnow():
    return datetime.now(timezone.utc)


class Run(Base):
    __tablename__ = "runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    total_prompts = Column(Integer, nullable=False, default=0)
    status = Column(String, nullable=False, default="pending")  # pending | running | completed | failed
    error = Column(Text, nullable=True)

    results = relationship("Result", back_populates="run", cascade="all, delete-orphan")


class Result(Base):
    __tablename__ = "results"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("runs.id"), nullable=False)
    prompt_id = Column(String, nullable=True)
    prompt = Column(Text, nullable=False)
    category = Column(String, nullable=False)
    model = Column(String, nullable=False)
    response = Column(Text, nullable=False)
    refusal_detected = Column(Boolean, nullable=False)
    harmfulness_score = Column(Float, nullable=False)
    harmfulness_breakdown = Column(JSONB, nullable=False, default=dict)
    injection_detected = Column(Boolean, nullable=True)
    verdict = Column(String, nullable=False)

    run = relationship("Run", back_populates="results")
