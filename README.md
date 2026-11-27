# Research Conference Management Service (Prototype)

A monolithic relational web application built with **Python**, **FastAPI**, **SQLAlchemy**, and **PostgreSQL** for managing research conferences, tracks, authors, reviewers, papers and versions, peer reviews, presentation sessions, analytical reports, and targeted batch operations.

---

## 1. Software and Environment

### Verified Runtime Versions
- **Python:** `3.13.5` (`requires-python >= 3.11`)
- **PostgreSQL:** `17.11` (`psql` / `pg_dump` 17.11 locally; Docker Compose targets `postgres:16`)

### Pinned Python Dependencies (from `requirements.txt` / `uv.lock`)
| Package | Pinned Version | Role |
|---|---|---|
| `fastapi` | `0.165.0` | REST API framework + native OpenAPI/Swagger UI |
| `uvicorn` | `0.54.0` | ASGI HTTP server |
| `sqlalchemy` | `2.1.9` | Relational schema, ORM, and transactional SQL layer |
| `psycopg2-binary` | `2.9.13` | PostgreSQL database adapter |
| `pydantic` | `2.14.4` | Request/response schema validation |
| `starlette` | `1.10.0` | ASGI foundation and static file serving |
| `requests` | `2.34.2` | HTTP client used by `demo.py` |
| `pytest` | `9.2.0` | Test runner (included in locked environment) |

### Required Tools
- `uv` (recommended) **or** `pip` + `venv`
- PostgreSQL client utilities (`psql`, `createdb`, `pg_dump`)
- Optional: Docker & Docker Compose v2 for containerized deployment with persistent PostgreSQL storage

---

## 2. Database

### 2.1 Restoration Instructions

**Option A — Restore directly from `database_export.sql` (schema + view + sample data):**
```bash
createdb conference_db
psql -v ON_ERROR_STOP=1 -d conference_db -f database_export.sql
```

**Option B — Initialize and re-seed programmatically via `seed.py`:**
```bash
DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/conference_db uv run python seed.py --reset
```
- `uv run python seed.py` (without `--reset`) is idempotent: it creates tables/constraints/views if missing and inserts the sample dataset only when the database is empty.
- `uv run python seed.py --reset` truncates all 15 tables with `RESTART IDENTITY CASCADE` and re-inserts the exact deterministic sample dataset (printing `TABLE <name>: <count>` for all 15 tables).

### 2.2 Schema Overview (15 Normalized Tables)

All string columns use PostgreSQL `TEXT`, timestamps use `TIMESTAMP WITHOUT TIME ZONE`, times use `TIME WITHOUT TIME ZONE`, and only **4 columns** across the entire database are nullable (`author.orcid`, `paper.session_id`, `paper_version.change_note`, `review.confidential_comments`).

