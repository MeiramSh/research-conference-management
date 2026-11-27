# Requirement 0.4, 1.3, 1.5, 1.6, 1.7, 1.8, 1.10, 1.11, 2.0, 2.5.3, 3.1, 3.2 — Paper and paper_version CRUD, Check 1, Check 2, and last-version delete guard.
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import func, text
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.errors import DomainRuleError
from app.models import (
    ConferenceSession,
    Paper,
    PaperAuthor,
    PaperKeyword,
    PaperVersion,
    Review,
    Track,
)
from app.schemas import (
    PaperAuthorRead,
    PaperCreate,
    PaperRead,
    PaperUpdate,
    PaperVersionInput,
    PaperVersionRead,
)

router = APIRouter(prefix="/papers", tags=["papers"])


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


def serialize_version(v: PaperVersion) -> PaperVersionRead:
    return PaperVersionRead(
        paper_id=v.paper_id,
        version_no=v.version_no,
        file_location=v.file_location,
        uploaded_at=v.uploaded_at.strftime("%Y-%m-%dT%H:%M:%S"),
        change_note=v.change_note,
    )


def serialize_paper(paper: Paper) -> PaperRead:
    authors = sorted(paper.authors, key=lambda a: a.author_position)
    keywords = sorted(k.keyword for k in paper.keywords)
    versions = sorted(paper.versions, key=lambda v: v.version_no)
    return PaperRead(
        paper_id=paper.paper_id,
        track_id=paper.track_id,
        title=paper.title,
        abstract=paper.abstract,
        submission_date=paper.submission_date,
        status=paper.status,
        session_id=paper.session_id,
        authors=[
            PaperAuthorRead(
                author_id=a.author_id,
                author_position=a.author_position,
                is_corresponding=a.is_corresponding,
            )
            for a in authors
        ],
        keywords=keywords,
        versions=[serialize_version(v) for v in versions],
    )


def load_paper(db: Session, paper_id: int) -> Paper | None:
    return (
        db.query(Paper)
        .options(
            joinedload(Paper.authors),
            joinedload(Paper.keywords),
            joinedload(Paper.versions),
            joinedload(Paper.track),
            joinedload(Paper.session),
        )
        .filter(Paper.paper_id == paper_id)
        .first()
    )


# Requirement 1.3, 2.0, 3.1 — List all papers with authors, keywords, and versions.
@router.get("", response_model=list[PaperRead])
def list_papers(db: Session = Depends(get_db)) -> list[PaperRead]:
    papers = (
        db.query(Paper)
        .options(
            joinedload(Paper.authors),
            joinedload(Paper.keywords),
            joinedload(Paper.versions),
        )
        .order_by(Paper.paper_id.asc())
        .all()
    )
    return [serialize_paper(p) for p in papers]


# Requirement 2.0, 3.1 — Retrieve a single paper by paper_id.
@router.get("/{paper_id}", response_model=PaperRead)
def get_paper(paper_id: int, db: Session = Depends(get_db)) -> PaperRead:
    paper = load_paper(db, paper_id)
    if paper is None:
        raise HTTPException(status_code=404, detail="Paper not found")
    return serialize_paper(paper)


# Requirement 0.4, 1.3, 1.5, 1.6, 1.7, 1.8, 2.0, 3.1, 3.2 — Atomically create paper, authors, keywords, and initial version(s).
@router.post("", response_model=PaperRead, status_code=201)
def create_paper(payload: PaperCreate, db: Session = Depends(get_db)) -> PaperRead:
    versions_input = (
        [payload.version] if payload.version is not None else list(payload.versions or [])
    )
    now = _utcnow_naive()

    try:
        paper = Paper(
            track_id=payload.track_id,
            title=payload.title,
            abstract=payload.abstract,
            submission_date=payload.submission_date,
            status=payload.status,
            session_id=None,
        )
        db.add(paper)
        db.flush()

        for author_in in payload.authors:
            db.add(
                PaperAuthor(
                    paper_id=paper.paper_id,
                    author_id=author_in.author_id,
                    author_position=author_in.author_position,
                    is_corresponding=author_in.is_corresponding,
                )
            )

        for kw in payload.keywords:
            db.add(PaperKeyword(paper_id=paper.paper_id, keyword=kw))

        for idx, ver in enumerate(versions_input, start=1):
            db.add(
                PaperVersion(
                    paper_id=paper.paper_id,
                    version_no=idx,
                    file_location=ver.file_location,
                    uploaded_at=now,
                    change_note=ver.change_note,
                )
            )

        db.flush()
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.expire_all()
    created = load_paper(db, paper.paper_id)
    assert created is not None
    return serialize_paper(created)


