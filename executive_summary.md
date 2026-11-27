# Executive summary

## Project purpose

This project implements a research conference management system backed by a normalized PostgreSQL database, a Python/SQLAlchemy data layer, and a FastAPI web application. It tracks conferences, host institutions, tracks, users with author and reviewer profiles, submitted papers with version history, completed peer reviews, and presentation sessions.

## Technologies used

The backend runs on Python 3.13, FastAPI 0.165, Pydantic 2.14, SQLAlchemy 2.1, psycopg2-binary 2.9, and Uvicorn 0.54. PostgreSQL stores all data (tested on PostgreSQL 17.11 locally and `postgres:16` in Docker Compose). OpenAPI documentation is served at `/docs` and `/openapi.json`, and a plain HTML/CSS/JS frontend (`app/static/index.html`, `app/static/style.css`) is served at `/`. Packaging uses `pyproject.toml`, `uv.lock`, `requirements.txt`, `Dockerfile`, and `docker-compose.yml`.

## Main implemented functionality

The database consists of 15 tables (`app_user`, `author`, `author_research_area`, `reviewer`, `reviewer_expertise`, `conference`, `conference_host`, `conference_reviewer`, `track`, `conference_session`, `paper`, `paper_keyword`, `paper_author`, `paper_version`, `review`) with 19 foreign keys (11 `CASCADE`, 7 `RESTRICT`, 1 `SET NULL`), 3 unique constraints, 8 check constraints, and no database triggers.

The API supports full CRUD on `/users`, `/papers` (including `/versions`), `/reviews`, and `/sessions` (including `/sessions/{session_id}/papers/{paper_id}`), plus read-only endpoints for `/conferences` and `/tracks`. Authentication and RBAC are excluded per project scope.

## Database and analytical queries

All queries run in PostgreSQL through SQLAlchemy with bound parameters. `demo.py` runs Simple Queries `2.5.1` to `2.5.4` (accepted papers with corresponding author, track, and conference; case-insensitive `"machine learning"` abstract search; paper versions ordered descending; conference-pool reviewers with Databases expertise and at least 3 years of experience).

The REST API exposes the complex queries and view operations:
- `GET /analytics/tracks` (`2.6.1`): distinct papers and authors per track, including empty tracks.
- `GET /analytics/reviewers` (`2.6.2`): completed review counts and mean scores per reviewer, including reviewers with zero reviews.
- `GET /analytics/conferences` (`2.6.3`): total papers, accepted papers, and mean review scores per conference using pre-aggregated CTEs so multi-author or multi-version joins do not inflate counts or averages.
- `GET /analytics/reviewers/above-average` (`2.6.4`): reviewers exceeding the exact global average across all reviewers (zero-review reviewers included in the denominator).
- `GET /analytics/conferences/acceptance-rates` (`2.7`): acceptance percentage over `accepted` and `rejected` papers, returning `null` when no decisions exist.
- `GET /schedule/accepted-papers` (`2.8`): queries the `accepted_paper_schedule` view directly, excluding unscheduled accepted papers and ordering by `conference_id, session_date, start_time, session_id, paper_id`.

Targeted update and delete operations run in single transactions via `POST /operations/update-arman-phone` (`2.3.1`), `POST /operations/extend-review-deadlines` (`2.3.2`), `POST /operations/delete-amina-withdrawn-papers` (`2.4.1`), and `POST /operations/delete-empty-astana-sessions` (`2.4.2`).

## Validation rules

PostgreSQL enforces primary keys, foreign keys, unique constraints, check constraints, and `NOT NULL` rules; `SQLSTATE 23xxx` failures roll back the transaction and return HTTP `409`. Application code enforces Check 1 (`1.10`, self-review prevention on review create/update and paper author replacement) and Check 2 (`1.11`, session assignment rules on paper assignment, paper status/track updates, and session conference updates), returning HTTP `422` with full rollback on violation. Deleting a paper's sole remaining version is also rejected with `422`.

## Demonstration and deployment status

`database_export.sql` contains a plain-text `pg_dump` export of the schema, view, and seeded dataset, verified by restoring cleanly into a fresh PostgreSQL database with `psql -v ON_ERROR_STOP=1`. `demo.py` resets the database via `seed.py --reset`, runs the full workflow against the API, and restores the clean baseline. `Dockerfile` and `docker-compose.yml` package the application with a named PostgreSQL volume (`pgdata:/var/lib/postgresql/data`) for persistent deployment.