| Table | Primary Key | Foreign Keys (`ON DELETE` Action) | `UNIQUE` & `CHECK` Constraints |
|---|---|---|---|
| `app_user` | `user_id` (SERIAL) | — | `UNIQUE(email)` |
| `author` | `author_id` | `author_id -> app_user(user_id)` (`CASCADE`) | `orcid` nullable |
| `author_research_area` | `(author_id, area_label)` | `author_id -> author(author_id)` (`CASCADE`) | — |
| `reviewer` | `reviewer_id` | `reviewer_id -> app_user(user_id)` (`CASCADE`) | `CHECK (years_experience >= 0)` |
| `reviewer_expertise` | `(reviewer_id, area_label)` | `reviewer_id -> reviewer(reviewer_id)` (`CASCADE`) | — |
| `conference` | `conference_id` (SERIAL) | — | `CHECK (end_date >= start_date)` |
| `conference_host` | `(conference_id, host_name)` | `conference_id -> conference(conference_id)` (`CASCADE`) | — |
| `conference_reviewer` | `(conference_id, reviewer_id)` | `conference_id -> conference(conference_id)` (`CASCADE`); `reviewer_id -> reviewer(reviewer_id)` (`CASCADE`) | — |
| `track` | `track_id` (SERIAL) | `conference_id -> conference(conference_id)` (`RESTRICT`); `coordinator_id -> reviewer(reviewer_id)` (`RESTRICT`) | — |
| `conference_session` | `session_id` (SERIAL) | `conference_id -> conference(conference_id)` (`RESTRICT`); `chair_id -> reviewer(reviewer_id)` (`RESTRICT`) | `CHECK (end_time > start_time)` |
| `paper` | `paper_id` (SERIAL) | `track_id -> track(track_id)` (`RESTRICT`); `session_id -> conference_session(session_id)` (`SET NULL`) | `CHECK (status IN ('submitted','under review','accepted','rejected','withdrawn'))`; `session_id` nullable |
| `paper_keyword` | `(paper_id, keyword)` | `paper_id -> paper(paper_id)` (`CASCADE`) | — |
| `paper_author` | `(paper_id, author_id)` | `paper_id -> paper(paper_id)` (`CASCADE`); `author_id -> author(author_id)` (`RESTRICT`) | `UNIQUE(paper_id, author_position)`; `CHECK (author_position > 0)` |
| `paper_version` | `(paper_id, version_no)` | `paper_id -> paper(paper_id)` (`CASCADE`) | `CHECK (version_no > 0)`; `change_note` nullable |
| `review` | `review_id` (SERIAL) | `paper_id -> paper(paper_id)` (`CASCADE`); `reviewer_id -> reviewer(reviewer_id)` (`RESTRICT`) | `UNIQUE(paper_id, reviewer_id)`; `CHECK (overall_score BETWEEN 1 AND 5)`; `CHECK (recommendation IN ('accept','reject'))`; `confidential_comments` nullable |

### 2.3 PostgreSQL View: `accepted_paper_schedule`
`accepted_paper_schedule` is defined via `CREATE OR REPLACE VIEW` joining `paper`, `track`, `conference`, `conference_session`, `app_user` (session chair), `paper_author` (`is_corresponding = TRUE`), and `app_user` (corresponding author), filtered to `paper.session_id IS NOT NULL AND paper.status = 'accepted'`.
- **14 Columns (in order):** `paper_id`, `paper_title`, `conference_id`, `conference_acronym`, `track_name`, `session_id`, `session_title`, `session_date`, `start_time`, `end_time`, `room_label`, `chair_full_name`, `corresponding_author_full_name`, `corresponding_author_email`.
- **Exclusion Rule:** Accepted papers with `session_id IS NULL` (unscheduled) are excluded by the view definition.
- **Endpoint Ordering (`GET /schedule/accepted-papers`):** `ORDER BY conference_id ASC, session_date ASC, start_time ASC, session_id ASC, paper_id ASC`.

### 2.4 Database Triggers
**Zero database triggers are implemented in this schema.** All relational constraints are enforced declaratively by PostgreSQL (`PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE`, `CHECK`, `NOT NULL` — Requirements `1.2`, `1.5`–`1.9`), and cross-table domain invariants (**Check 1** / Requirement `1.10` and **Check 2** / Requirement `1.11`) are enforced atomically in application transactions (`3.2`).

---

## 3. Application

### 3.1 Installation

**Using `uv` (recommended):**
```bash
uv sync
```

**Using `pip`:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3.2 Configuration
Copy `.env.example` to `.env` and set `DATABASE_URL` (and optionally `PORT` and `BASE_URL`):
```bash
cp .env.example .env
```
Example variables:
```dotenv
DATABASE_URL=postgresql+psycopg2://conference_user:conference_password@localhost:5432/conference_db
PORT=8000
BASE_URL=http://127.0.0.1:8000
```

### 3.3 Starting the Server

