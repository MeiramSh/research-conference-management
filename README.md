# Research conference management service

A FastAPI, SQLAlchemy, and PostgreSQL web application for managing academic conferences, tracks, users (authors and reviewers), paper submissions with version history, peer reviews, and presentation sessions.

## 1. Software and environment

Tested with Python 3.13.5 (`requires-python >= 3.11`) and PostgreSQL 17.11 locally. The Docker setup uses `postgres:16`.

Runtime dependencies (pinned in `requirements.txt` and `uv.lock`):
- `fastapi==0.165.0`
- `uvicorn==0.54.0`
- `sqlalchemy==2.1.9`
- `psycopg2-binary==2.9.13`
- `pydantic==2.14.4`
- `starlette==1.10.0`
- `requests==2.34.2` (used by `demo.py`)

You need `uv` or `pip` with `venv`, PostgreSQL client tools (`createdb`, `psql`, `pg_dump`), and optionally Docker Compose v2 for containerized deployment.

## 2. Database

### Restoration

Restore schema, view, and sample data from the plain-text dump:

```bash
createdb conference_db
psql -v ON_ERROR_STOP=1 -d conference_db -f database_export.sql
```

You can also initialize or reset the database through `seed.py`:

```bash
DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/conference_db uv run python seed.py --reset
```

Running `seed.py` without `--reset` creates missing tables and views and inserts sample rows only if `app_user` is empty. With `--reset`, it truncates all 15 tables with `RESTART IDENTITY CASCADE`, inserts the sample dataset, and prints `TABLE <name>: <count>` for every table.

### Schema overview

All text columns use PostgreSQL `TEXT`, session times use `TIME WITHOUT TIME ZONE`, and upload timestamps use `TIMESTAMP WITHOUT TIME ZONE`. Only four columns allow `NULL`: `author.orcid`, `paper.session_id`, `paper_version.change_note`, and `review.confidential_comments`.

| Table | Primary key | Foreign keys (`ON DELETE`) | `UNIQUE` and `CHECK` constraints |
|---|---|---|---|
| `app_user` | `user_id` (serial) | none | `UNIQUE(email)` |
| `author` | `author_id` | `app_user(user_id)` `CASCADE` | `orcid` nullable |
| `author_research_area` | `(author_id, area_label)` | `author(author_id)` `CASCADE` | none |
| `reviewer` | `reviewer_id` | `app_user(user_id)` `CASCADE` | `years_experience >= 0` |
| `reviewer_expertise` | `(reviewer_id, area_label)` | `reviewer(reviewer_id)` `CASCADE` | none |
| `conference` | `conference_id` (serial) | none | `end_date >= start_date` |
| `conference_host` | `(conference_id, host_name)` | `conference(conference_id)` `CASCADE` | none |
| `conference_reviewer` | `(conference_id, reviewer_id)` | `conference(conference_id)` `CASCADE`; `reviewer(reviewer_id)` `CASCADE` | none |
| `track` | `track_id` (serial) | `conference(conference_id)` `RESTRICT`; `reviewer(reviewer_id)` `RESTRICT` | none |
| `conference_session` | `session_id` (serial) | `conference(conference_id)` `RESTRICT`; `reviewer(reviewer_id)` `RESTRICT` | `end_time > start_time` |
| `paper` | `paper_id` (serial) | `track(track_id)` `RESTRICT`; `conference_session(session_id)` `SET NULL` | `status IN ('submitted','under review','accepted','rejected','withdrawn')`; `session_id` nullable |
| `paper_keyword` | `(paper_id, keyword)` | `paper(paper_id)` `CASCADE` | none |
| `paper_author` | `(paper_id, author_id)` | `paper(paper_id)` `CASCADE`; `author(author_id)` `RESTRICT` | `UNIQUE(paper_id, author_position)`; `author_position > 0` |
| `paper_version` | `(paper_id, version_no)` | `paper(paper_id)` `CASCADE` | `version_no > 0`; `change_note` nullable |
| `review` | `review_id` (serial) | `paper(paper_id)` `CASCADE`; `reviewer(reviewer_id)` `RESTRICT` | `UNIQUE(paper_id, reviewer_id)`; `overall_score BETWEEN 1 AND 5`; `recommendation IN ('accept','reject')`; `confidential_comments` nullable |

