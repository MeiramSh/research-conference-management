# Executive Summary — Research Conference Management Service

## Project Purpose
The Research Conference Management Service is a relational web application prototype designed to manage the end-to-end academic conference lifecycle: conferences and host institutions, tracks and reviewer pools, multi-role users (authors and reviewers), paper submissions with version history, peer reviews, presentation session scheduling, analytical reporting, and targeted batch maintenance operations.

## Technologies Used
- **Backend & API:** Python 3.13, FastAPI 0.165, Pydantic 2.14, Uvicorn 0.54 (native OpenAPI 3 / Swagger UI at `/docs` and `/openapi.json`)
- **Persistence & ORM:** SQLAlchemy 2.1, psycopg2-binary 2.9, PostgreSQL (17.11 local; `postgres:16` in Docker Compose)
- **Web Interface:** Minimal zero-build static HTML/CSS/JavaScript frontend (`app/static/index.html`, `app/static/style.css`) served at `GET /`
- **Packaging & Deployment:** `pyproject.toml`, `uv.lock`, `requirements.txt`, `Dockerfile`, and `docker-compose.yml` with persistent named PostgreSQL storage (`pgdata:/var/lib/postgresql/data`)

## Main Implemented Functionality
- **15-Table Normalized Relational Schema:** Implements `app_user`, `author`, `author_research_area`, `reviewer`, `reviewer_expertise`, `conference`, `conference_host`, `conference_reviewer`, `track`, `conference_session`, `paper`, `paper_keyword`, `paper_author`, `paper_version`, and `review` with exact PostgreSQL types, 4 nullable columns, 19 foreign keys (`11 CASCADE`, `7 RESTRICT`, `1 SET NULL`), 3 unique constraints, 8 check constraints, and zero database triggers.
- **Full Compound CRUD:** Atomic transactional endpoints across `/users`, `/papers` (with `/versions`), `/reviews`, and `/sessions` (with `/sessions/{session_id}/papers/{paper_id}`), alongside read-only reference endpoints for `/conferences*` and `/tracks*`.
- **Interactive Interfaces:** Browser Web UI at `GET /` and interactive Swagger documentation at `GET /docs` requiring no authentication per approved scope.

## Database & Analytical Query Functionality
- **Simple Queries (`2.5.1`–`2.5.4`):** Demonstrated via SQLAlchemy parameterized queries in `demo.py` (accepted papers with corresponding author/track/conference, case-insensitive `"machine learning"` abstract search, descending paper version listing, and conference-pool Databases reviewers with `>= 3` years experience).
- **Join-Multiplication-Immune Analytics (`2.6.1`–`2.6.4`, `2.7`):** Single-statement SQL/CTE endpoints for track distinct paper and author counts (`GET /analytics/tracks`, Requirement `2.6.1`), reviewer workloads and mean scores (`GET /analytics/reviewers`, Requirement `2.6.2`), conference submission/acceptance/score summaries (`GET /analytics/conferences`, Requirement `2.6.3`), reviewers strictly exceeding the exact global average across all reviewers including zero-reviewers (`GET /analytics/reviewers/above-average`, Requirement `2.6.4`), and conference acceptance rates over decided papers (`GET /analytics/conferences/acceptance-rates`, Requirement `2.7`).
- **PostgreSQL View Reporting (`2.8`):** `GET /schedule/accepted-papers` queries the `accepted_paper_schedule` PostgreSQL view directly with deterministic 5-key sorting and automatic exclusion of unscheduled papers.
- **Targeted Transactional Operations (`2.3.1`–`2.4.2`):** Email-strict phone update for Arman Armanov (`POST /operations/update-arman-phone`, Requirement `2.3.1`), single-statement conditional deadline extension (`+7` days for `Astana`, `+3` days otherwise via `POST /operations/extend-review-deadlines`, Requirement `2.3.2`), cascade deletion of Amina Aminova's withdrawn corresponding papers (`POST /operations/delete-amina-withdrawn-papers`, Requirement `2.4.1`), and deletion of empty Astana sessions (`POST /operations/delete-empty-astana-sessions`, Requirement `2.4.2`).

## Validation Rules & Integrity Guarantees
- **Check 1 (`1.10` — Self-Review Prevention):** Prevents any author from reviewing their own paper across `POST /reviews`, `PUT /reviews/{review_id}`, and `PUT /papers/{paper_id}` (HTTP `422` with complete rollback).
- **Check 2 (`1.11` — Session Assignment Invariants):** Guarantees every scheduled paper is `'accepted'` and belongs to the same conference as its session across assignment (`PUT /sessions/{id}/papers/{id}`), paper status/track updates (`PUT /papers/{id}`), and session conference updates (`PUT /sessions/{id}`).
- **Declarative Integrity & Rollbacks (`1.2`, `1.5`–`1.9`, `3.2`):** All `SQLSTATE 23xxx` database violations (unique, check, foreign key, and `ON DELETE RESTRICT`) roll back the active transaction and return HTTP `409 Conflict`; schema and domain violations return HTTP `422 Unprocessable Entity`.

## Demonstration & Deployment Status
- **Reproducible Database Export:** `database_export.sql` provides a portable plain-text `pg_dump` export (complete DDL, constraints, `accepted_paper_schedule` view, and seeded dataset) verified via clean restoration into a fresh PostgreSQL database with `psql -v ON_ERROR_STOP=1`.
- **Automated Demonstration:** `demo.py` resets the baseline via `seed.py --reset`, executes the full CRUD, constraint/check rejection, analytics, and operational workflow against the live server, and restores the clean baseline.
- **Deployment Readiness:** Configured for single-command containerized deployment (`docker compose up --build -d`) with persistent PostgreSQL storage (`pgdata:/var/lib/postgresql/data`) as well as local `uv` or `pip` execution.
