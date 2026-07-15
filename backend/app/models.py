from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, Text, DateTime, ForeignKey,
    Enum as SAEnum, Boolean, Float,
)
from sqlalchemy.orm import relationship
import enum
import uuid

from app.database import Base


def gen_uuid() -> str:
    return str(uuid.uuid4())


# ─────────────────────────────────────────────
# Enumerations
# ─────────────────────────────────────────────

class SpecialtyEnum(str, enum.Enum):
    CARDIOLOGY = "Cardiology"
    ONCOLOGY = "Oncology"
    NEUROLOGY = "Neurology"
    ENDOCRINOLOGY = "Endocrinology"
    GENERAL_PRACTICE = "General Practice"
    PSYCHIATRY = "Psychiatry"
    PULMONOLOGY = "Pulmonology"
    RHEUMATOLOGY = "Rheumatology"
    OTHER = "Other"


class InteractionTypeEnum(str, enum.Enum):
    IN_PERSON_VISIT = "In-Person Visit"
    VIRTUAL_MEETING = "Virtual Meeting"
    PHONE_CALL = "Phone Call"
    EMAIL = "Email"
    CONFERENCE = "Conference"
    LUNCH_AND_LEARN = "Lunch & Learn"
    OTHER = "Other"


class InteractionStatusEnum(str, enum.Enum):
    DRAFT = "draft"
    LOGGED = "logged"
    FOLLOW_UP_SCHEDULED = "follow_up_scheduled"
    CLOSED = "closed"


class SentimentEnum(str, enum.Enum):
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"
    MIXED = "mixed"


# ─────────────────────────────────────────────
# HCP (Healthcare Professional)
# ─────────────────────────────────────────────

class HCP(Base):
    __tablename__ = "hcps"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(200), unique=True, nullable=True)
    phone = Column(String(30), nullable=True)
    specialty = Column(SAEnum(SpecialtyEnum), nullable=False, default=SpecialtyEnum.OTHER)
    institution = Column(String(200), nullable=True)
    city = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    country = Column(String(100), nullable=True, default="USA")
    npi_number = Column(String(20), nullable=True)
    tier = Column(Integer, nullable=True, default=2)          # 1 = KOL, 2 = mid, 3 = low
    notes = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    interactions = relationship("Interaction", back_populates="hcp", cascade="all, delete-orphan")
    follow_ups = relationship("FollowUp", back_populates="hcp", cascade="all, delete-orphan")

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


# ─────────────────────────────────────────────
# Interaction
# ─────────────────────────────────────────────

class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    hcp_id = Column(String(36), ForeignKey("hcps.id"), nullable=False)
    interaction_type = Column(SAEnum(InteractionTypeEnum), nullable=False, default=InteractionTypeEnum.IN_PERSON_VISIT)
    interaction_date = Column(DateTime, nullable=False, default=datetime.utcnow)
    duration_minutes = Column(Integer, nullable=True)
    location = Column(String(200), nullable=True)

    # Raw & AI-processed content
    raw_notes = Column(Text, nullable=True)
    ai_summary = Column(Text, nullable=True)
    products_discussed = Column(Text, nullable=True)        # JSON array string
    key_topics = Column(Text, nullable=True)                # JSON array string
    action_items = Column(Text, nullable=True)              # JSON array string
    sentiment = Column(SAEnum(SentimentEnum), nullable=True)
    sentiment_score = Column(Float, nullable=True)          # -1.0 to 1.0

    status = Column(SAEnum(InteractionStatusEnum), nullable=False, default=InteractionStatusEnum.DRAFT)
    created_by = Column(String(100), nullable=True, default="rep")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    hcp = relationship("HCP", back_populates="interactions")
    follow_ups = relationship("FollowUp", back_populates="interaction", cascade="all, delete-orphan")


# ─────────────────────────────────────────────
# Follow-Up
# ─────────────────────────────────────────────

class FollowUp(Base):
    __tablename__ = "follow_ups"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    interaction_id = Column(String(36), ForeignKey("interactions.id"), nullable=True)
    hcp_id = Column(String(36), ForeignKey("hcps.id"), nullable=False)
    due_date = Column(DateTime, nullable=False)
    title = Column(String(300), nullable=False)
    description = Column(Text, nullable=True)
    is_completed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    interaction = relationship("Interaction", back_populates="follow_ups")
    hcp = relationship("HCP", back_populates="follow_ups")


# ─────────────────────────────────────────────
# Chat Message (for conversation history)
# ─────────────────────────────────────────────

class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    session_id = Column(String(36), nullable=False, index=True)
    role = Column(String(20), nullable=False)               # "user" | "assistant" | "tool"
    content = Column(Text, nullable=False)
    tool_name = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
