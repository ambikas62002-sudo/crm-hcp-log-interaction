import json
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    Interaction, HCP, FollowUp,
    InteractionTypeEnum, InteractionStatusEnum,
)
from app.schemas import (
    InteractionCreate, InteractionUpdate, InteractionOut,
    FollowUpCreate, FollowUpOut, PaginatedInteractions, HCPSummary,
)

router = APIRouter(prefix="/interactions", tags=["Interactions"])


def _serialize_list(items) -> str:
    if not items:
        return "[]"
    return json.dumps(items)


def _interaction_to_out(interaction: Interaction, db: Session) -> InteractionOut:
    hcp = db.query(HCP).filter(HCP.id == interaction.hcp_id).first()
    hcp_summary = None
    if hcp:
        hcp_summary = HCPSummary(
            id=hcp.id,
            full_name=f"{hcp.first_name} {hcp.last_name}",
            specialty=hcp.specialty,
            institution=hcp.institution,
            city=hcp.city,
            tier=hcp.tier,
            is_active=hcp.is_active,
        )

    def parse(v):
        if isinstance(v, str):
            try:
                return json.loads(v)
            except Exception:
                return [v] if v else []
        return v or []

    return InteractionOut(
        id=interaction.id,
        hcp_id=interaction.hcp_id,
        interaction_type=interaction.interaction_type,
        interaction_date=interaction.interaction_date,
        duration_minutes=interaction.duration_minutes,
        location=interaction.location,
        raw_notes=interaction.raw_notes,
        ai_summary=interaction.ai_summary,
        products_discussed=parse(interaction.products_discussed),
        key_topics=parse(interaction.key_topics),
        action_items=parse(interaction.action_items),
        sentiment=interaction.sentiment,
        sentiment_score=interaction.sentiment_score,
        status=interaction.status,
        created_by=interaction.created_by,
        created_at=interaction.created_at,
        updated_at=interaction.updated_at,
        hcp=hcp_summary,
    )


# ─────────────────────────────────────────────
# CRUD Endpoints
# ─────────────────────────────────────────────

