"""
LangGraph Tools for the HCP CRM Agent.

Five tools:
  1. log_interaction      — Create & AI-enrich a new interaction record
  2. edit_interaction     — Modify an existing interaction record
  3. summarize_notes      — LLM-powered summarisation of free-text visit notes
  4. search_hcp           — Look up HCP records by name / specialty / city
  5. schedule_follow_up   — Schedule a follow-up task linked to an interaction
  (bonus) analyze_sentiment — Sentiment analysis on interaction notes
"""

import json
import uuid
from datetime import datetime, timedelta
from typing import Optional

from langchain_core.tools import tool
from sqlalchemy.orm import Session

from app.models import (
    HCP, Interaction, FollowUp, ChatMessage,
    InteractionTypeEnum, InteractionStatusEnum, SentimentEnum,
)
from app.config import get_settings

settings = get_settings()


# ─── helpers ────────────────────────────────────────────────────────────────

def _get_groq_llm(model: Optional[str] = None, temperature: float = 0.3):
    """Return a ChatGroq instance (lazy import to avoid startup errors)."""
    from langchain_groq import ChatGroq
    return ChatGroq(
        api_key=settings.GROQ_API_KEY,
        model=model or settings.GROQ_MODEL_PRIMARY,
        temperature=temperature,
    )


def _serialize_list(items: Optional[list]) -> str:
    """Serialize a Python list to JSON string for DB storage."""
    if not items:
        return "[]"
    return json.dumps(items)


def _parse_list(value: Optional[str]) -> list:
    if not value:
        return []
    try:
        return json.loads(value)
    except Exception:
        return [value]


# ─── Tool 1: Log Interaction ─────────────────────────────────────────────────

def build_log_interaction_tool(db: Session):
    @tool
    def log_interaction(
        hcp_id: str,
        interaction_type: str,
        interaction_date: str,
        raw_notes: str,
        duration_minutes: Optional[int] = None,
        location: Optional[str] = None,
        products_discussed: Optional[list] = None,
    ) -> dict:
        """
        Log a new interaction with a Healthcare Professional (HCP).

        Uses an LLM to automatically:
        - Generate an executive summary of the raw visit notes
        - Extract key topics and action items
        - Assign sentiment and sentiment score

        Args:
            hcp_id: UUID of the HCP
            interaction_type: One of: In-Person Visit, Virtual Meeting, Phone Call,
                              Email, Conference, Lunch & Learn, Other
            interaction_date: ISO 8601 string e.g. '2024-07-15T14:30:00'
            raw_notes: Free-text notes from the field rep
            duration_minutes: Duration of the interaction in minutes
            location: Physical or virtual meeting location
            products_discussed: List of product names discussed

        Returns:
            dict with interaction_id and AI-enriched fields
        """
        # Validate HCP exists
        hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
        if not hcp:
            return {"error": f"HCP with id '{hcp_id}' not found."}

        # Parse interaction type
        try:
            itype = InteractionTypeEnum(interaction_type)
        except ValueError:
            itype = InteractionTypeEnum.OTHER

        # Parse date
        try:
            idate = datetime.fromisoformat(interaction_date)
        except Exception:
            idate = datetime.utcnow()

        # ── AI enrichment via LLM ──────────────────────────────────────────
        ai_summary = ""
        key_topics: list = []
        action_items: list = []
        sentiment = SentimentEnum.NEUTRAL
        sentiment_score = 0.0

        if raw_notes and settings.GROQ_API_KEY:
            try:
                llm = _get_groq_llm()
                prompt = f"""You are a pharmaceutical sales CRM assistant analyzing a field rep's visit notes.

HCP: Dr. {hcp.full_name} ({hcp.specialty.value}) at {hcp.institution or 'unknown institution'}
Interaction Type: {itype.value}
Date: {idate.strftime('%B %d, %Y')}
Products Discussed: {', '.join(products_discussed or []) or 'Not specified'}

Raw Notes:
{raw_notes}

Respond ONLY with valid JSON in this exact format:
{{
  "summary": "2-3 sentence executive summary",
  "key_topics": ["topic1", "topic2", "topic3"],
  "action_items": ["action1", "action2"],
  "sentiment": "positive|neutral|negative|mixed",
  "sentiment_score": 0.0
}}

sentiment_score must be a float between -1.0 (very negative) and 1.0 (very positive).
"""
                response = llm.invoke(prompt)
                content = response.content.strip()
                # Strip markdown code fences if present
                if content.startswith("```"):
                    content = content.split("```")[1]
                    if content.startswith("json"):
                        content = content[4:]
                parsed = json.loads(content)
                ai_summary = parsed.get("summary", "")
                key_topics = parsed.get("key_topics", [])
                action_items = parsed.get("action_items", [])
                raw_sentiment = parsed.get("sentiment", "neutral").lower()
                sentiment_score = float(parsed.get("sentiment_score", 0.0))
                sentiment = SentimentEnum(raw_sentiment) if raw_sentiment in SentimentEnum._value2member_map_ else SentimentEnum.NEUTRAL
            except Exception as exc:
                ai_summary = f"[AI enrichment failed: {exc}] {raw_notes[:200]}"

        # ── Persist to DB ──────────────────────────────────────────────────
        interaction = Interaction(
            id=str(uuid.uuid4()),
            hcp_id=hcp_id,
            interaction_type=itype,
            interaction_date=idate,
            duration_minutes=duration_minutes,
            location=location,
            raw_notes=raw_notes,
            ai_summary=ai_summary,
            products_discussed=_serialize_list(products_discussed or []),
            key_topics=_serialize_list(key_topics),
            action_items=_serialize_list(action_items),
            sentiment=sentiment,
            sentiment_score=sentiment_score,
            status=InteractionStatusEnum.LOGGED,
            created_by="agent",
        )
        db.add(interaction)
        db.commit()
        db.refresh(interaction)

        return {
            "success": True,
            "interaction_id": interaction.id,
            "hcp_name": hcp.full_name,
            "ai_summary": ai_summary,
            "key_topics": key_topics,
            "action_items": action_items,
            "sentiment": sentiment.value,
            "sentiment_score": sentiment_score,
            "message": f"Interaction logged successfully for Dr. {hcp.full_name}.",
        }

    return log_interaction


