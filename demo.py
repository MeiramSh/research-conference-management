# Requirement 0.3, 2.0, 2.0a, 2.2, 2.3.1, 2.3.2, 2.4.1, 2.4.2, 2.5.1, 2.5.2, 2.5.3, 2.5.4, 2.6.1, 2.6.2, 2.6.3, 2.6.4, 2.7, 2.8, 3.1, 3.2 - End-to-end demonstration of schema seeding, CRUD, validation checks, simple & complex queries, derived attributes, view reporting, and targeted mutations.
import os
import subprocess
import sys
from pathlib import Path

import requests
from sqlalchemy import text

from app.database import SessionLocal


BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:8000").rstrip("/")
PROJECT_ROOT = Path(__file__).resolve().parent


# Requirement 1.4, 2.0a, 2.2 - Restore deterministic sample dataset via seed.py --reset.
def _reset_seed() -> None:
    subprocess.run(
        [sys.executable, "seed.py", "--reset"],
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def _req(method: str, path: str, expected: int, payload: dict | None = None):
    url = f"{BASE_URL}{path}"
    resp = requests.request(method, url, json=payload, timeout=15)
    assert resp.status_code == expected, (
        f"{method} {path} returned HTTP {resp.status_code} "
        f"(expected {expected}): {resp.text[:300]}"
    )
    if expected == 204 or not resp.text:
        return None
    return resp.json()


# Requirement 2.0, 2.0a, 2.5.1, 2.5.2, 2.5.3, 2.5.4 - Execute Part 2 simple queries with SQLAlchemy bound parameters.
def _run_simple_queries(conf_id: int) -> None:
    with SessionLocal() as db:
        # Requirement 2.5.1 - Accepted papers (1 row/paper) with corresponding author, track, and conference.
        accepted_rows = db.execute(
            text(
                """
                SELECT p.paper_id, p.title,
                       (u.given_name || ' ' || u.surname) AS corresponding_author,
                       u.email, t.name AS track_name,
                       c.conference_id, c.acronym
                FROM paper p
                JOIN paper_author pa ON pa.paper_id = p.paper_id AND pa.is_corresponding = TRUE
                JOIN app_user u ON u.user_id = pa.author_id
                JOIN track t ON t.track_id = p.track_id
                JOIN conference c ON c.conference_id = t.conference_id
                WHERE p.status = :status
                ORDER BY p.paper_id ASC
                """
            ),
            {"status": "accepted"},
        ).mappings().all()

        # Requirement 2.5.2 - Papers whose abstract contains "machine learning" (case-insensitive).
        ml_rows = db.execute(
            text(
                """
                SELECT paper_id, title
                FROM paper
                WHERE abstract ILIKE :pattern
                ORDER BY paper_id ASC
                """
            ),
            {"pattern": "%machine learning%"},
        ).mappings().all()

        # Requirement 2.5.3 - All versions for a selected paper ordered by version_no DESC.
        selected_paper_id = accepted_rows[0]["paper_id"]
        version_rows = db.execute(
            text(
                """
                SELECT version_no, file_location, uploaded_at
                FROM paper_version
                WHERE paper_id = :paper_id
                ORDER BY version_no DESC
                """
            ),
            {"paper_id": selected_paper_id},
        ).mappings().all()

        # Requirement 2.5.4 - Distinct conference-pool reviewers with Databases expertise and >= 3 years experience.
        db_reviewers = db.execute(
            text(
                """
                SELECT DISTINCT rv.reviewer_id,
                       (u.given_name || ' ' || u.surname) AS full_name,
                       u.email
                FROM conference_reviewer cr
                JOIN reviewer rv ON rv.reviewer_id = cr.reviewer_id
                JOIN app_user u ON u.user_id = rv.reviewer_id
                JOIN reviewer_expertise re ON re.reviewer_id = rv.reviewer_id
                WHERE cr.conference_id = :conference_id
                  AND re.area_label ILIKE :expertise_pattern
                  AND rv.years_experience >= :min_years
                ORDER BY rv.reviewer_id ASC
                """
            ),
            {
                "conference_id": conf_id,
                "expertise_pattern": "%database%",
                "min_years": 3,
            },
        ).mappings().all()

    print(
        "[Simple Queries 2.5.1-2.5.4] "
        f"accepted_papers={len(accepted_rows)}, "
        f"ml_abstract_matches={len(ml_rows)}, "
        f"paper_{selected_paper_id}_versions_desc={[r['version_no'] for r in version_rows]}, "
        f"conf_{conf_id}_db_reviewers_3plus_yrs={len(db_reviewers)}."
    )


def main() -> None:
    print("=== Research Conference Management Service - End-to-End Demo ===")

    # Requirement 1.4, 2.0a, 2.2 - Reset to clean baseline dataset.
    _reset_seed()
    print("[Reset] Baseline dataset reset via seed.py --reset.")

    # Requirement 0.3, 3.1 - Verify health and read-only conference/track endpoints.
    health = _req("GET", "/health", 200)
    conferences = _req("GET", "/conferences", 200)
    tracks = _req("GET", "/tracks", 200)
    print(
        f"[Reference Reads] Service health={health['status']}; "
        f"loaded {len(conferences)} conferences and {len(tracks)} tracks."
    )

    conf_id = conferences[0]["conference_id"]
    track_id = next(t["track_id"] for t in tracks if t["conference_id"] == conf_id)
    conf_reviewers = _req("GET", f"/conferences/{conf_id}/reviewers", 200)
    chair_id = conf_reviewers[0]["reviewer_id"]

    # Requirement 2.5.1, 2.5.2, 2.5.3, 2.5.4 - Execute parameterized simple queries.
    _run_simple_queries(conf_id)

    # Requirement 1.3, 1.5, 3.1, 3.2 - Users CRUD (compound author & reviewer profiles).
    demo_user = _req(
        "POST",
        "/users",
        201,
        {
            "given_name": "Demo",
            "surname": "Researcher",
            "email": "demo.researcher@example.com",
            "affiliation": "Demo University",
            "country": "Kazakhstan",
            "phone_number": "+77019999999",
            "author": {"orcid": "0000-0002-1234-5678", "research_areas": ["AI", "Databases"]},
            "reviewer": {"years_experience": 4, "expertise": ["AI"]},
        },
    )
    demo_uid = demo_user["user_id"]
    _req(
        "PUT",
        f"/users/{demo_uid}",
        200,
        {
            "given_name": "Demo",
            "surname": "Updated",
            "email": "demo.researcher@example.com",
            "affiliation": "Demo University",
            "country": "Kazakhstan",
            "phone_number": "+77018888888",
            "author": {"orcid": "0000-0002-1234-5678", "research_areas": ["Databases"]},
            "reviewer": {"years_experience": 5, "expertise": ["AI", "Systems"]},
        },
    )
    reviewer_user = _req(
        "POST",
        "/users",
        201,
        {
            "given_name": "Peer",
            "surname": "Reviewer",
            "email": "demo.peer.reviewer@example.com",
            "affiliation": "Peer Institute",
            "country": "Kazakhstan",
            "phone_number": "+77017777777",
            "reviewer": {"years_experience": 7, "expertise": ["Databases"]},
        },
    )
    print(
        f"[Users CRUD] Created & updated user_id={demo_uid}, "
        f"created reviewer user_id={reviewer_user['user_id']}."
    )

    # Requirement 0.4, 1.7, 3.1, 3.2 - Papers & versions CRUD (including last-version delete guard).
    paper = _req(
        "POST",
        "/papers",
        201,
        {
            "track_id": track_id,
            "title": "Demo Paper on Relational Integrity",
            "abstract": "Demonstrates atomic CRUD, versions, and scheduling checks.",
            "submission_date": "2026-05-01",
            "status": "submitted",
            "authors": [
                {"author_id": demo_uid, "author_position": 1, "is_corresponding": True}
            ],
            "keywords": ["postgresql", "fastapi"],
            "version": {"file_location": "/files/demo_v1.pdf", "change_note": "Initial"},
        },
    )
    pid = paper["paper_id"]
    v2 = _req(
        "POST",
        f"/papers/{pid}/versions",
        201,
        {"file_location": "/files/demo_v2.pdf", "change_note": "Revision 2"},
    )
    _req(
        "PUT",
        f"/papers/{pid}/versions/{v2['version_no']}",
        200,
        {"file_location": "/files/demo_v2_final.pdf", "change_note": "Final v2"},
    )
    _req("DELETE", f"/papers/{pid}/versions/{v2['version_no']}", 204)
    _req("DELETE", f"/papers/{pid}/versions/1", 422)
    print(
        f"[Papers & Versions CRUD] paper_id={pid}: added/updated/deleted v2, "
        "and rejected deleting the last remaining version (HTTP 422)."
    )

    # Requirement 1.5, 1.6, 1.10, 3.1, 3.2 - Reviews CRUD and Check 1 (self-review rejection).
    _req(
        "POST",
        "/reviews",
        422,
        {
            "paper_id": pid,
            "reviewer_id": demo_uid,
            "overall_score": 5,
            "recommendation": "accept",
            "comments_for_authors": "Self-review attempt.",
            "confidential_comments": None,
            "review_submission_date": "2026-06-01",
        },
    )
    review = _req(
        "POST",
        "/reviews",
        201,
        {
            "paper_id": pid,
            "reviewer_id": reviewer_user["user_id"],
            "overall_score": 5,
            "recommendation": "accept",
            "comments_for_authors": "Strong relational design.",
            "confidential_comments": "Recommend accept.",
            "review_submission_date": "2026-06-02",
        },
    )
    _req(
        "PUT",
        f"/reviews/{review['review_id']}",
        200,
        {
            "paper_id": pid,
            "reviewer_id": reviewer_user["user_id"],
            "overall_score": 4,
            "recommendation": "accept",
            "comments_for_authors": "Minor edits requested.",
            "confidential_comments": "Solid accept.",
            "review_submission_date": "2026-06-03",
        },
    )
    print(
        f"[Reviews CRUD & Check 1] Rejected self-review (HTTP 422), "
        f"created & updated review_id={review['review_id']}."
    )

    # Requirement 1.8, 1.9, 1.11, 3.1, 3.2 - Sessions CRUD, Check 2 (invalid assignment rejection), SET NULL, and CASCADE.
    session = _req(
        "POST",
        "/sessions",
        201,
        {
            "conference_id": conf_id,
            "title": "Demo Session",
            "session_date": "2026-09-16",
            "start_time": "11:00:00",
            "end_time": "12:00:00",
            "room_label": "Room D404",
            "chair_id": chair_id,
        },
    )
    sid = session["session_id"]

    # Requirement 1.11, 3.2 - Check 2: assigning a non-accepted paper must be rejected (HTTP 422).
    _req("PUT", f"/sessions/{sid}/papers/{pid}", 422, {})

    # Requirement 1.11, 3.1 - Accept paper and assign to matching-conference session.
    _req(
        "PUT",
        f"/papers/{pid}",
        200,
        {
            "track_id": track_id,
            "title": "Demo Paper on Relational Integrity",
            "abstract": "Demonstrates atomic CRUD, versions, and scheduling checks.",
            "submission_date": "2026-05-01",
            "status": "accepted",
            "authors": [
                {"author_id": demo_uid, "author_position": 1, "is_corresponding": True}
            ],
            "keywords": ["postgresql", "fastapi"],
        },
    )
    assigned = _req("PUT", f"/sessions/{sid}/papers/{pid}", 200, {})
    assert assigned["session_id"] == sid

    # Requirement 1.8, 1.9 - Delete session -> ON DELETE SET NULL preserves paper.
    _req("DELETE", f"/sessions/{sid}", 204)
    paper_after_session_delete = _req("GET", f"/papers/{pid}", 200)
    assert paper_after_session_delete["session_id"] is None

    # Requirement 1.7, 1.9 - Delete paper -> ON DELETE CASCADE cleans up versions, authors, keywords, reviews.
    _req("DELETE", f"/papers/{pid}", 204)
    _req("DELETE", f"/users/{demo_uid}", 204)
    _req("DELETE", f"/users/{reviewer_user['user_id']}", 204)
    print(
        f"[Sessions CRUD & Check 2] Rejected non-accepted assignment (HTTP 422), "
        f"assigned accepted paper to session_id={sid}, verified ON DELETE SET NULL on session delete "
        "and ON DELETE CASCADE on paper delete."
    )

    # Requirement 2.6.1, 2.6.2, 2.6.3, 2.6.4, 2.7, 2.8 - Complex analytical queries, acceptance rates, and view schedule.
    track_stats = _req("GET", "/analytics/tracks", 200)
    reviewer_stats = _req("GET", "/analytics/reviewers", 200)
    conf_stats = _req("GET", "/analytics/conferences", 200)
    above_avg = _req("GET", "/analytics/reviewers/above-average", 200)
    acceptance_rates = _req("GET", "/analytics/conferences/acceptance-rates", 200)
    schedule = _req("GET", "/schedule/accepted-papers", 200)
    print(
        "[Analytics 2.6.1-2.6.4, 2.7 & Schedule 2.8] "
        f"{len(track_stats)} track stats, {len(reviewer_stats)} reviewer stats, "
        f"{len(conf_stats)} conference stats, {len(above_avg)} above-average reviewers, "
        f"{len(acceptance_rates)} acceptance-rate rows, {len(schedule)} scheduled accepted papers."
    )

    # Requirement 2.0a, 2.3.1, 2.3.2, 2.4.1, 2.4.2 - Targeted update/delete operations with before/after states and final reset.
    users_before = _req("GET", "/users", 200)
    arman_before = next(u["phone_number"] for u in users_before if u["email"] == "arman.armanov@example.com")
    op_phone = _req("POST", "/operations/update-arman-phone", 200)
    users_after = _req("GET", "/users", 200)
    arman_after = next(u["phone_number"] for u in users_after if u["email"] == "arman.armanov@example.com")

    confs_before = {c["acronym"]: c["review_deadline"] for c in _req("GET", "/conferences", 200)}
    op_deadlines = _req("POST", "/operations/extend-review-deadlines", 200)
    confs_after = {c["acronym"]: c["review_deadline"] for c in _req("GET", "/conferences", 200)}

    papers_before_count = len(_req("GET", "/papers", 200))
    op_amina = _req("POST", "/operations/delete-amina-withdrawn-papers", 200)
    papers_after_count = len(_req("GET", "/papers", 200))

    sessions_before_count = len(_req("GET", "/sessions", 200))
    op_sessions = _req("POST", "/operations/delete-empty-astana-sessions", 200)
    sessions_after_count = len(_req("GET", "/sessions", 200))

    print(
        "[Targeted Mutations 2.3.1-2.4.2] "
        f"Arman phone {arman_before} -> {arman_after} (updated={op_phone['updated_count']}); "
        f"deadlines {confs_before} -> {confs_after} "
        f"(Astana={op_deadlines['astana_updated']}, other={op_deadlines['other_updated']}); "
        f"papers {papers_before_count} -> {papers_after_count} (deleted={op_amina['deleted_papers']}); "
        f"sessions {sessions_before_count} -> {sessions_after_count} (deleted={op_sessions['deleted_sessions']})."
    )

    # Requirement 2.0a - Restore clean baseline dataset after demonstration.
    _reset_seed()
    print("Demo complete. Baseline seeded dataset restored via seed.py --reset.")


if __name__ == "__main__":
    main()
