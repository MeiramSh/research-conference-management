# Requirement 0.4, 1.1, 1.2, 1.3, 1.5, 1.6, 1.7, 1.8, 1.9, 2.8 — Normalized 15-table PostgreSQL relational schema and constraints (queried by view accepted_paper_schedule).
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


# Requirement 1.1, 1.2, 1.5 — Core app_user entity with surrogate PK and UNIQUE(email).
class AppUser(Base):
    __tablename__ = "app_user"
    # Requirement 1.5 — Unique email constraint across all users.
    __table_args__ = (UniqueConstraint("email", name="uq_app_user_email"),)

    user_id = Column(Integer, primary_key=True, autoincrement=True)
    given_name = Column(Text, nullable=False)
    surname = Column(Text, nullable=False)
    email = Column(Text, nullable=False)
    affiliation = Column(Text, nullable=False)
    country = Column(Text, nullable=False)
    phone_number = Column(Text, nullable=False)

    author_profile = relationship(
        "Author", back_populates="user", uselist=False, passive_deletes=True
    )
    reviewer_profile = relationship(
        "Reviewer", back_populates="user", uselist=False, passive_deletes=True
    )


# Requirement 1.1, 1.2, 1.9 — Author subtype referencing app_user (ON DELETE CASCADE) with nullable orcid.
class Author(Base):
    __tablename__ = "author"

    author_id = Column(
        Integer,
        ForeignKey("app_user.user_id", ondelete="CASCADE"),
        primary_key=True,
        autoincrement=False,
    )
    orcid = Column(Text, nullable=True)

    user = relationship("AppUser", back_populates="author_profile")
    research_areas = relationship(
        "AuthorResearchArea", back_populates="author", passive_deletes=True
    )
    paper_authorships = relationship(
        "PaperAuthor", back_populates="author", passive_deletes=True
    )


# Requirement 1.2, 1.3, 1.9 — Multivalued author research areas in normalized relation (ON DELETE CASCADE).
class AuthorResearchArea(Base):
    __tablename__ = "author_research_area"

    author_id = Column(
        Integer,
        ForeignKey("author.author_id", ondelete="CASCADE"),
        primary_key=True,
    )
    area_label = Column(Text, primary_key=True)

    author = relationship("Author", back_populates="research_areas")


# Requirement 1.1, 1.2, 1.6, 1.9 — Reviewer subtype referencing app_user (ON DELETE CASCADE) with CHECK years_experience >= 0.
class Reviewer(Base):
    __tablename__ = "reviewer"
    # Requirement 1.6 — Non-negative reviewing experience check constraint.
    __table_args__ = (
        CheckConstraint(
            "years_experience >= 0",
            name="ck_reviewer_years_experience_non_negative",
        ),
    )

    reviewer_id = Column(
        Integer,
        ForeignKey("app_user.user_id", ondelete="CASCADE"),
        primary_key=True,
        autoincrement=False,
    )
    years_experience = Column(Integer, nullable=False)

    user = relationship("AppUser", back_populates="reviewer_profile")
    expertise_areas = relationship(
        "ReviewerExpertise", back_populates="reviewer", passive_deletes=True
    )
    conference_assignments = relationship(
        "ConferenceReviewer", back_populates="reviewer", passive_deletes=True
    )
    coordinated_tracks = relationship(
        "Track", back_populates="coordinator", passive_deletes=True
    )
    chaired_sessions = relationship(
        "ConferenceSession", back_populates="chair", passive_deletes=True
    )
    reviews = relationship(
        "Review", back_populates="reviewer", passive_deletes=True
    )


# Requirement 1.2, 1.3, 1.9 — Multivalued reviewer expertise areas in normalized relation (ON DELETE CASCADE).
class ReviewerExpertise(Base):
    __tablename__ = "reviewer_expertise"

    reviewer_id = Column(
        Integer,
        ForeignKey("reviewer.reviewer_id", ondelete="CASCADE"),
        primary_key=True,
    )
    area_label = Column(Text, primary_key=True)

    reviewer = relationship("Reviewer", back_populates="expertise_areas")