# ─── Tool 2: Edit Interaction ─────────────────────────────────────────────────

def build_edit_interaction_tool(db: Session):
    @tool
    def edit_interaction(
        interaction_id: str,
        raw_notes: Optional[str] = None,
        interaction_type: Optional[str] = None,
        interaction_date: Optional[str] = None,
        duration_minutes: Optional[int] = None,
        location: Optional[str] = None,
        products_discussed: Optional[list] = None,
        action_items: Optional[list] = None,
        status: Optional[str] = None,
        re_analyze: bool = True,
    ) -> dict:
        """
        Edit / update an existing logged interaction.

        Can update any field. If raw_notes is updated and re_analyze=True,
        the LLM will re-generate the AI summary, key topics, action items,
        and sentiment analysis.

        Args:
            interaction_id: UUID of the interaction to edit
            raw_notes: Updated free-text notes
            interaction_type: Updated interaction type
            interaction_date: Updated ISO date string
            duration_minutes: Updated duration
            location: Updated location
            products_discussed: Updated list of products
            action_items: Updated list of action items
            status: Updated status (draft/logged/follow_up_scheduled/closed)
            re_analyze: Whether to re-run AI analysis when notes change

        Returns:
            dict with updated interaction fields
        """
        interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
        if not interaction:
            return {"error": f"Interaction '{interaction_id}' not found."}

        hcp = db.query(HCP).filter(HCP.id == interaction.hcp_id).first()

        # Apply field updates
        if raw_notes is not None:
            interaction.raw_notes = raw_notes
        if interaction_type is not None:
            try:
                interaction.interaction_type = InteractionTypeEnum(interaction_type)
            except ValueError:
                pass
        if interaction_date is not None:
            try:
                interaction.interaction_date = datetime.fromisoformat(interaction_date)
            except Exception:
                pass
        if duration_minutes is not None:
            interaction.duration_minutes = duration_minutes
        if location is not None:
            interaction.location = location
        if products_discussed is not None:
            interaction.products_discussed = _serialize_list(products_discussed)
        if action_items is not None:
            interaction.action_items = _serialize_list(action_items)
        if status is not None:
            try:
                interaction.status = InteractionStatusEnum(status)
            except ValueError:
                pass

        # Re-run AI analysis if notes changed
        if raw_notes is not None and re_analyze and settings.GROQ_API_KEY and hcp:
            try:
                llm = _get_groq_llm()
                current_products = _parse_list(interaction.products_discussed)
                prompt = f"""You are a pharmaceutical sales CRM assistant re-analyzing updated visit notes.

HCP: Dr. {hcp.full_name} ({hcp.specialty.value})
Products Discussed: {', '.join(current_products) or 'Not specified'}

Updated Notes:
{raw_notes}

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
                interaction.ai_summary = parsed.get("summary", "")
                interaction.key_topics = _serialize_list(parsed.get("key_topics", []))
                if action_items is None:
                    interaction.action_items = _serialize_list(parsed.get("action_items", []))
                raw_sentiment = parsed.get("sentiment", "neutral").lower()
                interaction.sentiment = SentimentEnum(raw_sentiment) if raw_sentiment in SentimentEnum._value2member_map_ else SentimentEnum.NEUTRAL
                interaction.sentiment_score = float(parsed.get("sentiment_score", 0.0))
            except Exception as exc:
                pass  # Keep existing AI fields on failure

        interaction.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(interaction)

        return {
            "success": True,
            "interaction_id": interaction.id,
            "ai_summary": interaction.ai_summary,
            "sentiment": interaction.sentiment.value if interaction.sentiment else None,
            "status": interaction.status.value,
            "message": f"Interaction updated successfully.",
        }

    return edit_interaction


# ─── Tool 3: Summarize Notes ─────────────────────────────────────────────────

def build_summarize_notes_tool():
    @tool
    def summarize_notes(
        notes: str,
        hcp_name: Optional[str] = None,
        specialty: Optional[str] = None,
        products: Optional[list] = None,
        style: str = "executive",
    ) -> dict:
        """
        Generate an AI-powered summary of raw field visit notes using the LLM.

        This tool can be called before logging an interaction to preview
        how the AI will interpret the notes, or as a standalone summarization task.

        Args:
            notes: Raw free-text notes to summarize
            hcp_name: Name of the HCP (for context)
            specialty: Medical specialty of the HCP
            products: Products discussed during the visit
            style: Summary style — 'executive' (default), 'detailed', or 'bullet'

        Returns:
            dict with summary, key_topics, action_items, and suggested_follow_up
        """
        if not settings.GROQ_API_KEY:
            return {"error": "GROQ_API_KEY not configured."}

        style_instruction = {
            "executive": "Write a concise 2-3 sentence executive summary.",
            "detailed": "Write a detailed paragraph covering all key points.",
            "bullet": "Provide a bullet-point summary with 4-6 key points.",
        }.get(style, "Write a concise 2-3 sentence executive summary.")

        try:
            llm = _get_groq_llm(model=settings.GROQ_MODEL_LARGE, temperature=0.2)
            prompt = f"""You are a pharmaceutical field sales intelligence assistant.

