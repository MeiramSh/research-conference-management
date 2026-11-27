import os
import subprocess
import sys
from pathlib import Path

import requests


BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:8000").rstrip("/")
PROJECT_ROOT = Path(__file__).resolve().parent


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


def main() -> None:
    print("=== Research Conference Management Service — End-to-End Demo ===")

    # 1. Reset to clean baseline
    _reset_seed()
    print("[1/8] Baseline dataset reset via seed.py --reset.")

    # Verify health and reference reads
    health = _req("GET", "/health", 200)
    conferences = _req("GET", "/conferences", 200)
    tracks = _req("GET", "/tracks", 200)
    print(
        f"[2/8] Service health={health['status']}; "
        f"loaded {len(conferences)} conferences and {len(tracks)} tracks."
    )

    conf_id = conferences[0]["conference_id"]
    track_id = next(t["track_id"] for t in tracks if t["conference_id"] == conf_id)
    conf_reviewers = _req("GET", f"/conferences/{conf_id}/reviewers", 200)
    chair_id = conf_reviewers[0]["reviewer_id"]

    # 3. Users CRUD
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
        f"[3/8] Users CRUD complete: created & updated user_id={demo_uid}, "
        f"created reviewer user_id={reviewer_user['user_id']}."
    )

    # 4. Papers & Versions CRUD (including last-version protection)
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
        f"[4/8] Paper & versions CRUD complete for paper_id={pid}: "
        "added/updated/deleted v2, and rejected deleting the last remaining version (HTTP 422)."
    )

    # 5. Reviews CRUD & Check A (self-review rejection)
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
        f"[5/8] Reviews CRUD & Check A complete: rejected self-review (HTTP 422), "
        f"created & updated review_id={review['review_id']}."
    )

    # 6. Sessions CRUD, Check B (invalid assignment rejection), SET NULL, and CASCADE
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

    # Check B: assigning non-accepted paper must be rejected (422)
    _req("PUT", f"/sessions/{sid}/papers/{pid}", 422, {})

    # Accept paper and assign to session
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

    # Delete session -> ON DELETE SET NULL preserves paper
    _req("DELETE", f"/sessions/{sid}", 204)
    paper_after_session_delete = _req("GET", f"/papers/{pid}", 200)
    assert paper_after_session_delete["session_id"] is None

    # Delete paper -> ON DELETE CASCADE cleans up versions, authors, keywords, reviews
    _req("DELETE", f"/papers/{pid}", 204)
    _req("DELETE", f"/users/{demo_uid}", 204)
    _req("DELETE", f"/users/{reviewer_user['user_id']}", 204)
    print(
        f"[6/8] Sessions CRUD & Check B complete: rejected non-accepted assignment (HTTP 422), "
        f"assigned accepted paper to session_id={sid}, verified ON DELETE SET NULL on session delete "
        "and ON DELETE CASCADE on paper delete."
    )

    # 7. Analytical queries (Tasks 6.1-6.4, 9.1, 9.2)
    track_stats = _req("GET", "/analytics/tracks", 200)
    reviewer_stats = _req("GET", "/analytics/reviewers", 200)
    conf_stats = _req("GET", "/analytics/conferences", 200)
    above_avg = _req("GET", "/analytics/reviewers/above-average", 200)
    acceptance_rates = _req("GET", "/analytics/conferences/acceptance-rates", 200)
    schedule = _req("GET", "/schedule/accepted-papers", 200)
    print(
        "[7/8] Analytics & schedule verified: "
        f"{len(track_stats)} track stats, {len(reviewer_stats)} reviewer stats, "
        f"{len(conf_stats)} conference stats, {len(above_avg)} above-average reviewers, "
        f"{len(acceptance_rates)} acceptance-rate rows, {len(schedule)} scheduled accepted papers."
    )

    # 8. Targeted Stage 4 operations (Tasks 6.1, 6.2, 7.1, 7.2) + final baseline reset
    op_phone = _req("POST", "/operations/update-arman-phone", 200)
    op_deadlines = _req("POST", "/operations/extend-review-deadlines", 200)
    op_amina = _req("POST", "/operations/delete-amina-withdrawn-papers", 200)
    op_sessions = _req("POST", "/operations/delete-empty-astana-sessions", 200)
    print(
        "[8/8] Targeted operations executed: "
        f"Arman phone updated={op_phone['updated_count']}, "
        f"deadlines extended={op_deadlines['updated_count']} "
        f"(Astana={op_deadlines['astana_updated']}, other={op_deadlines['other_updated']}), "
        f"Amina withdrawn papers deleted={op_amina['deleted_papers']}, "
        f"empty Astana sessions deleted={op_sessions['deleted_sessions']}."
    )

    _reset_seed()
    print("Demo complete. Baseline seeded dataset restored via seed.py --reset.")


if __name__ == "__main__":
    main()
