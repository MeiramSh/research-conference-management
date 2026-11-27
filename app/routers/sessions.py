# Requirement 1.6, 1.8, 1.9, 1.11, 2.0, 3.1, 3.2 - Session CRUD, ON DELETE SET NULL, and Check 2 (session assignment validation).
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from app.database import get_db
from app.errors import DomainRuleError
from app.models import ConferenceSession, Paper
from app.routers.papers import load_paper, serialize_paper
from app.schemas import PaperRead, SessionRead, SessionWrite

router = APIRouter(prefix="/sessions", tags=["sessions"])


def _serialize_session(session: ConferenceSession) -> SessionRead:
    return SessionRead(
        session_id=session.session_id,
        conference_id=session.conference_id,
        title=session.title,
        session_date=session.session_date,
        start_time=session.start_time.strftime("%H:%M:%S"),
        end_time=session.end_time.strftime("%H:%M:%S"),
        room_label=session.room_label,
        chair_id=session.chair_id,
    )


# Requirement 2.0, 3.1 - List all conference sessions ordered by session_id.
@router.get("", response_model=list[SessionRead])
def list_sessions(db: Session = Depends(get_db)) -> list[SessionRead]:
    sessions = (
        db.query(ConferenceSession)
        .order_by(ConferenceSession.session_id.asc())
        .all()
    )
    return [_serialize_session(s) for s in sessions]


# Requirement 2.0, 3.1 - Retrieve a single conference session by session_id.
@router.get("/{session_id}", response_model=SessionRead)
def get_session(session_id: int, db: Session = Depends(get_db)) -> SessionRead:
    session = (
        db.query(ConferenceSession)
        .filter(ConferenceSession.session_id == session_id)
        .first()
    )
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return _serialize_session(session)


# Requirement 1.6, 1.9, 2.0, 3.1, 3.2 - Create a conference session (enforcing end_time > start_time and FK integrity).
@router.post("", response_model=SessionRead, status_code=201)
def create_session(
    payload: SessionWrite, db: Session = Depends(get_db)
) -> SessionRead:
    try:
        session = ConferenceSession(
            conference_id=payload.conference_id,
            title=payload.title,
            session_date=payload.session_date,
            start_time=payload.start_time,
            end_time=payload.end_time,
            room_label=payload.room_label,
            chair_id=payload.chair_id,
        )
        db.add(session)
        db.flush()
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(session)
    return _serialize_session(session)


# Requirement 1.6, 1.11, 2.0, 3.1, 3.2 - Update session while enforcing Check 2 on conference_id changes.
@router.put("/{session_id}", response_model=SessionRead)
def update_session(
    session_id: int, payload: SessionWrite, db: Session = Depends(get_db)
) -> SessionRead:
    session = (
        db.query(ConferenceSession)
        .filter(ConferenceSession.session_id == session_id)
        .first()
    )
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    try:
        # Requirement 1.11, 3.2 - Check 2 (Validate session assignments): cannot change conference_id while papers are assigned.
        if payload.conference_id != session.conference_id:
            assigned_count = (
                db.query(func.count(Paper.paper_id))
                .filter(Paper.session_id == session_id)
                .scalar()
            )
            if int(assigned_count or 0) > 0:
                raise DomainRuleError(
                    "Cannot change session conference while papers are assigned to this session."
                )

        session.conference_id = payload.conference_id
        session.title = payload.title
        session.session_date = payload.session_date
        session.start_time = payload.start_time
        session.end_time = payload.end_time
        session.room_label = payload.room_label
        session.chair_id = payload.chair_id
        db.flush()
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(session)
    return _serialize_session(session)


# Requirement 1.8, 1.9, 2.0, 3.1 - Delete session (PostgreSQL ON DELETE SET NULL clears paper.session_id while preserving papers).
@router.delete("/{session_id}", status_code=204)
def delete_session(session_id: int, db: Session = Depends(get_db)) -> Response:
    exists = (
        db.query(ConferenceSession.session_id)
        .filter(ConferenceSession.session_id == session_id)
        .first()
    )
    if exists is None:
        raise HTTPException(status_code=404, detail="Session not found")

    try:
        db.execute(
            text("DELETE FROM conference_session WHERE session_id = :sid"),
            {"sid": session_id},
        )
        db.flush()
        db.commit()
    except Exception:
        db.rollback()
        raise

    return Response(status_code=204)


# Requirement 1.8, 1.11, 2.0, 3.1, 3.2 - Assign paper to session after enforcing Check 2 (accepted status and matching conference).
@router.put("/{session_id}/papers/{paper_id}", response_model=PaperRead)
def assign_paper_to_session(
    session_id: int, paper_id: int, db: Session = Depends(get_db)
) -> PaperRead:
    session = (
        db.query(ConferenceSession)
        .filter(ConferenceSession.session_id == session_id)
        .first()
    )
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    paper = load_paper(db, paper_id)
    if paper is None:
        raise HTTPException(status_code=404, detail="Paper not found")

    try:
        # Requirement 1.11, 3.2 - Check 2 (Validate session assignments): paper must be accepted and in the same conference.
        if paper.status != "accepted":
            raise DomainRuleError(
                "Only accepted papers can be assigned to a session."
            )
        if paper.track.conference_id != session.conference_id:
            raise DomainRuleError(
                "Paper track conference must match session conference."
            )

        paper.session_id = session_id
        db.flush()
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.expire_all()
    updated = load_paper(db, paper_id)
    assert updated is not None
    return serialize_paper(updated)


# Requirement 1.8, 2.0, 3.1 - Unassign paper from session by resetting paper.session_id to NULL.
@router.delete("/{session_id}/papers/{paper_id}", status_code=204)
def unassign_paper_from_session(
    session_id: int, paper_id: int, db: Session = Depends(get_db)
) -> Response:
    session_exists = (
        db.query(ConferenceSession.session_id)
        .filter(ConferenceSession.session_id == session_id)
        .first()
    )
    if session_exists is None:
        raise HTTPException(status_code=404, detail="Session not found")

    paper = db.query(Paper).filter(Paper.paper_id == paper_id).first()
    if paper is None or paper.session_id != session_id:
        raise HTTPException(
            status_code=404, detail="Paper is not assigned to this session"
        )

    try:
        paper.session_id = None
        db.flush()
        db.commit()
    except Exception:
        db.rollback()
        raise

    return Response(status_code=204)
