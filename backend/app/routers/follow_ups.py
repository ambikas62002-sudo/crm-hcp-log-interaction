"""Follow-up routes — global view (not nested under interactions)."""

import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import FollowUp
from app.schemas import FollowUpCreate, FollowUpOut

router = APIRouter(prefix="/follow-ups", tags=["Follow-Ups"])


@router.get("", response_model=list[FollowUpOut])
def list_follow_ups(
    hcp_id: Optional[str] = None,
    is_completed: Optional[bool] = None,
    db: Session = Depends(get_db),
):
    """List all follow-up tasks with optional HCP and completion filters."""
    query = db.query(FollowUp)
    if hcp_id:
        query = query.filter(FollowUp.hcp_id == hcp_id)
    if is_completed is not None:
        query = query.filter(FollowUp.is_completed == is_completed)
    return query.order_by(FollowUp.due_date).all()


@router.post("", response_model=FollowUpOut, status_code=201)
def create_follow_up(payload: FollowUpCreate, db: Session = Depends(get_db)):
    """Create a standalone follow-up task."""
    follow_up = FollowUp(id=str(uuid.uuid4()), **payload.model_dump())
    db.add(follow_up)
    db.commit()
    db.refresh(follow_up)
    return follow_up


@router.patch("/{follow_up_id}/complete", response_model=FollowUpOut)
def complete_follow_up(follow_up_id: str, db: Session = Depends(get_db)):
    """Mark a follow-up as completed."""
    fu = db.query(FollowUp).filter(FollowUp.id == follow_up_id).first()
    if not fu:
        raise HTTPException(status_code=404, detail="Follow-up not found")
    fu.is_completed = True
    db.commit()
    db.refresh(fu)
    return fu


@router.delete("/{follow_up_id}", status_code=204)
def delete_follow_up(follow_up_id: str, db: Session = Depends(get_db)):
    fu = db.query(FollowUp).filter(FollowUp.id == follow_up_id).first()
    if not fu:
        raise HTTPException(status_code=404, detail="Follow-up not found")
    db.delete(fu)
    db.commit()