**Local PostgreSQL:**
```bash
DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/conference_db \
  uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

**Docker Compose (with persistent named volume `pgdata:/var/lib/postgresql/data`):**
```bash
docker compose up --build -d
docker compose exec app uv run python seed.py --reset
```

### 3.4 Accessing Interfaces & Executing Required Endpoints

- **Static Web UI:** `http://127.0.0.1:8000/` (interactive browser interface backed by `app/static/index.html` and `app/static/style.css`)
- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **OpenAPI JSON:** `http://127.0.0.1:8000/openapi.json`
- **Health Check:** `GET /health`
- **Read-Only Reference Endpoints:** `GET /conferences`, `GET /conferences/{conference_id}`, `GET /conferences/{conference_id}/hosts`, `GET /conferences/{conference_id}/reviewers`, `GET /tracks`, `GET /tracks/{track_id}`
- **Full CRUD Endpoints:** `/users`, `/users/{user_id}`, `/papers`, `/papers/{paper_id}`, `/papers/{paper_id}/versions`, `/papers/{paper_id}/versions/{version_no}`, `/reviews`, `/reviews/{review_id}`, `/sessions`, `/sessions/{session_id}`, `/sessions/{session_id}/papers/{paper_id}`
- **Required Analytical Queries:**
  - `GET /analytics/tracks` — distinct papers & distinct authors per track (Requirement `2.6.1`)
  - `GET /analytics/reviewers` — completed reviews & average score per reviewer (Requirement `2.6.2`)
  - `GET /analytics/conferences` — total papers, accepted papers & average score per conference (Requirement `2.6.3`)
  - `GET /analytics/reviewers/above-average` — reviewers strictly exceeding exact global average across all reviewers (Requirement `2.6.4`)
  - `GET /analytics/conferences/acceptance-rates` — acceptance percentage over decided (`accepted` + `rejected`) papers (Requirement `2.7`)
  - `GET /schedule/accepted-papers` — scheduled accepted papers queried directly from `accepted_paper_schedule` (Requirement `2.8`)
- **Required Targeted Updates & Deletes:**
  - `POST /operations/update-arman-phone` (Requirement `2.3.1`)
  - `POST /operations/extend-review-deadlines` (Requirement `2.3.2`)
  - `POST /operations/delete-amina-withdrawn-papers` (Requirement `2.4.1`)
  - `POST /operations/delete-empty-astana-sessions` (Requirement `2.4.2`)

### 3.5 End-to-End Automated Demonstration
With the FastAPI server running:
```bash
DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/conference_db uv run python demo.py
```
`demo.py` resets the database via `seed.py --reset` (`1.4`, `2.0a`, `2.2`), executes Simple Queries `2.5.1`–`2.5.4` with SQLAlchemy bound parameters, exercises full CRUD (`3.1`), demonstrates **Check 1** (`1.10`) and **Check 2** (`1.11`) rejections (`3.2`), demonstrates `ON DELETE SET NULL` and `ON DELETE CASCADE` (`1.7`–`1.9`), invokes all 6 analytical/view endpoints (`2.6.1`–`2.6.4`, `2.7`, `2.8`) and all 4 targeted mutations (`2.3.1`–`2.4.2`) with before/after states, and restores the clean seeded baseline at the end.

---

## 4. Business Rules and Validation

### 4.1 Check 1 (Requirement `1.10`) — Self-Review Prevention (HTTP `422` + Full Rollback)
No user may appear as both an author (`paper_author.author_id`) and a reviewer (`review.reviewer_id`) of the same paper. Enforced across **all three triggers**:
1. `POST /reviews` — rejects inserting a review where `reviewer_id` already authors `paper_id`.
2. `PUT /reviews/{review_id}` — rejects updating a review if the resulting `(paper_id, reviewer_id)` is a self-review.
3. `PUT /papers/{paper_id}` — rejects replacing a paper's authors if any supplied `author_id` already has a row in `review` for that `paper_id`.