### View `accepted_paper_schedule`

Created with `CREATE OR REPLACE VIEW`, joining `paper`, `track`, `conference`, `conference_session`, `app_user` (for the session chair), `paper_author` (`is_corresponding = TRUE`), and `app_user` (for the corresponding author). It filters to `paper.session_id IS NOT NULL AND paper.status = 'accepted'`, so unscheduled accepted papers are excluded.

Columns in order: `paper_id`, `paper_title`, `conference_id`, `conference_acronym`, `track_name`, `session_id`, `session_title`, `session_date`, `start_time`, `end_time`, `room_label`, `chair_full_name`, `corresponding_author_full_name`, `corresponding_author_email`.

`GET /schedule/accepted-papers` queries this view directly and orders rows by `conference_id, session_date, start_time, session_id, paper_id`.

### Database triggers

This schema contains no database triggers. Relational integrity comes from declarative PostgreSQL constraints (`1.2`, `1.5` to `1.9`), and cross-table checks run inside application transactions (`1.10`, `1.11`, `3.2`).

## 3. Application

### Installation and configuration

Install dependencies with `uv` or `pip`:

```bash
uv sync
```

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and set `DATABASE_URL` (plus `PORT` and `BASE_URL` if needed).

### Running the server

Local PostgreSQL:

```bash
DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/conference_db \
  uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Docker Compose (uses named volume `pgdata:/var/lib/postgresql/data` for persistent storage):

```bash
docker compose up --build -d
docker compose exec app uv run python seed.py --reset
```

### Endpoints and demonstration

Open `/` for the static HTML interface, `/docs` for Swagger UI, and `/openapi.json` for the OpenAPI schema. `GET /health` checks PostgreSQL connectivity.

- Read-only reference routes: `GET /conferences`, `/conferences/{conference_id}`, `/conferences/{conference_id}/hosts`, `/conferences/{conference_id}/reviewers`, `/tracks`, `/tracks/{track_id}`
- Full CRUD routes (`3.1`): `/users`, `/users/{user_id}`, `/papers`, `/papers/{paper_id}`, `/papers/{paper_id}/versions`, `/papers/{paper_id}/versions/{version_no}`, `/reviews`, `/reviews/{review_id}`, `/sessions`, `/sessions/{session_id}`, `/sessions/{session_id}/papers/{paper_id}`
- Analytical and view routes:
  - `GET /analytics/tracks` (`2.6.1`): distinct paper and author counts per track
  - `GET /analytics/reviewers` (`2.6.2`): completed review count and average score per reviewer
  - `GET /analytics/conferences` (`2.6.3`): total papers, accepted papers, and average review score per conference
  - `GET /analytics/reviewers/above-average` (`2.6.4`): reviewers above the exact global average (zero-review reviewers included in the denominator)
  - `GET /analytics/conferences/acceptance-rates` (`2.7`): acceptance rate over `accepted` + `rejected` papers
  - `GET /schedule/accepted-papers` (`2.8`): scheduled accepted papers from `accepted_paper_schedule`
- Required updates and deletes:
  - `POST /operations/update-arman-phone` (`2.3.1`)
  - `POST /operations/extend-review-deadlines` (`2.3.2`)
  - `POST /operations/delete-amina-withdrawn-papers` (`2.4.1`)
  - `POST /operations/delete-empty-astana-sessions` (`2.4.2`)

Run the demonstration script against a running server:

```bash
DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/conference_db uv run python demo.py
```

`demo.py` resets the database, runs Simple Queries `2.5.1` to `2.5.4` with SQLAlchemy bound parameters, exercises CRUD and validation rejections, runs all analytical endpoints and targeted updates/deletes (showing before and after states), and resets the database back to the baseline seed.

## 4. Business rules and validation

### Check 1: self-review prevention (`1.10`)

A reviewer cannot review a paper they authored. Any violating write returns HTTP `422` and rolls back the transaction. Checked on:
1. `POST /reviews`
2. `PUT /reviews/{review_id}`
3. `PUT /papers/{paper_id}` (if a newly added `author_id` already has a review on that paper)

### Check 2: session assignment validation (`1.11`)

A paper with `session_id IS NOT NULL` must have `status = 'accepted'`, and its track and session must belong to the same conference. Any violating write returns HTTP `422` and rolls back. Checked on:
1. `PUT /sessions/{session_id}/papers/{paper_id}`
2. `PUT /papers/{paper_id}` when changing `status` away from `'accepted'` while assigned
3. `PUT /papers/{paper_id}` when moving `track_id` to another conference while assigned
4. `PUT /sessions/{session_id}` when changing `conference_id` while papers are assigned

### Enforced rules vs. sample-dataset rules

| Rule | Where it is held | Failure behavior |
|---|---|---|
| PK, FK (`CASCADE`/`RESTRICT`/`SET NULL`), `UNIQUE`, `CHECK`, `NOT NULL` (`1.2`, `1.5` to `1.9`) | PostgreSQL | Rollback, HTTP `409` (`SQLSTATE 23xxx`) |
| Check 1 (`1.10`) and Check 2 (`1.11`) | Application code | Rollback, HTTP `422` |
| Compound writes execute atomically | Application + PostgreSQL | Full rollback on any error |
| Non-empty unique `research_areas` / `expertise` on author/reviewer profiles | Pydantic schema | HTTP `422` |
| Paper has >= 1 author, unique positive `author_position`, unique `author_id`, and 1 corresponding author | Pydantic schema | HTTP `422` |
| Paper keeps at least 1 row in `paper_version` | Application code | HTTP `422` on deleting the last version |
| `conference_session.end_time > start_time` | Pydantic + PostgreSQL `CHECK` | HTTP `422` |
| Every user has >= 1 role (author, reviewer, or both) | Sample dataset (`seed.py`) | Allowed to vary via `/users` CRUD |
| Every conference has >= 1 host, track, and reviewer-pool member | Sample dataset (`seed.py`) | Conferences/tracks are read-only in the API |
| Track coordinators and session chairs belong to that conference's reviewer pool | Sample dataset (`seed.py`) | FK checks valid `reviewer_id` only |

## 5. Design assumptions

- Authentication, login, RBAC, and caching are excluded by scope. All endpoints and `/` are open without credentials.
- SQLAlchemy relationships set `passive_deletes=True` so PostgreSQL runs `CASCADE`, `RESTRICT`, and `SET NULL` directly instead of the ORM issuing client-side deletes. Global exception handlers return JSON `{"detail": "..."}` with HTTP `409` for `SQLSTATE 23xxx` integrity errors, `422` for validation or domain rule errors, and `404` for missing path IDs.
- Deletion policies follow ownership: owned child and junction rows cascade (`app_user` to `author`/`reviewer`, profiles to area/expertise/pool rows, `conference` to `conference_host`/`conference_reviewer`, `paper` to `paper_version`/`paper_author`/`paper_keyword`/`review`). Referenced entities restrict deletion (`author` referenced by `paper_author`, `reviewer` referenced by `review`/`track`/`conference_session`, `conference` with tracks/sessions, `track` with papers). Deleting a `conference_session` sets `paper.session_id` to `NULL` so papers are kept.
- `paper_version.version_no` and `uploaded_at` are assigned by the server (`COALESCE(MAX(version_no), 0) + 1`, UTC timestamp). Client-supplied `version_no` or `uploaded_at` values are rejected with `422`. `PUT /papers/{paper_id}` updates paper metadata, authors, and keywords without touching versions.
- `paper.session_id` is read-only on `POST /papers` and `PUT /papers/{paper_id}` (passing it returns `422`). Papers are assigned and unassigned only through `/sessions/{session_id}/papers/{paper_id}`.
- Seeded identifiers used in queries and operations (`1.15`): `arman.armanov@example.com` (updated to `+77773414141` by `2.3.1`), `amina.aminova@example.com` (corresponding author of a withdrawn paper removed by `2.4.1`), and `city = 'Astana'` (conference `AICC2026`, used for the +7/+3 day deadline split in `2.3.2` and empty-session cleanup in `2.4.2`).
