from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.models import Event, Organization, Phase, User
from app.schemas.schemas import EventCreate, EventOut, PhaseCreate, PhaseOut

router = APIRouter(prefix="/events", tags=["Events & Phases"])


def _get_user_org(db: Session, user: User) -> Organization:
    org = db.query(Organization).filter(Organization.owner_id == user.user_id).first()
    if not org:
        org = Organization(name=f"{user.display_name or user.email}'s Workspace", owner_id=user.user_id)
        db.add(org)
        db.commit()
        db.refresh(org)
    return org


def _get_owned_event(db: Session, user: User, event_id: str) -> Event:
    event = (
        db.query(Event)
        .join(Organization, Event.organization_id == Organization.organization_id)
        .filter(Event.event_id == event_id, Organization.owner_id == user.user_id)
        .first()
    )
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")
    return event


@router.post("", response_model=EventOut, status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    org = _get_user_org(db, current_user)
    event = Event(
        organization_id=org.organization_id,
        title=payload.title.strip(),
        description=payload.description,
        event_type=payload.event_type.strip(),
        event_date=payload.event_date,
    )
    db.add(event)
    db.flush()

    if payload.initial_phase_name:
        db.add(
            Phase(
                event_id=event.event_id,
                phase_name=payload.initial_phase_name.strip(),
                phase_order=1,
                phase_date=payload.event_date,
            )
        )

    db.commit()
    db.refresh(event)
    return event


@router.get("", response_model=List[EventOut])
def list_events(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    org = _get_user_org(db, current_user)
    return (
        db.query(Event)
        .filter(Event.organization_id == org.organization_id)
        .order_by(Event.created_at.desc())
        .all()
    )


@router.get("/{event_id}", response_model=EventOut)
def get_event(
    event_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _get_owned_event(db, current_user, event_id)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(
    event_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    event = _get_owned_event(db, current_user, event_id)
    db.delete(event)
    db.commit()
    return None


@router.post("/{event_id}/phases", response_model=PhaseOut, status_code=status.HTTP_201_CREATED)
def create_phase(
    event_id: str,
    payload: PhaseCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    event = _get_owned_event(db, current_user, event_id)
    phase = Phase(
        event_id=event.event_id,
        phase_name=payload.phase_name.strip(),
        phase_order=payload.phase_order,
        phase_date=payload.phase_date,
    )
    db.add(phase)
    db.commit()
    db.refresh(phase)
    return phase


@router.get("/{event_id}/phases", response_model=List[PhaseOut])
def list_phases(
    event_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    event = _get_owned_event(db, current_user, event_id)
    return (
        db.query(Phase)
        .filter(Phase.event_id == event.event_id)
        .order_by(Phase.phase_order.asc(), Phase.created_at.asc())
        .all()
    )