Context:
- HCP: {hcp_name or 'Unknown'}
- Specialty: {specialty or 'Unknown'}
- Products Discussed: {', '.join(products or []) or 'Not specified'}

Task: {style_instruction}

Also extract:
1. Key topics (max 5, as list)
2. Action items for the rep (max 4, as list)
3. A suggested follow-up action (1 sentence)

Raw Notes:
{notes}

Respond ONLY with valid JSON:
{{
  "summary": "...",
  "key_topics": ["..."],
  "action_items": ["..."],
  "suggested_follow_up": "..."
}}
"""
            response = llm.invoke(prompt)
            content = response.content.strip()
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
            result = json.loads(content)
            return {
                "success": True,
                "summary": result.get("summary", ""),
                "key_topics": result.get("key_topics", []),
                "action_items": result.get("action_items", []),
                "suggested_follow_up": result.get("suggested_follow_up", ""),
            }
        except Exception as exc:
            return {"error": f"Summarization failed: {exc}"}

    return summarize_notes


# ─── Tool 4: Search HCP ──────────────────────────────────────────────────────

def build_search_hcp_tool(db: Session):
    @tool
    def search_hcp(
        name: Optional[str] = None,
        specialty: Optional[str] = None,
        city: Optional[str] = None,
        institution: Optional[str] = None,
        tier: Optional[int] = None,
        limit: int = 10,
    ) -> dict:
        """
        Search for Healthcare Professionals (HCPs) in the CRM database.

        Supports filtering by name (partial match), specialty, city, institution,
        and tier (1=KOL, 2=mid-tier, 3=low-tier). Returns structured HCP profiles
        including interaction history counts.

        Args:
            name: Partial name search (first or last name)
            specialty: Filter by medical specialty
            city: Filter by city
            institution: Partial institution name match
            tier: Filter by HCP tier (1, 2, or 3)
            limit: Maximum results to return (default 10)

        Returns:
            dict with list of matching HCP profiles
        """
        from sqlalchemy import or_, func

        query = db.query(HCP).filter(HCP.is_active == True)

        if name:
            name_filter = f"%{name.lower()}%"
            query = query.filter(
                or_(
                    func.lower(HCP.first_name).like(name_filter),
                    func.lower(HCP.last_name).like(name_filter),
                )
            )
        if specialty:
            query = query.filter(HCP.specialty == specialty)
        if city:
            query = query.filter(func.lower(HCP.city).like(f"%{city.lower()}%"))
        if institution:
            query = query.filter(func.lower(HCP.institution).like(f"%{institution.lower()}%"))
        if tier:
            query = query.filter(HCP.tier == tier)

        hcps = query.limit(limit).all()

        if not hcps:
            return {"success": True, "results": [], "count": 0, "message": "No HCPs found matching the criteria."}

        results = []
        for hcp in hcps:
            interaction_count = db.query(Interaction).filter(Interaction.hcp_id == hcp.id).count()
            last_interaction = (
                db.query(Interaction)
                .filter(Interaction.hcp_id == hcp.id)
                .order_by(Interaction.interaction_date.desc())
                .first()
            )
            results.append({
                "id": hcp.id,
                "full_name": hcp.full_name,
                "specialty": hcp.specialty.value,
                "institution": hcp.institution,
                "city": hcp.city,
                "state": hcp.state,
                "tier": hcp.tier,
                "phone": hcp.phone,
                "email": hcp.email,
                "npi_number": hcp.npi_number,
                "total_interactions": interaction_count,
                "last_interaction_date": last_interaction.interaction_date.isoformat() if last_interaction else None,
            })

        return {
            "success": True,
            "results": results,
            "count": len(results),
            "message": f"Found {len(results)} HCP(s).",
        }

    return search_hcp


# ─── Tool 5: Schedule Follow-Up ──────────────────────────────────────────────

def build_schedule_follow_up_tool(db: Session):
    @tool
    def schedule_follow_up(
        hcp_id: str,
        title: str,
        due_date: str,
        description: Optional[str] = None,
        interaction_id: Optional[str] = None,
        auto_suggest: bool = False,
    ) -> dict:
        """
        Schedule a follow-up task for an HCP, optionally linked to a specific interaction.

        When auto_suggest=True, uses the LLM to generate a smart follow-up
        recommendation based on the interaction's action items and context.

        Args:
            hcp_id: UUID of the HCP
            title: Short title for the follow-up task
            due_date: ISO date string for when the follow-up is due
            description: Detailed description of what needs to be done
            interaction_id: UUID of the related interaction (optional)
            auto_suggest: If True, uses AI to enrich description from interaction data

        Returns:
            dict with follow_up_id and scheduled details
        """
        hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
        if not hcp:
            return {"error": f"HCP '{hcp_id}' not found."}

        try:
            due = datetime.fromisoformat(due_date)
        except Exception:
            due = datetime.utcnow() + timedelta(days=7)

        # AI-powered description enrichment
        if auto_suggest and interaction_id and settings.GROQ_API_KEY:
            interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
            if interaction:
                try:
                    llm = _get_groq_llm()
                    action_items = _parse_list(interaction.action_items)
                    prompt = f"""You are a pharma sales rep assistant. Generate a concise follow-up task description.

