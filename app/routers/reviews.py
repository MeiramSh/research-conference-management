# Requirement 1.5, 1.6, 1.10, 2.0, 3.1, 3.2 - Completed review CRUD and Check 1 (self-review prevention on create and update).
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.errors import DomainRuleError
from app.models import PaperAuthor, Review
from app.schemas import ReviewRead, ReviewWrite

router = APIRouter(prefix="/reviews", tags=["reviews"])


# Requirement 1.10, 3.2 - Check 1 (Prevent self-reviews): reject if reviewer authored the paper.
def _check_not_self_review(db: Session, paper_id: int, reviewer_id: int) -> None:
    is_author = (
        db.query(PaperAuthor.author_id)
        .filter(
            PaperAuthor.paper_id == paper_id,
            PaperAuthor.author_id == reviewer_id,
        )
        .first()
    )
    if is_author is not None:
        raise DomainRuleError(
            "Self-review violation: an author cannot review their own paper."
        )


# Requirement 2.0, 3.1 - List all completed reviews ordered by review_id.
@router.get("", response_model=list[ReviewRead])
def list_reviews(db: Session = Depends(get_db)) -> list[Review]:
    return db.query(Review).order_by(Review.review_id.asc()).all()


# Requirement 2.0, 3.1 - Retrieve a single review by review_id.
@router.get("/{review_id}", response_model=ReviewRead)
def get_review(review_id: int, db: Session = Depends(get_db)) -> Review:
    review = db.query(Review).filter(Review.review_id == review_id).first()
    if review is None:
        raise HTTPException(status_code=404, detail="Review not found")
    return review


# Requirement 1.5, 1.6, 1.10, 2.0, 3.1, 3.2 - Create review atomically, enforcing Check 1 and UNIQUE(paper_id, reviewer_id).
@router.post("", response_model=ReviewRead, status_code=201)
def create_review(payload: ReviewWrite, db: Session = Depends(get_db)) -> Review:
    try:
        _check_not_self_review(db, payload.paper_id, payload.reviewer_id)

        review = Review(
            paper_id=payload.paper_id,
            reviewer_id=payload.reviewer_id,
            overall_score=payload.overall_score,
            recommendation=payload.recommendation,
            comments_for_authors=payload.comments_for_authors,
            confidential_comments=payload.confidential_comments,
            review_submission_date=payload.review_submission_date,
        )
        db.add(review)
        db.flush()
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(review)
    return review


# Requirement 1.5, 1.6, 1.10, 2.0, 3.1, 3.2 - Update review atomically while re-checking Check 1.
@router.put("/{review_id}", response_model=ReviewRead)
def update_review(
    review_id: int, payload: ReviewWrite, db: Session = Depends(get_db)
) -> Review:
    review = db.query(Review).filter(Review.review_id == review_id).first()
    if review is None:
        raise HTTPException(status_code=404, detail="Review not found")

    try:
        _check_not_self_review(db, payload.paper_id, payload.reviewer_id)

        review.paper_id = payload.paper_id
        review.reviewer_id = payload.reviewer_id
        review.overall_score = payload.overall_score
        review.recommendation = payload.recommendation
        review.comments_for_authors = payload.comments_for_authors
        review.confidential_comments = payload.confidential_comments
        review.review_submission_date = payload.review_submission_date
        db.flush()
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(review)
    return review


# Requirement 2.0, 3.1 - Delete a review by review_id.
@router.delete("/{review_id}", status_code=204)
def delete_review(review_id: int, db: Session = Depends(get_db)) -> Response:
    exists = (
        db.query(Review.review_id).filter(Review.review_id == review_id).first()
    )
    if exists is None:
        raise HTTPException(status_code=404, detail="Review not found")

    try:
        db.execute(
            text("DELETE FROM review WHERE review_id = :rid"), {"rid": review_id}
        )
        db.flush()
        db.commit()
    except Exception:
        db.rollback()
        raise

    return Response(status_code=204)
