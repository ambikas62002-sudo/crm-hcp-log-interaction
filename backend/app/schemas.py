from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, field_validator
import json

from app.models import (
    SpecialtyEnum, InteractionTypeEnum,
    InteractionStatusEnum, SentimentEnum,
)


# ─────────────────────────────────────────────
# HCP Schemas
# ─────────────────────────────────────────────

class HCPBase(BaseModel):
    first_name: str
    last_name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    specialty: SpecialtyEnum = SpecialtyEnum.OTHER
    institution: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = "USA"
    npi_number: Optional[str] = None
    tier: Optional[int] = 2
    notes: Optional[str] = None


class HCPCreate(HCPBase):
    pass


class HCPUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    specialty: Optional[SpecialtyEnum] = None
    institution: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    npi_number: Optional[str] = None
    tier: Optional[int] = None
    notes: Optional[str] = None
    is_active: Optional[bool] = None


class HCPOut(HCPBase):
    id: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    full_name: str = ""

    model_config = {"from_attributes": True}

    @field_validator("full_name", mode="before")
    @classmethod
    def compute_full_name(cls, v, info):
        data = info.data
        return f"{data.get('first_name', '')} {data.get('last_name', '')}".strip()


class HCPSummary(BaseModel):
    id: str
    full_name: str
    specialty: SpecialtyEnum
    institution: Optional[str]
    city: Optional[str]
    tier: Optional[int]
    is_active: bool

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# Interaction Schemas
# ─────────────────────────────────────────────

class InteractionBase(BaseModel):
    hcp_id: str
    interaction_type: InteractionTypeEnum = InteractionTypeEnum.IN_PERSON_VISIT
    interaction_date: datetime
    duration_minutes: Optional[int] = None
    location: Optional[str] = None
    raw_notes: Optional[str] = None
    products_discussed: Optional[List[str]] = None
    key_topics: Optional[List[str]] = None
    action_items: Optional[List[str]] = None


class InteractionCreate(InteractionBase):
    pass


class InteractionUpdate(BaseModel):
    interaction_type: Optional[InteractionTypeEnum] = None
    interaction_date: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    location: Optional[str] = None
    raw_notes: Optional[str] = None
    ai_summary: Optional[str] = None
    products_discussed: Optional[List[str]] = None
    key_topics: Optional[List[str]] = None
    action_items: Optional[List[str]] = None
    sentiment: Optional[SentimentEnum] = None
    sentiment_score: Optional[float] = None
    status: Optional[InteractionStatusEnum] = None


class InteractionOut(BaseModel):
    id: str
    hcp_id: str
    interaction_type: InteractionTypeEnum
    interaction_date: datetime
    duration_minutes: Optional[int]
    location: Optional[str]
    raw_notes: Optional[str]
    ai_summary: Optional[str]
    products_discussed: Optional[List[str]] = None
    key_topics: Optional[List[str]] = None
    action_items: Optional[List[str]] = None
    sentiment: Optional[SentimentEnum]
    sentiment_score: Optional[float]
    status: InteractionStatusEnum
    created_by: Optional[str]
    created_at: datetime
    updated_at: datetime
    hcp: Optional[HCPSummary] = None

    model_config = {"from_attributes": True}

    @field_validator("products_discussed", "key_topics", "action_items", mode="before")
    @classmethod
    def parse_json_list(cls, v):
        if isinstance(v, str):
            try:
                return json.loads(v)
            except Exception:
                return [v] if v else []
        return v or []


# ─────────────────────────────────────────────
# Follow-Up Schemas
# ─────────────────────────────────────────────

class FollowUpCreate(BaseModel):
    interaction_id: Optional[str] = None
    hcp_id: str
    due_date: datetime
    title: str
    description: Optional[str] = None


class FollowUpOut(FollowUpCreate):
    id: str
    is_completed: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# Chat / Agent Schemas
# ─────────────────────────────────────────────

class ChatMessageIn(BaseModel):
    session_id: str
    message: str
    hcp_id: Optional[str] = None
    interaction_id: Optional[str] = None


class ChatMessageOut(BaseModel):
    id: str
    session_id: str
    role: str
    content: str
    tool_name: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class AgentResponse(BaseModel):
    session_id: str
    reply: str
    tool_calls: List[str] = []
    interaction_id: Optional[str] = None
    follow_up_id: Optional[str] = None


# ─────────────────────────────────────────────
# Pagination
# ─────────────────────────────────────────────

class PaginatedHCPs(BaseModel):
    items: List[HCPOut]
    total: int
    page: int
    page_size: int


class PaginatedInteractions(BaseModel):
    items: List[InteractionOut]
    total: int
    page: int
    page_size: int
