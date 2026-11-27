# Requirement 2.0, 2.6.1, 2.6.2, 2.6.3, 2.6.4, 2.7 - Database-side complex analytical queries and derived acceptance rate.
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import (
    AboveAverageReviewerRead,
    ConferenceAcceptanceRateRead,
    ConferenceAnalyticsRead,
    ReviewerAnalyticsRead,
    TrackAnalyticsRead,
)

router = APIRouter(prefix="/analytics", tags=["analytics"])


# Requirement 2.0, 2.6.1 - Complex Query: distinct papers and distinct authors per track (including empty tracks).
@router.get("/tracks", response_model=list[TrackAnalyticsRead])
def get_track_analytics(db: Session = Depends(get_db)) -> list[TrackAnalyticsRead]:
    rows = db.execute(
        text(
            """
            SELECT
                t.track_id,
                t.name AS track_name,
                t.conference_id,
                COUNT(DISTINCT p.paper_id)::int AS distinct_papers,
                COUNT(DISTINCT pa.author_id)::int AS distinct_authors
            FROM track t
            LEFT JOIN paper p ON p.track_id = t.track_id
            LEFT JOIN paper_author pa ON pa.paper_id = p.paper_id
            GROUP BY t.track_id, t.name, t.conference_id
            ORDER BY t.track_id ASC
            """
        )
    ).mappings().all()

    return [
        TrackAnalyticsRead(
            track_id=row["track_id"],
            track_name=row["track_name"],
            conference_id=row["conference_id"],
            distinct_papers=row["distinct_papers"],
            distinct_authors=row["distinct_authors"],
        )
        for row in rows
    ]


# Requirement 2.0, 2.6.2 - Complex Query: completed review count and average overall score per reviewer (including zero-review reviewers).
@router.get("/reviewers", response_model=list[ReviewerAnalyticsRead])
def get_reviewer_analytics(
    db: Session = Depends(get_db),
) -> list[ReviewerAnalyticsRead]:
    rows = db.execute(
        text(
            """
            SELECT
                rv.reviewer_id,
                (u.given_name || ' ' || u.surname) AS full_name,
                COUNT(r.review_id)::int AS completed_reviews,
                ROUND(AVG(r.overall_score)::numeric, 2) AS average_overall_score
            FROM reviewer rv
            JOIN app_user u ON u.user_id = rv.reviewer_id
            LEFT JOIN review r ON r.reviewer_id = rv.reviewer_id
            GROUP BY rv.reviewer_id, u.given_name, u.surname
            ORDER BY rv.reviewer_id ASC
            """
        )
    ).mappings().all()

    return [
        ReviewerAnalyticsRead(
            reviewer_id=row["reviewer_id"],
            full_name=row["full_name"],
            completed_reviews=row["completed_reviews"],
            average_overall_score=(
                float(row["average_overall_score"])
                if row["average_overall_score"] is not None
                else None
            ),
        )
        for row in rows
    ]


# Requirement 2.0, 2.6.4 - Complex Query: reviewers exceeding exact database-wide average review count (including zero-review reviewers in denominator).
@router.get("/reviewers/above-average", response_model=list[AboveAverageReviewerRead])
def get_above_average_reviewers(
    db: Session = Depends(get_db),
) -> list[AboveAverageReviewerRead]:
    rows = db.execute(
        text(
            """
            WITH reviewer_counts AS (
                SELECT
                    rv.reviewer_id,
                    (u.given_name || ' ' || u.surname) AS full_name,
                    COUNT(r.review_id)::int AS review_count
                FROM reviewer rv
                JOIN app_user u ON u.user_id = rv.reviewer_id
                LEFT JOIN review r ON r.reviewer_id = rv.reviewer_id
                GROUP BY rv.reviewer_id, u.given_name, u.surname
            ),
            global_avg AS (
                SELECT AVG(review_count)::numeric AS exact_avg
                FROM reviewer_counts
            )
            SELECT
                rc.reviewer_id,
                rc.full_name,
                rc.review_count,
                ROUND(ga.exact_avg, 2) AS overall_average_review_count
            FROM reviewer_counts rc
            CROSS JOIN global_avg ga
            WHERE rc.review_count > ga.exact_avg
            ORDER BY rc.review_count DESC, rc.reviewer_id ASC
            """
        )
    ).mappings().all()

    return [
        AboveAverageReviewerRead(
            reviewer_id=row["reviewer_id"],
            full_name=row["full_name"],
            review_count=row["review_count"],
            overall_average_review_count=float(row["overall_average_review_count"]),
        )
        for row in rows
    ]


