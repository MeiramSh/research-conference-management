# Requirement 2.0, 2.8 — View Operation querying PostgreSQL view accepted_paper_schedule directly.
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import AcceptedPaperScheduleRead

router = APIRouter(prefix="/schedule", tags=["schedule"])


# Requirement 2.0, 2.8 — Query view accepted_paper_schedule (14 columns, scheduled accepted papers only) with deterministic ordering.
@router.get("/accepted-papers", response_model=list[AcceptedPaperScheduleRead])
def get_accepted_papers_schedule(
    db: Session = Depends(get_db),
) -> list[AcceptedPaperScheduleRead]:
    rows = db.execute(
        text(
            """
            SELECT
                paper_id,
                paper_title,
                conference_id,
                conference_acronym,
                track_name,
                session_id,
                session_title,
                session_date,
                start_time,
                end_time,
                room_label,
                chair_full_name,
                corresponding_author_full_name,
                corresponding_author_email
            FROM accepted_paper_schedule
            ORDER BY
                conference_id ASC,
                session_date ASC,
                start_time ASC,
                session_id ASC,
                paper_id ASC
            """
        )
    ).mappings().all()

    return [
        AcceptedPaperScheduleRead(
            paper_id=row["paper_id"],
            paper_title=row["paper_title"],
            conference_id=row["conference_id"],
            conference_acronym=row["conference_acronym"],
            track_name=row["track_name"],
            session_id=row["session_id"],
            session_title=row["session_title"],
            session_date=row["session_date"],
            start_time=row["start_time"].strftime("%H:%M:%S"),
            end_time=row["end_time"].strftime("%H:%M:%S"),
            room_label=row["room_label"],
            chair_full_name=row["chair_full_name"],
            corresponding_author_full_name=row["corresponding_author_full_name"],
            corresponding_author_email=row["corresponding_author_email"],
        )
        for row in rows
    ]