# Requirement 1.3, 1.5, 1.6, 1.8, 1.10, 1.11, 2.0, 3.1, 3.2 — Update paper scalars, authors, and keywords atomically while enforcing Check 1 and Check 2.
@router.put("/{paper_id}", response_model=PaperRead)
def update_paper(
    paper_id: int, payload: PaperUpdate, db: Session = Depends(get_db)
) -> PaperRead:
    paper = db.query(Paper).filter(Paper.paper_id == paper_id).first()
    if paper is None:
        raise HTTPException(status_code=404, detail="Paper not found")

    try:
        # Requirement 1.10, 3.2 — Check 1 (Prevent self-reviews): reject if any new author already reviewed this paper.
        reviewer_ids = {
            row[0]
            for row in db.query(Review.reviewer_id)
            .filter(Review.paper_id == paper_id)
            .all()
        }
        new_author_ids = {a.author_id for a in payload.authors}
        if reviewer_ids & new_author_ids:
            raise DomainRuleError(
                "Self-review violation: an author cannot also be a reviewer of this paper."
            )

        # Requirement 1.11, 3.2 — Check 2 (Validate session assignments): scheduled paper must stay accepted and match session conference.
        if paper.session_id is not None:
            if payload.status != "accepted":
                raise DomainRuleError(
                    "A paper assigned to a session must keep status 'accepted'."
                )
            current_session = (
                db.query(ConferenceSession)
                .filter(ConferenceSession.session_id == paper.session_id)
                .first()
            )
            new_track = (
                db.query(Track)
                .filter(Track.track_id == payload.track_id)
                .first()
            )
            if (
                current_session is not None
                and new_track is not None
                and new_track.conference_id != current_session.conference_id
            ):
                raise DomainRuleError(
                    "Track conference must match the assigned session's conference."
                )

        paper.track_id = payload.track_id
        paper.title = payload.title
        paper.abstract = payload.abstract
        paper.submission_date = payload.submission_date
        paper.status = payload.status
        db.flush()

        db.query(PaperKeyword).filter(PaperKeyword.paper_id == paper_id).delete(
            synchronize_session=False
        )
        db.flush()
        for kw in payload.keywords:
            db.add(PaperKeyword(paper_id=paper_id, keyword=kw))

        db.query(PaperAuthor).filter(PaperAuthor.paper_id == paper_id).delete(
            synchronize_session=False
        )
        db.flush()
        for author_in in payload.authors:
            db.add(
                PaperAuthor(
                    paper_id=paper_id,
                    author_id=author_in.author_id,
                    author_position=author_in.author_position,
                    is_corresponding=author_in.is_corresponding,
                )
            )

        db.flush()
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.expire_all()
    updated = load_paper(db, paper_id)
    assert updated is not None
    return serialize_paper(updated)


# Requirement 1.7, 1.9, 2.0, 3.1, 3.2 — Delete paper (PostgreSQL ON DELETE CASCADE removes versions, authors, keywords, and reviews).
@router.delete("/{paper_id}", status_code=204)
def delete_paper(paper_id: int, db: Session = Depends(get_db)) -> Response:
    exists = (
        db.query(Paper.paper_id).filter(Paper.paper_id == paper_id).first()
    )
    if exists is None:
        raise HTTPException(status_code=404, detail="Paper not found")

    try:
        db.execute(
            text("DELETE FROM paper WHERE paper_id = :pid"), {"pid": paper_id}
        )
        db.flush()
        db.commit()
    except Exception:
        db.rollback()
        raise

    return Response(status_code=204)