# Requirement 2.0, 2.6.3 - Complex Query: total papers, accepted papers, and join-multiplication-immune average score per conference (including empty conferences).
@router.get("/conferences", response_model=list[ConferenceAnalyticsRead])
def get_conference_analytics(
    db: Session = Depends(get_db),
) -> list[ConferenceAnalyticsRead]:
    rows = db.execute(
        text(
            """
            WITH paper_stats AS (
                SELECT
                    t.conference_id,
                    COUNT(p.paper_id)::int AS total_papers,
                    COUNT(p.paper_id) FILTER (WHERE p.status = 'accepted')::int AS accepted_papers
                FROM track t
                JOIN paper p ON p.track_id = t.track_id
                GROUP BY t.conference_id
            ),
            review_stats AS (
                SELECT
                    t.conference_id,
                    ROUND(AVG(r.overall_score)::numeric, 2) AS average_overall_score
                FROM track t
                JOIN paper p ON p.track_id = t.track_id
                JOIN review r ON r.paper_id = p.paper_id
                GROUP BY t.conference_id
            )
            SELECT
                c.conference_id,
                c.acronym,
                COALESCE(ps.total_papers, 0)::int AS total_papers,
                COALESCE(ps.accepted_papers, 0)::int AS accepted_papers,
                rs.average_overall_score
            FROM conference c
            LEFT JOIN paper_stats ps ON ps.conference_id = c.conference_id
            LEFT JOIN review_stats rs ON rs.conference_id = c.conference_id
            ORDER BY c.conference_id ASC
            """
        )
    ).mappings().all()

    return [
        ConferenceAnalyticsRead(
            conference_id=row["conference_id"],
            acronym=row["acronym"],
            total_papers=row["total_papers"],
            accepted_papers=row["accepted_papers"],
            average_overall_score=(
                float(row["average_overall_score"])
                if row["average_overall_score"] is not None
                else None
            ),
        )
        for row in rows
    ]


# Requirement 2.0, 2.7 - Derived Attribute: conference acceptance rate = 100.0 * accepted / (accepted + rejected), NULL when denominator is 0.
@router.get(
    "/conferences/acceptance-rates",
    response_model=list[ConferenceAcceptanceRateRead],
)
def get_conference_acceptance_rates(
    db: Session = Depends(get_db),
) -> list[ConferenceAcceptanceRateRead]:
    rows = db.execute(
        text(
            """
            WITH paper_decisions AS (
                SELECT
                    t.conference_id,
                    COUNT(p.paper_id) FILTER (WHERE p.status = 'accepted')::int AS accepted_count,
                    COUNT(p.paper_id) FILTER (WHERE p.status = 'rejected')::int AS rejected_count
                FROM track t
                JOIN paper p ON p.track_id = t.track_id
                GROUP BY t.conference_id
            )
            SELECT
                c.conference_id,
                c.acronym,
                COALESCE(pd.accepted_count, 0)::int AS accepted_count,
                COALESCE(pd.rejected_count, 0)::int AS rejected_count,
                CASE
                    WHEN COALESCE(pd.accepted_count, 0) + COALESCE(pd.rejected_count, 0) = 0 THEN NULL
                    ELSE ROUND(
                        100.0 * COALESCE(pd.accepted_count, 0)::numeric
                        / (COALESCE(pd.accepted_count, 0) + COALESCE(pd.rejected_count, 0)),
                        2
                    )
                END AS acceptance_rate
            FROM conference c
            LEFT JOIN paper_decisions pd ON pd.conference_id = c.conference_id
            ORDER BY c.conference_id ASC
            """
        )
    ).mappings().all()

    return [
        ConferenceAcceptanceRateRead(
            conference_id=row["conference_id"],
            acronym=row["acronym"],
            accepted_count=row["accepted_count"],
            rejected_count=row["rejected_count"],
            acceptance_rate=(
                float(row["acceptance_rate"])
                if row["acceptance_rate"] is not None
                else None
            ),
        )
        for row in rows
    ]
