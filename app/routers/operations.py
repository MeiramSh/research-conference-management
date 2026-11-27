# Requirement 2.0, 2.0a, 2.3.1, 2.3.2, 2.4.1, 2.4.2 — Atomic parameterized SQL update and delete operations.
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import (
    DeleteAminaWithdrawnPapersResponse,
    DeleteEmptyAstanaSessionsResponse,
    ExtendReviewDeadlinesResponse,
    UpdateArmanPhoneResponse,
)

router = APIRouter(prefix="/operations", tags=["operations"])

ARMAN_EMAIL = "arman.armanov@example.com"
ARMAN_NEW_PHONE = "+77773414141"
AMINA_EMAIL = "amina.aminova@example.com"


# Requirement 2.0, 2.0a, 2.3.1 — Update Arman Armanov's phone number to +77773414141 strictly by email using bound parameters.
@router.post("/update-arman-phone", response_model=UpdateArmanPhoneResponse)
def update_arman_phone(
    db: Session = Depends(get_db),
) -> UpdateArmanPhoneResponse:
    try:
        result = db.execute(
            text(
                """
                UPDATE app_user
                SET phone_number = :phone_number
                WHERE email = :email
                """
            ),
            {"phone_number": ARMAN_NEW_PHONE, "email": ARMAN_EMAIL},
        )
        updated_count = int(result.rowcount or 0)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return UpdateArmanPhoneResponse(
        updated_count=updated_count,
        email=ARMAN_EMAIL,
        phone_number=ARMAN_NEW_PHONE,
    )


# Requirement 2.0, 2.0a, 2.3.2 — Single conditional UPDATE extending review_deadline by 7 days for Astana conferences and 3 days otherwise.
@router.post(
    "/extend-review-deadlines", response_model=ExtendReviewDeadlinesResponse
)
def extend_review_deadlines(
    db: Session = Depends(get_db),
) -> ExtendReviewDeadlinesResponse:
    try:
        result = db.execute(
            text(
                """
                UPDATE conference
                SET review_deadline = review_deadline + CASE
                    WHEN city = 'Astana' THEN 7
                    ELSE 3
                END
                RETURNING city
                """
            )
        )
        cities = [row[0] for row in result.fetchall()]
        db.commit()
    except Exception:
        db.rollback()
        raise

    astana_updated = sum(1 for city in cities if city == "Astana")
    other_updated = sum(1 for city in cities if city != "Astana")
    return ExtendReviewDeadlinesResponse(
        updated_count=len(cities),
        astana_updated=astana_updated,
        other_updated=other_updated,
    )


# Requirement 1.9, 2.0, 2.0a, 2.4.1 — Atomically delete withdrawn papers where Amina Aminova is corresponding author (CASCADE removes child rows).
@router.post(
    "/delete-amina-withdrawn-papers",
    response_model=DeleteAminaWithdrawnPapersResponse,
)
def delete_amina_withdrawn_papers(
    db: Session = Depends(get_db),
) -> DeleteAminaWithdrawnPapersResponse:
    try:
        result = db.execute(
            text(
                """
                DELETE FROM paper p
                WHERE p.status = 'withdrawn'
                  AND EXISTS (
                      SELECT 1
                      FROM paper_author pa
                      JOIN app_user u ON u.user_id = pa.author_id
                      WHERE pa.paper_id = p.paper_id
                        AND u.email = :email
                        AND pa.is_corresponding = TRUE
                  )
                RETURNING p.paper_id
                """
            ),
            {"email": AMINA_EMAIL},
        )
        deleted_ids = sorted(row[0] for row in result.fetchall())
        db.commit()
    except Exception:
        db.rollback()
        raise

    return DeleteAminaWithdrawnPapersResponse(
        deleted_papers=len(deleted_ids),
        deleted_paper_ids=deleted_ids,
    )


# Requirement 1.9, 2.0, 2.0a, 2.4.2 — Atomically delete empty sessions in Astana conferences while preserving non-empty sessions and all conferences.
@router.post(
    "/delete-empty-astana-sessions",
    response_model=DeleteEmptyAstanaSessionsResponse,
)
def delete_empty_astana_sessions(
    db: Session = Depends(get_db),
) -> DeleteEmptyAstanaSessionsResponse:
    try:
        result = db.execute(
            text(
                """
                DELETE FROM conference_session cs
                USING conference c
                WHERE cs.conference_id = c.conference_id
                  AND c.city = 'Astana'
                  AND NOT EXISTS (
                      SELECT 1
                      FROM paper p
                      WHERE p.session_id = cs.session_id
                  )
                RETURNING cs.session_id
                """
            )
        )
        deleted_ids = sorted(row[0] for row in result.fetchall())
        db.commit()
    except Exception:
        db.rollback()
        raise

    return DeleteEmptyAstanaSessionsResponse(
        deleted_sessions=len(deleted_ids),
        deleted_session_ids=deleted_ids,
    )