# Requirement 0.4, 1.7, 2.0, 2.5.3, 3.1 — List all versions of a paper ordered by version_no.
@router.get("/{paper_id}/versions", response_model=list[PaperVersionRead])
def list_paper_versions(
    paper_id: int, db: Session = Depends(get_db)
) -> list[PaperVersionRead]:
    exists = (
        db.query(Paper.paper_id).filter(Paper.paper_id == paper_id).first()
    )
    if exists is None:
        raise HTTPException(status_code=404, detail="Paper not found")

    versions = (
        db.query(PaperVersion)
        .filter(PaperVersion.paper_id == paper_id)
        .order_by(PaperVersion.version_no.asc())
        .all()
    )
    return [serialize_version(v) for v in versions]


# Requirement 0.4, 1.7, 2.0, 3.1, 3.2 — Append next monotonic version_no for a paper with file_location.
@router.post(
    "/{paper_id}/versions", response_model=PaperVersionRead, status_code=201
)
def create_paper_version(
    paper_id: int, payload: PaperVersionInput, db: Session = Depends(get_db)
) -> PaperVersionRead:
    exists = (
        db.query(Paper.paper_id).filter(Paper.paper_id == paper_id).first()
    )
    if exists is None:
        raise HTTPException(status_code=404, detail="Paper not found")

    try:
        max_ver = (
            db.query(func.coalesce(func.max(PaperVersion.version_no), 0))
            .filter(PaperVersion.paper_id == paper_id)
            .scalar()
        )
        new_version = PaperVersion(
            paper_id=paper_id,
            version_no=int(max_ver) + 1,
            file_location=payload.file_location,
            uploaded_at=_utcnow_naive(),
            change_note=payload.change_note,
        )
        db.add(new_version)
        db.flush()
        db.commit()
    except Exception:
        db.rollback()
        raise

    return serialize_version(new_version)


# Requirement 0.4, 1.7, 2.0, 3.1 — Update file_location and change_note on an existing paper version.
@router.put("/{paper_id}/versions/{version_no}", response_model=PaperVersionRead)
def update_paper_version(
    paper_id: int,
    version_no: int,
    payload: PaperVersionInput,
    db: Session = Depends(get_db),
) -> PaperVersionRead:
    version = (
        db.query(PaperVersion)
        .filter(
            PaperVersion.paper_id == paper_id,
            PaperVersion.version_no == version_no,
        )
        .first()
    )
    if version is None:
        raise HTTPException(status_code=404, detail="Paper version not found")

    try:
        version.file_location = payload.file_location
        version.change_note = payload.change_note
        db.flush()
        db.commit()
    except Exception:
        db.rollback()
        raise

    return serialize_version(version)


# Requirement 1.7, 2.0, 3.1, 3.2 — Delete a paper version while protecting the last remaining version (HTTP 422).
@router.delete("/{paper_id}/versions/{version_no}", status_code=204)
def delete_paper_version(
    paper_id: int, version_no: int, db: Session = Depends(get_db)
) -> Response:
    version = (
        db.query(PaperVersion)
        .filter(
            PaperVersion.paper_id == paper_id,
            PaperVersion.version_no == version_no,
        )
        .first()
    )
    if version is None:
        raise HTTPException(status_code=404, detail="Paper version not found")

    try:
        count = (
            db.query(func.count(PaperVersion.version_no))
            .filter(PaperVersion.paper_id == paper_id)
            .scalar()
        )
        if int(count or 0) <= 1:
            raise DomainRuleError(
                "Cannot delete the last remaining version of a paper."
            )

        db.execute(
            text(
                "DELETE FROM paper_version "
                "WHERE paper_id = :pid AND version_no = :vno"
            ),
            {"pid": paper_id, "vno": version_no},
        )
        db.flush()
        db.commit()
    except Exception:
        db.rollback()
        raise

    return Response(status_code=204)