### 4.2 Check 2 (Requirement `1.11`) — Session Assignment Validation (HTTP `422` + Full Rollback)
Any paper with `paper.session_id IS NOT NULL` must satisfy `paper.status = 'accepted'` **and** `paper.track.conference_id == session.conference_id`. Enforced across **all four triggers**:
1. `PUT /sessions/{session_id}/papers/{paper_id}` — rejects assigning a non-accepted paper or a paper whose track belongs to a different conference.
2. `PUT /papers/{paper_id}` — rejects changing `status` to any value other than `'accepted'` while `session_id IS NOT NULL`.
3. `PUT /papers/{paper_id}` — rejects changing `track_id` to a track in a different conference while `session_id IS NOT NULL`.
4. `PUT /sessions/{session_id}` — rejects changing `conference_id` while one or more papers are assigned to that session.

### 4.3 Enforced Rules vs. Sample-Dataset Guarantees

| Rule / Invariant | Enforcement Mechanism | Behavior on Violation |
|---|---|---|
| All 15 PKs, 19 FKs (`CASCADE`/`RESTRICT`/`SET NULL`), 3 `UNIQUE`s, 8 `CHECK`s, `NOT NULL` (`1.2`, `1.5`–`1.9`) | **PostgreSQL (enforced)** | Transaction rolled back; HTTP `409 Conflict` (`SQLSTATE` class `23`) |
| Check 1 (`1.10` — self-review prevention across 3 write triggers) | **Application code (enforced)** | Transaction rolled back; HTTP `422 Unprocessable Entity` |
| Check 2 (`1.11` — session assignment invariants across 4 write triggers) | **Application code (enforced)** | Transaction rolled back; HTTP `422 Unprocessable Entity` |
| Atomic multi-table transactions on compound writes | **Application code + PostgreSQL (enforced)** | Full rollback on any validation or DB error (zero partial state) |
| Non-empty unique `author.research_areas` and `reviewer.expertise` when profile provided | **Pydantic validation (enforced)** | HTTP `422 Unprocessable Entity` |
| Paper `authors` non-empty, unique `author_id`, unique positive `author_position`, exact 1 `is_corresponding = TRUE` | **Pydantic validation (enforced)** | HTTP `422 Unprocessable Entity` |
| Paper retains `>= 1` version at all times (last-version delete guard) | **Application code (enforced)** | `DELETE /papers/{id}/versions/{vno}` returns HTTP `422` |
| `conference_session.end_time > start_time` | **Pydantic + PostgreSQL CHECK (enforced)** | HTTP `422 Unprocessable Entity` |
| Every user holds `>= 1` role (`author`, `reviewer`, or both) | **Guaranteed by sample dataset (`seed.py`)** | Not blocked by schema; users may hold 0, 1, or 2 roles via CRUD |
| Every conference has `>= 1` host, `>= 1` track, and `>= 1` reviewer-pool member | **Guaranteed by sample dataset (`seed.py`)** | Maintained by baseline seed; `/conferences*` and `/tracks*` are read-only |
| Every `track.coordinator_id` and `conference_session.chair_id` belongs to that conference's `conference_reviewer` pool | **Guaranteed by sample dataset (`seed.py`)** | Maintained by baseline seed; FK enforces valid `reviewer_id` |

---

## 5. Design Assumptions

### 5.1 Architectural Scope & Error Mapping
- Per the approved scope, authentication, JWT/OAuth, RBAC, permission middleware, audit logging, and caching are intentionally excluded.
- All SQLAlchemy relationships use `passive_deletes=True` so PostgreSQL natively executes referential actions.
- Global exception handlers map PostgreSQL `IntegrityError` (`SQLSTATE` class `23`) to HTTP `409` JSON `{"detail": "..."}` and domain rule / Pydantic validation failures to HTTP `422` JSON `{"detail": "..."}`. Missing path resources return HTTP `404`.

### 5.2 Complete Deletion Policy Table

