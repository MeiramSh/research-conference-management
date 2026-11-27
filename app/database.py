# Requirement 0.3, 1.1, 2.0, 2.1, 2.8, 3.3 - PostgreSQL connection, SQLAlchemy engine/session setup, and schema/view initialization.
import os
from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


# Requirement 2.8 - PostgreSQL view accepted_paper_schedule (14 columns, scheduled accepted papers only).
ACCEPTED_PAPER_SCHEDULE_VIEW_SQL = """
CREATE OR REPLACE VIEW accepted_paper_schedule AS
SELECT
    p.paper_id,
    p.title AS paper_title,
    c.conference_id,
    c.acronym AS conference_acronym,
    t.name AS track_name,
    s.session_id,
    s.title AS session_title,
    s.session_date,
    s.start_time,
    s.end_time,
    s.room_label,
    (chair_u.given_name || ' ' || chair_u.surname) AS chair_full_name,
    (corr_u.given_name || ' ' || corr_u.surname) AS corresponding_author_full_name,
    corr_u.email AS corresponding_author_email
FROM paper p
JOIN track t ON p.track_id = t.track_id
JOIN conference c ON t.conference_id = c.conference_id
JOIN conference_session s ON p.session_id = s.session_id
JOIN app_user chair_u ON s.chair_id = chair_u.user_id
JOIN paper_author pa ON pa.paper_id = p.paper_id AND pa.is_corresponding = TRUE
JOIN app_user corr_u ON pa.author_id = corr_u.user_id
WHERE p.session_id IS NOT NULL
  AND p.status = 'accepted';
"""


class Base(DeclarativeBase):
    pass


# Requirement 0.3, 1.1, 2.0, 3.3 - Read PostgreSQL connection string from DATABASE_URL.
def get_database_url() -> str:
    url = os.environ.get("DATABASE_URL", "postgresql:///conference_prototype")
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg2://", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg2://", 1)
    if url.startswith("postgresql+asyncpg://"):
        return url.replace("postgresql+asyncpg://", "postgresql+psycopg2://", 1)
    return url


engine = create_engine(get_database_url(), pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


# Requirement 2.0, 3.1 - Per-request SQLAlchemy database session dependency.
def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Requirement 1.4, 2.1, 2.8 - Idempotently create all 15 tables, constraints, and the accepted_paper_schedule view.
def init_db() -> None:
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        conn.execute(text(ACCEPTED_PAPER_SCHEDULE_VIEW_SQL))
