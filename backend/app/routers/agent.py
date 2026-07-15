"""
Agent chat endpoint.
POST /agent/chat  — send a message to the CRM LangGraph agent
GET  /agent/history/{session_id}  — retrieve chat history
DELETE /agent/history/{session_id} — clear a session
"""

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

from app.database import get_db
from app.models import ChatMessage
from app.schemas import ChatMessageIn, AgentResponse, ChatMessageOut
from app.config import get_settings

router = APIRouter(prefix="/agent", tags=["Agent"])
settings = get_settings()


def _load_history(session_id: str, db: Session) -> list:
    """Load stored messages as LangChain message objects."""
    rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at)
        .all()
    )
    messages = []
    for row in rows:
        if row.role == "user":
            messages.append(HumanMessage(content=row.content))
        elif row.role == "assistant":
            messages.append(AIMessage(content=row.content))
    return messages


def _save_message(
    session_id: str,
    role: str,
    content: str,
    db: Session,
    tool_name: Optional[str] = None,
):
    msg = ChatMessage(
        id=str(uuid.uuid4()),
        session_id=session_id,
        role=role,
        content=content,
        tool_name=tool_name,
    )
    db.add(msg)
    db.commit()


@router.post("/chat", response_model=AgentResponse)
def chat(payload: ChatMessageIn, db: Session = Depends(get_db)):
    """
    Send a message to the LangGraph CRM agent.

    The agent will:
    - Understand natural language intent
    - Call the appropriate CRM tools (log, edit, search, follow-up, sentiment)
    - Return a structured response with tool call history
    """
    if not settings.GROQ_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="GROQ_API_KEY not configured. Please set it in your .env file.",
        )

    # Ensure session_id is set
    session_id = payload.session_id or str(uuid.uuid4())

    # Load conversation history
    history = _load_history(session_id, db)

    # Save the user's message
    _save_message(session_id, "user", payload.message, db)

    try:
        from app.agent.graph import CRMAgent
        agent = CRMAgent(db=db)
        result = agent.run(
            user_message=payload.message,
            session_id=session_id,
            history=history,
            hcp_id=payload.hcp_id,
            interaction_id=payload.interaction_id,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Agent error: {str(exc)}")

    # Save assistant reply
    reply = result.get("reply", "")
    _save_message(session_id, "assistant", reply, db)

    # Save tool call summaries
    for tool_name in result.get("tool_calls", []):
        _save_message(session_id, "tool", f"Tool called: {tool_name}", db, tool_name=tool_name)

    return AgentResponse(
        session_id=session_id,
        reply=reply,
        tool_calls=result.get("tool_calls", []),
        interaction_id=result.get("interaction_id"),
        follow_up_id=result.get("follow_up_id"),
    )


@router.get("/history/{session_id}", response_model=list[ChatMessageOut])
def get_history(session_id: str, db: Session = Depends(get_db)):
    """Retrieve all messages for a chat session."""
    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at)
        .all()
    )
    return messages


@router.delete("/history/{session_id}", status_code=204)
def clear_history(session_id: str, db: Session = Depends(get_db)):
    """Delete all messages for a chat session."""
    db.query(ChatMessage).filter(ChatMessage.session_id == session_id).delete()
    db.commit()


@router.get("/sessions")
def list_sessions(db: Session = Depends(get_db)):
    """List all active chat session IDs."""
    from sqlalchemy import distinct
    sessions = db.query(distinct(ChatMessage.session_id)).all()
    return {"sessions": [s[0] for s in sessions]}