HCP: Dr. {hcp.full_name} ({hcp.specialty.value})
Previous interaction: {interaction.interaction_type.value} on {interaction.interaction_date.strftime('%B %d, %Y')}
AI Summary: {interaction.ai_summary or 'N/A'}
Action Items from last visit: {json.dumps(action_items)}
Follow-up title: {title}
Due: {due.strftime('%B %d, %Y')}

Write a 2-3 sentence description of what the rep should prepare and accomplish for this follow-up.
Respond with just the description text, no JSON.
"""
                    response = llm.invoke(prompt)
                    description = response.content.strip()
                except Exception:
                    pass

        follow_up = FollowUp(
            id=str(uuid.uuid4()),
            interaction_id=interaction_id,
            hcp_id=hcp_id,
            due_date=due,
            title=title,
            description=description,
        )
        db.add(follow_up)

        # Update interaction status if linked
        if interaction_id:
            interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
            if interaction and interaction.status == InteractionStatusEnum.LOGGED:
                interaction.status = InteractionStatusEnum.FOLLOW_UP_SCHEDULED
                interaction.updated_at = datetime.utcnow()

        db.commit()
        db.refresh(follow_up)

        return {
            "success": True,
            "follow_up_id": follow_up.id,
            "hcp_name": hcp.full_name,
            "title": follow_up.title,
            "due_date": follow_up.due_date.isoformat(),
            "description": follow_up.description,
            "message": f"Follow-up '{title}' scheduled for Dr. {hcp.full_name} on {due.strftime('%B %d, %Y')}.",
        }

    return schedule_follow_up


# ─── Bonus Tool: Analyze Sentiment ───────────────────────────────────────────

def build_analyze_sentiment_tool():
    @tool
    def analyze_sentiment(
        text: str,
        context: Optional[str] = None,
    ) -> dict:
        """
        Perform detailed sentiment analysis on interaction notes or any sales text.

        Uses the LLM to identify emotional tone, objections, buying signals,
        and engagement level — crucial for prioritizing HCP follow-ups.

        Args:
            text: The text to analyze (visit notes, email, call summary)
            context: Additional context (HCP specialty, previous interactions, etc.)

        Returns:
            dict with sentiment label, score, objections, buying signals, and engagement level
        """
        if not settings.GROQ_API_KEY:
            return {"error": "GROQ_API_KEY not configured."}

        try:
            llm = _get_groq_llm(temperature=0.1)
            prompt = f"""You are a pharmaceutical sales intelligence analyst.