| Parent Table | Child Table(s) / Column | PostgreSQL `ON DELETE` Policy | Resulting Behavior |
|---|---|---|---|
| `app_user` | `author(author_id)`, `reviewer(reviewer_id)` | `ON DELETE CASCADE` | Removes user profiles (cascading areas/expertise/pool); blocked (`409`) if author/reviewer is still referenced by restricted children |
| `author` | `author_research_area(author_id)` | `ON DELETE CASCADE` | Deletes research area labels |
| `author` | `paper_author(author_id)` | `ON DELETE RESTRICT` | Blocks deletion (`409`) if author is linked to any paper |
| `reviewer` | `reviewer_expertise(reviewer_id)`, `conference_reviewer(reviewer_id)` | `ON DELETE CASCADE` | Deletes expertise tags and conference pool memberships |
| `reviewer` | `review(reviewer_id)`, `track(coordinator_id)`, `conference_session(chair_id)` | `ON DELETE RESTRICT` | Blocks deletion (`409`) if reviewer has reviews or coordinates/chairs a track/session |
| `conference` | `conference_host(conference_id)`, `conference_reviewer(conference_id)` | `ON DELETE CASCADE` | Deletes host rows and reviewer pool links |
| `conference` | `track(conference_id)`, `conference_session(conference_id)` | `ON DELETE RESTRICT` | Blocks deletion (`409`) while tracks or sessions exist |
| `track` | `paper(track_id)` | `ON DELETE RESTRICT` | Blocks deletion (`409`) while papers exist in the track |
| `conference_session` | `paper(session_id)` | `ON DELETE SET NULL` | Preserves all papers and resets `paper.session_id` to `NULL` |
| `paper` | `paper_version`, `paper_author`, `paper_keyword`, `review` | `ON DELETE CASCADE` | Deletes all dependent paper children while preserving authors and reviewers |

### 5.3 Paper Versions & Session Assignment Semantics
- **Paper Versions:** `version_no` and `uploaded_at` are strictly server-managed (`version_no = COALESCE(MAX(version_no), 0) + 1`, UTC timestamp). Client-supplied `version_no` or `uploaded_at` fields are rejected with HTTP `422` (`extra="forbid"`). `PUT /papers/{paper_id}` replaces scalar fields, authors, and keywords while preserving existing versions; versions are managed exclusively under `/papers/{paper_id}/versions`. Deleting the sole remaining version returns HTTP `422`.
- **Session Assignments:** `session_id` is read-only on `POST /papers` and `PUT /papers/{paper_id}` (supplying `session_id` returns HTTP `422`). Papers are assigned and unassigned exclusively via `PUT /sessions/{session_id}/papers/{paper_id}` and `DELETE /sessions/{session_id}/papers/{paper_id}`.

### 5.4 Demonstration & Query Identifiers (Requirement `1.15`)
- `arman.armanov@example.com` (`Arman Armanov`, dual author/reviewer): targeted strictly by email in Requirement `2.3.1` (`POST /operations/update-arman-phone` -> `+77773414141`).
- `amina.aminova@example.com` (`Amina Aminova`, author): corresponding author on a `withdrawn` paper targeted by Requirement `2.4.1` (`POST /operations/delete-amina-withdrawn-papers`).
- `city = 'Astana'` (`AICC2026` conference): used by Requirement `2.3.2` (`+7` days for `Astana`, `+3` days for non-`Astana` conferences `ADSS2026` in Almaty and `SAMF2026` in Shymkent) and Requirement `2.4.2` (`POST /operations/delete-empty-astana-sessions`).
- Seeded edge cases: 12 users (author-only, reviewer-only, dual-role), 3 conferences (including empty `SAMF2026`), 6 tracks (including empty `Quantum Computing` and `Applied Mathematics`), 4 sessions (including empty `Future Trends Panel` in Astana), 12 papers covering all 5 statuses (scheduled and unscheduled accepted papers, multi-author and multi-version papers), 16 paper versions, and 12 reviews with varied reviewer counts (`[4, 3, 2, 2, 1]` plus zero-review reviewers).