# Requirement 1.1, 1.2, 1.6 — Conference entity with CHECK end_date >= start_date.
class Conference(Base):
    __tablename__ = "conference"
    # Requirement 1.6 — Conference end_date must be on or after start_date.
    __table_args__ = (
        CheckConstraint(
            "end_date >= start_date",
            name="ck_conference_end_date_gte_start_date",
        ),
    )

    conference_id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(Text, nullable=False)
    acronym = Column(Text, nullable=False)
    description = Column(Text, nullable=False)
    city = Column(Text, nullable=False)
    country = Column(Text, nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    submission_deadline = Column(Date, nullable=False)
    review_deadline = Column(Date, nullable=False)

    hosts = relationship(
        "ConferenceHost", back_populates="conference", passive_deletes=True
    )
    reviewer_assignments = relationship(
        "ConferenceReviewer", back_populates="conference", passive_deletes=True
    )
    tracks = relationship(
        "Track", back_populates="conference", passive_deletes=True
    )
    sessions = relationship(
        "ConferenceSession", back_populates="conference", passive_deletes=True
    )


# Requirement 1.2, 1.3, 1.9 — Multivalued conference host institutions (ON DELETE CASCADE).
class ConferenceHost(Base):
    __tablename__ = "conference_host"

    conference_id = Column(
        Integer,
        ForeignKey("conference.conference_id", ondelete="CASCADE"),
        primary_key=True,
    )
    host_name = Column(Text, primary_key=True)

    conference = relationship("Conference", back_populates="hosts")


# Requirement 1.2, 1.3, 1.9 — Conference reviewer pool junction table (ON DELETE CASCADE; preserves independent reviewer records on conference delete).
class ConferenceReviewer(Base):
    __tablename__ = "conference_reviewer"

    conference_id = Column(
        Integer,
        ForeignKey("conference.conference_id", ondelete="CASCADE"),
        primary_key=True,
    )
    reviewer_id = Column(
        Integer,
        ForeignKey("reviewer.reviewer_id", ondelete="CASCADE"),
        primary_key=True,
    )

    conference = relationship("Conference", back_populates="reviewer_assignments")
    reviewer = relationship("Reviewer", back_populates="conference_assignments")


# Requirement 1.1, 1.2, 1.9 — Track entity referencing conference and coordinator reviewer (ON DELETE RESTRICT).
class Track(Base):
    __tablename__ = "track"

    track_id = Column(Integer, primary_key=True, autoincrement=True)
    conference_id = Column(
        Integer,
        ForeignKey("conference.conference_id", ondelete="RESTRICT"),
        nullable=False,
    )
    name = Column(Text, nullable=False)
    description = Column(Text, nullable=False)
    research_area = Column(Text, nullable=False)
    coordinator_id = Column(
        Integer,
        ForeignKey("reviewer.reviewer_id", ondelete="RESTRICT"),
        nullable=False,
    )

    conference = relationship("Conference", back_populates="tracks")
    coordinator = relationship("Reviewer", back_populates="coordinated_tracks")
    papers = relationship("Paper", back_populates="track", passive_deletes=True)


# Requirement 1.1, 1.2, 1.6, 1.9 — Conference session referencing conference and chair reviewer (ON DELETE RESTRICT) with CHECK end_time > start_time.
class ConferenceSession(Base):
    __tablename__ = "conference_session"
    # Requirement 1.6 — Session end_time must be strictly after start_time.
    __table_args__ = (
        CheckConstraint(
            "end_time > start_time",
            name="ck_conference_session_end_time_gt_start_time",
        ),
    )

    session_id = Column(Integer, primary_key=True, autoincrement=True)
    conference_id = Column(
        Integer,
        ForeignKey("conference.conference_id", ondelete="RESTRICT"),
        nullable=False,
    )
    title = Column(Text, nullable=False)
    session_date = Column(Date, nullable=False)
    start_time = Column(Time(timezone=False), nullable=False)
    end_time = Column(Time(timezone=False), nullable=False)
    room_label = Column(Text, nullable=False)
    chair_id = Column(
        Integer,
        ForeignKey("reviewer.reviewer_id", ondelete="RESTRICT"),
        nullable=False,
    )

    conference = relationship("Conference", back_populates="sessions")
    chair = relationship("Reviewer", back_populates="chaired_sessions")
    papers = relationship(
        "Paper", back_populates="session", passive_deletes=True
    )


# Requirement 1.1, 1.2, 1.6, 1.8, 1.9, 2.8 — Paper entity with status CHECK, track RESTRICT FK, and optional session_id SET NULL FK (source for view accepted_paper_schedule).
class Paper(Base):
    __tablename__ = "paper"
    # Requirement 1.6 — Allowed paper lifecycle status values.
    __table_args__ = (
        CheckConstraint(
            "status IN ('submitted', 'under review', 'accepted', 'rejected', 'withdrawn')",
            name="ck_paper_status_valid",
        ),
    )

    paper_id = Column(Integer, primary_key=True, autoincrement=True)
    track_id = Column(
        Integer,
        ForeignKey("track.track_id", ondelete="RESTRICT"),
        nullable=False,
    )
    title = Column(Text, nullable=False)
    abstract = Column(Text, nullable=False)
    submission_date = Column(Date, nullable=False)
    status = Column(Text, nullable=False)
    # Requirement 1.8, 1.9 — At most one assigned session per paper (NULL if unassigned; ON DELETE SET NULL).
    session_id = Column(
        Integer,
        ForeignKey("conference_session.session_id", ondelete="SET NULL"),
        nullable=True,
    )

    track = relationship("Track", back_populates="papers")
    session = relationship("ConferenceSession", back_populates="papers")
    keywords = relationship(
        "PaperKeyword", back_populates="paper", passive_deletes=True
    )
    authors = relationship(
        "PaperAuthor", back_populates="paper", passive_deletes=True
    )
    versions = relationship(
        "PaperVersion", back_populates="paper", passive_deletes=True
    )
    reviews = relationship(
        "Review", back_populates="paper", passive_deletes=True
    )


# Requirement 1.2, 1.3, 1.9 — Multivalued paper keywords in normalized relation (ON DELETE CASCADE).
class PaperKeyword(Base):
    __tablename__ = "paper_keyword"

    paper_id = Column(
        Integer,
        ForeignKey("paper.paper_id", ondelete="CASCADE"),
        primary_key=True,
    )
    keyword = Column(Text, primary_key=True)

    paper = relationship("Paper", back_populates="keywords")


# Requirement 1.2, 1.3, 1.5, 1.6, 1.9 — Paper authorship junction with UNIQUE(paper_id, author_position), CHECK author_position > 0, paper CASCADE, author RESTRICT.
class PaperAuthor(Base):
    __tablename__ = "paper_author"
    # Requirement 1.5, 1.6 — Unique positive author position per paper.
    __table_args__ = (
        UniqueConstraint(
            "paper_id", "author_position", name="uq_paper_author_position"
        ),
        CheckConstraint(
            "author_position > 0",
            name="ck_paper_author_position_positive",
        ),
    )

    paper_id = Column(
        Integer,
        ForeignKey("paper.paper_id", ondelete="CASCADE"),
        primary_key=True,
    )
    author_id = Column(
        Integer,
        ForeignKey("author.author_id", ondelete="RESTRICT"),
        primary_key=True,
    )
    author_position = Column(Integer, nullable=False)
    is_corresponding = Column(Boolean, nullable=False)

    paper = relationship("Paper", back_populates="authors")
    author = relationship("Author", back_populates="paper_authorships")


# Requirement 0.4, 1.2, 1.6, 1.7, 1.9 — Paper version identified by (paper_id, version_no) with file_location, CHECK version_no > 0, and ON DELETE CASCADE from paper.
class PaperVersion(Base):
    __tablename__ = "paper_version"
    # Requirement 1.6, 1.7 — Strictly positive version number.
    __table_args__ = (
        CheckConstraint(
            "version_no > 0",
            name="ck_paper_version_no_positive",
        ),
    )

    paper_id = Column(
        Integer,
        ForeignKey("paper.paper_id", ondelete="CASCADE"),
        primary_key=True,
    )
    version_no = Column(Integer, primary_key=True, autoincrement=False)
    file_location = Column(Text, nullable=False)
    uploaded_at = Column(DateTime(timezone=False), nullable=False)
    change_note = Column(Text, nullable=True)

    paper = relationship("Paper", back_populates="versions")


# Requirement 1.1, 1.2, 1.5, 1.6, 1.9 — Completed peer review with UNIQUE(paper_id, reviewer_id), score/recommendation CHECKs, paper CASCADE, and reviewer RESTRICT.
class Review(Base):
    __tablename__ = "review"
    # Requirement 1.5, 1.6 — One completed review per (paper_id, reviewer_id), score 1-5, recommendation accept/reject.
    __table_args__ = (
        UniqueConstraint(
            "paper_id", "reviewer_id", name="uq_review_paper_reviewer"
        ),
        CheckConstraint(
            "overall_score >= 1 AND overall_score <= 5",
            name="ck_review_overall_score_range",
        ),
        CheckConstraint(
            "recommendation IN ('accept', 'reject')",
            name="ck_review_recommendation_valid",
        ),
    )

    review_id = Column(Integer, primary_key=True, autoincrement=True)
    paper_id = Column(
        Integer,
        ForeignKey("paper.paper_id", ondelete="CASCADE"),
        nullable=False,
    )
    reviewer_id = Column(
        Integer,
        ForeignKey("reviewer.reviewer_id", ondelete="RESTRICT"),
        nullable=False,
    )
    overall_score = Column(Integer, nullable=False)
    recommendation = Column(Text, nullable=False)
    comments_for_authors = Column(Text, nullable=False)
    confidential_comments = Column(Text, nullable=True)
    review_submission_date = Column(Date, nullable=False)

    paper = relationship("Paper", back_populates="reviews")
    reviewer = relationship("Reviewer", back_populates="reviews")