Analyze the sentiment and engagement signals in the following text.

{f'Context: {context}' if context else ''}

Text to analyze:
{text}

Respond ONLY with valid JSON:
{{
  "sentiment": "positive|neutral|negative|mixed",
  "sentiment_score": 0.0,
  "confidence": 0.0,
  "objections": ["objection1"],
  "buying_signals": ["signal1"],
  "engagement_level": "high|medium|low",
  "recommendation": "one sentence rep recommendation"
}}

Rules:
- sentiment_score: -1.0 (very negative) to 1.0 (very positive)
- confidence: 0.0 to 1.0
- engagement_level: how engaged/receptive the HCP appears
"""
            response = llm.invoke(prompt)
            content = response.content.strip()
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
            result = json.loads(content)
            return {
                "success": True,
                "sentiment": result.get("sentiment", "neutral"),
                "sentiment_score": float(result.get("sentiment_score", 0.0)),
                "confidence": float(result.get("confidence", 0.5)),
                "objections": result.get("objections", []),
                "buying_signals": result.get("buying_signals", []),
                "engagement_level": result.get("engagement_level", "medium"),
                "recommendation": result.get("recommendation", ""),
            }
        except Exception as exc:
            return {"error": f"Sentiment analysis failed: {exc}"}

    return analyze_sentiment
