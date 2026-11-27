# Requirement 1.3, 1.5, 1.9, 2.0, 3.1, 3.2 — Full CRUD for app_user with compound author/reviewer profiles, normalized areas/expertise, and ON DELETE RESTRICT handling.
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import text
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import (
    AppUser,
    Author,
    AuthorResearchArea,
    Reviewer,
    ReviewerExpertise,
)
from app.schemas import AuthorProfileRead, ReviewerProfileRead, UserRead, UserWrite

router = APIRouter(prefix="/users", tags=["users"])


def _serialize_user(user: AppUser) -> UserRead:
    author_data = None
    if user.author_profile is not None:
        author_data = AuthorProfileRead(
            orcid=user.author_profile.orcid,
            research_areas=sorted(
                area.area_label for area in user.author_profile.research_areas
            ),
        )

    reviewer_data = None
    if user.reviewer_profile is not None:
        reviewer_data = ReviewerProfileRead(
            years_experience=user.reviewer_profile.years_experience,
            expertise=sorted(
                exp.area_label for exp in user.reviewer_profile.expertise_areas
            ),
        )

    return UserRead(
        user_id=user.user_id,
        given_name=user.given_name,
        surname=user.surname,
        email=user.email,
        affiliation=user.affiliation,
        country=user.country,
        phone_number=user.phone_number,
        author=author_data,
        reviewer=reviewer_data,
    )


def _load_user(db: Session, user_id: int) -> AppUser | None:
    return (
        db.query(AppUser)
        .options(
            joinedload(AppUser.author_profile).joinedload(Author.research_areas),
            joinedload(AppUser.reviewer_profile).joinedload(Reviewer.expertise_areas),
        )
        .filter(AppUser.user_id == user_id)
        .first()
    )


# Requirement 1.3, 2.0, 3.1 — List all users with author and reviewer profiles.
@router.get("", response_model=list[UserRead])
def list_users(db: Session = Depends(get_db)) -> list[UserRead]:
    users = (
        db.query(AppUser)
        .options(
            joinedload(AppUser.author_profile).joinedload(Author.research_areas),
            joinedload(AppUser.reviewer_profile).joinedload(Reviewer.expertise_areas),
        )
        .order_by(AppUser.user_id.asc())
        .all()
    )
    return [_serialize_user(u) for u in users]


# Requirement 2.0, 3.1 — Retrieve a single user by user_id.
@router.get("/{user_id}", response_model=UserRead)
def get_user(user_id: int, db: Session = Depends(get_db)) -> UserRead:
    user = _load_user(db, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return _serialize_user(user)


# Requirement 1.3, 1.5, 2.0, 3.1, 3.2 — Create user and optional author/reviewer profiles atomically.
@router.post("", response_model=UserRead, status_code=201)
def create_user(payload: UserWrite, db: Session = Depends(get_db)) -> UserRead:
    try:
        user = AppUser(
            given_name=payload.given_name,
            surname=payload.surname,
            email=payload.email,
            affiliation=payload.affiliation,
            country=payload.country,
            phone_number=payload.phone_number,
        )
        db.add(user)
        db.flush()

        if payload.author is not None:
            db.add(Author(author_id=user.user_id, orcid=payload.author.orcid))
            db.flush()
            for area in payload.author.research_areas:
                db.add(AuthorResearchArea(author_id=user.user_id, area_label=area))

        if payload.reviewer is not None:
            db.add(
                Reviewer(
                    reviewer_id=user.user_id,
                    years_experience=payload.reviewer.years_experience,
                )
            )
            db.flush()
            for area in payload.reviewer.expertise:
                db.add(ReviewerExpertise(reviewer_id=user.user_id, area_label=area))

        db.flush()
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.expire_all()
    created = _load_user(db, user.user_id)
    assert created is not None
    return _serialize_user(created)


# Requirement 1.3, 1.5, 1.9, 2.0, 3.1, 3.2 — Atomically replace user and author/reviewer profiles (enforcing ON DELETE RESTRICT on profile removal).
@router.put("/{user_id}", response_model=UserRead)
def replace_user(
    user_id: int, payload: UserWrite, db: Session = Depends(get_db)
) -> UserRead:
    user = db.query(AppUser).filter(AppUser.user_id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    try:
        user.given_name = payload.given_name
        user.surname = payload.surname
        user.email = payload.email
        user.affiliation = payload.affiliation
        user.country = payload.country
        user.phone_number = payload.phone_number
        db.flush()

        # Author profile replacement / removal
        existing_author = (
            db.query(Author).filter(Author.author_id == user_id).first()
        )
        if payload.author is not None:
            if existing_author is None:
                db.add(Author(author_id=user_id, orcid=payload.author.orcid))
                db.flush()
            else:
                existing_author.orcid = payload.author.orcid
                db.query(AuthorResearchArea).filter(
                    AuthorResearchArea.author_id == user_id
                ).delete(synchronize_session=False)
                db.flush()
            for area in payload.author.research_areas:
                db.add(AuthorResearchArea(author_id=user_id, area_label=area))
            db.flush()
        elif existing_author is not None:
            db.execute(
                text("DELETE FROM author WHERE author_id = :uid"), {"uid": user_id}
            )
            db.flush()

        # Reviewer profile replacement / removal
        existing_reviewer = (
            db.query(Reviewer).filter(Reviewer.reviewer_id == user_id).first()
        )
        if payload.reviewer is not None:
            if existing_reviewer is None:
                db.add(
                    Reviewer(
                        reviewer_id=user_id,
                        years_experience=payload.reviewer.years_experience,
                    )
                )
                db.flush()
            else:
                existing_reviewer.years_experience = payload.reviewer.years_experience
                db.query(ReviewerExpertise).filter(
                    ReviewerExpertise.reviewer_id == user_id
                ).delete(synchronize_session=False)
                db.flush()
            for area in payload.reviewer.expertise:
                db.add(ReviewerExpertise(reviewer_id=user_id, area_label=area))
            db.flush()
        elif existing_reviewer is not None:
            db.execute(
                text("DELETE FROM reviewer WHERE reviewer_id = :uid"),
                {"uid": user_id},
            )
            db.flush()

        db.commit()
    except Exception:
        db.rollback()
        raise

    db.expire_all()
    updated = _load_user(db, user_id)
    assert updated is not None
    return _serialize_user(updated)


# Requirement 1.9, 2.0, 3.1, 3.2 — Delete app_user via PostgreSQL CASCADE/RESTRICT rules (409 on RESTRICT violation).
@router.delete("/{user_id}", status_code=204)
def delete_user(user_id: int, db: Session = Depends(get_db)) -> Response:
    exists = (
        db.query(AppUser.user_id).filter(AppUser.user_id == user_id).first()
    )
    if exists is None:
        raise HTTPException(status_code=404, detail="User not found")

    try:
        db.execute(
            text("DELETE FROM app_user WHERE user_id = :uid"), {"uid": user_id}
        )
        db.flush()
        db.commit()
    except Exception:
        db.rollback()
        raise

    return Response(status_code=204)
