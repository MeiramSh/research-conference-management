from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Conference, ConferenceHost, ConferenceReviewer, Reviewer
from app.schemas import ConferenceHostRead, ConferenceRead, ConferenceReviewerRead

router = APIRouter(prefix="/conferences", tags=["conferences"])


@router.get("", response_model=list[ConferenceRead])
def list_conferences(db: Session = Depends(get_db)) -> list[Conference]:
    return db.query(Conference).order_by(Conference.conference_id.asc()).all()


@router.get("/{conference_id}", response_model=ConferenceRead)
def get_conference(conference_id: int, db: Session = Depends(get_db)) -> Conference:
    conference = (
        db.query(Conference)
        .filter(Conference.conference_id == conference_id)
        .first()
    )
    if conference is None:
        raise HTTPException(status_code=404, detail="Conference not found")
    return conference


@router.get("/{conference_id}/hosts", response_model=list[ConferenceHostRead])
def list_conference_hosts(
    conference_id: int, db: Session = Depends(get_db)
) -> list[ConferenceHost]:
    exists = (
        db.query(Conference.conference_id)
        .filter(Conference.conference_id == conference_id)
        .first()
    )
    if exists is None:
        raise HTTPException(status_code=404, detail="Conference not found")
    return (
        db.query(ConferenceHost)
        .filter(ConferenceHost.conference_id == conference_id)
        .order_by(ConferenceHost.host_name.asc())
        .all()
    )


@router.get("/{conference_id}/reviewers", response_model=list[ConferenceReviewerRead])
def list_conference_reviewers(
    conference_id: int, db: Session = Depends(get_db)
) -> list[ConferenceReviewerRead]:
    exists = (
        db.query(Conference.conference_id)
        .filter(Conference.conference_id == conference_id)
        .first()
    )
    if exists is None:
        raise HTTPException(status_code=404, detail="Conference not found")

    reviewers = (
        db.query(Reviewer)
        .join(
            ConferenceReviewer,
            ConferenceReviewer.reviewer_id == Reviewer.reviewer_id,
        )
        .options(
            joinedload(Reviewer.user),
            joinedload(Reviewer.expertise_areas),
        )
        .filter(ConferenceReviewer.conference_id == conference_id)
        .order_by(Reviewer.reviewer_id.asc())
        .all()
    )

    return [
        ConferenceReviewerRead(
            reviewer_id=rv.reviewer_id,
            given_name=rv.user.given_name,
            surname=rv.user.surname,
            email=rv.user.email,
            years_experience=rv.years_experience,
            expertise=sorted(exp.area_label for exp in rv.expertise_areas),
        )
        for rv in reviewers
    ]
