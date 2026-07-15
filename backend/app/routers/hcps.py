from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from typing import Optional

from app.database import get_db
from app.models import HCP, Interaction, SpecialtyEnum
from app.schemas import HCPCreate, HCPUpdate, HCPOut, HCPSummary, PaginatedHCPs

router = APIRouter(prefix="/hcps", tags=["HCPs"])


@router.get("", response_model=PaginatedHCPs)
def list_hcps(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None, description="Search by name or institution"),
    specialty: Optional[SpecialtyEnum] = None,
    city: Optional[str] = None,
    tier: Optional[int] = None,
    is_active: Optional[bool] = True,
    db: Session = Depends(get_db),
):
    """List all HCPs with pagination and optional filters."""
    query = db.query(HCP)

    if is_active is not None:
        query = query.filter(HCP.is_active == is_active)
    if specialty:
        query = query.filter(HCP.specialty == specialty)
    if city:
        query = query.filter(func.lower(HCP.city).like(f"%{city.lower()}%"))
    if tier:
        query = query.filter(HCP.tier == tier)
    if search:
        term = f"%{search.lower()}%"
        query = query.filter(
            or_(
                func.lower(HCP.first_name).like(term),
                func.lower(HCP.last_name).like(term),
                func.lower(HCP.institution).like(term),
            )
        )

    total = query.count()
    items = (
        query
        .order_by(HCP.last_name, HCP.first_name)
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    # Manually build HCPOut to include computed full_name
    out_items = []
    for hcp in items:
        d = {
            "id": hcp.id,
            "first_name": hcp.first_name,
            "last_name": hcp.last_name,
            "full_name": f"{hcp.first_name} {hcp.last_name}",
            "email": hcp.email,
            "phone": hcp.phone,
            "specialty": hcp.specialty,
            "institution": hcp.institution,
            "city": hcp.city,
            "state": hcp.state,
            "country": hcp.country,
            "npi_number": hcp.npi_number,
            "tier": hcp.tier,
            "notes": hcp.notes,
            "is_active": hcp.is_active,
            "created_at": hcp.created_at,
            "updated_at": hcp.updated_at,
        }
        out_items.append(HCPOut(**d))

    return PaginatedHCPs(items=out_items, total=total, page=page, page_size=page_size)


@router.post("", response_model=HCPOut, status_code=201)
def create_hcp(payload: HCPCreate, db: Session = Depends(get_db)):
    """Create a new HCP record."""
    hcp = HCP(**payload.model_dump())
    db.add(hcp)
    db.commit()
    db.refresh(hcp)
    return _hcp_to_out(hcp)


@router.get("/{hcp_id}", response_model=HCPOut)
def get_hcp(hcp_id: str, db: Session = Depends(get_db)):
    """Get a single HCP by ID."""
    hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
    if not hcp:
        raise HTTPException(status_code=404, detail="HCP not found")
    return _hcp_to_out(hcp)


@router.patch("/{hcp_id}", response_model=HCPOut)
def update_hcp(hcp_id: str, payload: HCPUpdate, db: Session = Depends(get_db)):
    """Partially update an HCP record."""
    hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
    if not hcp:
        raise HTTPException(status_code=404, detail="HCP not found")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(hcp, field, value)

    db.commit()
    db.refresh(hcp)
    return _hcp_to_out(hcp)


@router.delete("/{hcp_id}", status_code=204)
def delete_hcp(hcp_id: str, db: Session = Depends(get_db)):
    """Soft-delete an HCP (sets is_active=False)."""
    hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
    if not hcp:
        raise HTTPException(status_code=404, detail="HCP not found")
    hcp.is_active = False
    db.commit()


@router.get("/{hcp_id}/stats")
def get_hcp_stats(hcp_id: str, db: Session = Depends(get_db)):
    """Get interaction statistics for an HCP."""
    hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
    if not hcp:
        raise HTTPException(status_code=404, detail="HCP not found")

    interactions = db.query(Interaction).filter(Interaction.hcp_id == hcp_id).all()
    total = len(interactions)
    last = max((i.interaction_date for i in interactions), default=None)
    sentiment_counts = {}
    for i in interactions:
        if i.sentiment:
            sentiment_counts[i.sentiment.value] = sentiment_counts.get(i.sentiment.value, 0) + 1

    return {
        "hcp_id": hcp_id,
        "total_interactions": total,
        "last_interaction_date": last.isoformat() if last else None,
        "sentiment_distribution": sentiment_counts,
    }


# ── helper ────────────────────────────────────────────────────────────────────

def _hcp_to_out(hcp: HCP) -> HCPOut:
    return HCPOut(
        id=hcp.id,
        first_name=hcp.first_name,
        last_name=hcp.last_name,
        full_name=f"{hcp.first_name} {hcp.last_name}",
        email=hcp.email,
        phone=hcp.phone,
        specialty=hcp.specialty,
        institution=hcp.institution,
        city=hcp.city,
        state=hcp.state,
        country=hcp.country,
        npi_number=hcp.npi_number,
        tier=hcp.tier,
        notes=hcp.notes,
        is_active=hcp.is_active,
        created_at=hcp.created_at,
        updated_at=hcp.updated_at,
    )