@router.get("", response_model=PaginatedInteractions)
def list_interactions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    hcp_id: Optional[str] = None,
    status: Optional[InteractionStatusEnum] = None,
    interaction_type: Optional[InteractionTypeEnum] = None,
    db: Session = Depends(get_db),
):
    """List all interactions with optional filters."""
    query = db.query(Interaction)

    if hcp_id:
        query = query.filter(Interaction.hcp_id == hcp_id)
    if status:
        query = query.filter(Interaction.status == status)
    if interaction_type:
        query = query.filter(Interaction.interaction_type == interaction_type)

    total = query.count()
    items = (
        query
        .order_by(Interaction.interaction_date.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return PaginatedInteractions(
        items=[_interaction_to_out(i, db) for i in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=InteractionOut, status_code=201)
def create_interaction(payload: InteractionCreate, db: Session = Depends(get_db)):
    """Create a new interaction (form-based, no AI enrichment)."""
    hcp = db.query(HCP).filter(HCP.id == payload.hcp_id).first()
    if not hcp:
        raise HTTPException(status_code=404, detail="HCP not found")

    interaction = Interaction(
        id=str(uuid.uuid4()),
        hcp_id=payload.hcp_id,
        interaction_type=payload.interaction_type,
        interaction_date=payload.interaction_date,
        duration_minutes=payload.duration_minutes,
        location=payload.location,
        raw_notes=payload.raw_notes,
        products_discussed=_serialize_list(payload.products_discussed),
        key_topics=_serialize_list(payload.key_topics),
        action_items=_serialize_list(payload.action_items),
        status=InteractionStatusEnum.LOGGED,
        created_by="form",
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return _interaction_to_out(interaction, db)


@router.get("/{interaction_id}", response_model=InteractionOut)
def get_interaction(interaction_id: str, db: Session = Depends(get_db)):
    """Get a single interaction by ID."""
    interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return _interaction_to_out(interaction, db)


@router.patch("/{interaction_id}", response_model=InteractionOut)
def update_interaction(
    interaction_id: str,
    payload: InteractionUpdate,
    db: Session = Depends(get_db),
):
    """Update an existing interaction."""
    interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if field in ("products_discussed", "key_topics", "action_items") and isinstance(value, list):
            setattr(interaction, field, _serialize_list(value))
        else:
            setattr(interaction, field, value)

    interaction.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(interaction)
    return _interaction_to_out(interaction, db)


@router.delete("/{interaction_id}", status_code=204)
def delete_interaction(interaction_id: str, db: Session = Depends(get_db)):
    """Delete an interaction."""
    interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    db.delete(interaction)
    db.commit()


# ─────────────────────────────────────────────
# AI Enrichment Endpoint
# ─────────────────────────────────────────────

@router.post("/{interaction_id}/enrich", response_model=InteractionOut)
def enrich_interaction(interaction_id: str, db: Session = Depends(get_db)):
    """
    Trigger AI enrichment on an existing interaction.
    Runs the LLM to generate summary, topics, action items, and sentiment.
    """
    from app.config import get_settings
    settings = get_settings()

    interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")

    if not interaction.raw_notes:
        raise HTTPException(status_code=400, detail="No raw notes to enrich")

    if not settings.GROQ_API_KEY:
        raise HTTPException(status_code=503, detail="GROQ_API_KEY not configured")

    hcp = db.query(HCP).filter(HCP.id == interaction.hcp_id).first()

    try:
        from langchain_groq import ChatGroq
        llm = ChatGroq(
            api_key=settings.GROQ_API_KEY,
            model=settings.GROQ_MODEL_PRIMARY,
            temperature=0.3,
        )
        products = []
        if interaction.products_discussed:
            try:
                products = json.loads(interaction.products_discussed)
            except Exception:
                pass

        prompt = f"""You are a pharmaceutical sales CRM assistant.

HCP: Dr. {hcp.full_name if hcp else 'Unknown'} ({hcp.specialty.value if hcp else 'Unknown'})
Interaction: {interaction.interaction_type.value} on {interaction.interaction_date.strftime('%B %d, %Y')}
Products: {', '.join(products) or 'Not specified'}

Raw Notes:
{interaction.raw_notes}

Respond ONLY with valid JSON:
{{
  "summary": "2-3 sentence executive summary",
  "key_topics": ["topic1", "topic2"],
  "action_items": ["action1", "action2"],
  "sentiment": "positive|neutral|negative|mixed",
  "sentiment_score": 0.0
}}
"""
        response = llm.invoke(prompt)
        content = response.content.strip()
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        parsed = json.loads(content)

        from app.models import SentimentEnum
        raw_sentiment = parsed.get("sentiment", "neutral").lower()
        interaction.ai_summary = parsed.get("summary", "")
        interaction.key_topics = _serialize_list(parsed.get("key_topics", []))
        interaction.action_items = _serialize_list(parsed.get("action_items", []))
        interaction.sentiment = SentimentEnum(raw_sentiment) if raw_sentiment in SentimentEnum._value2member_map_ else SentimentEnum.NEUTRAL
        interaction.sentiment_score = float(parsed.get("sentiment_score", 0.0))
        interaction.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(interaction)

    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"AI enrichment failed: {exc}")

    return _interaction_to_out(interaction, db)


# ─────────────────────────────────────────────
# Follow-Ups
# ─────────────────────────────────────────────

@router.post("/{interaction_id}/follow-ups", response_model=FollowUpOut, status_code=201)
def create_follow_up(
    interaction_id: str,
    payload: FollowUpCreate,
    db: Session = Depends(get_db),
):
    """Create a follow-up task for an interaction."""
    interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")

    follow_up = FollowUp(
        id=str(uuid.uuid4()),
        interaction_id=interaction_id,
        hcp_id=payload.hcp_id,
        due_date=payload.due_date,
        title=payload.title,
        description=payload.description,
    )
    db.add(follow_up)
    interaction.status = InteractionStatusEnum.FOLLOW_UP_SCHEDULED
    db.commit()
    db.refresh(follow_up)
    return follow_up


@router.get("/{interaction_id}/follow-ups", response_model=list[FollowUpOut])
def list_follow_ups(interaction_id: str, db: Session = Depends(get_db)):
    """List follow-ups for an interaction."""
    return db.query(FollowUp).filter(FollowUp.interaction_id == interaction_id).all()
