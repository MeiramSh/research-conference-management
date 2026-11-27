# Requirement 0.4, 1.6, 1.7, 1.10, 1.11, 2.6.1, 2.6.2, 2.6.3, 2.6.4, 2.7, 2.8, 3.1, 3.2 — Pydantic request/response and validation schemas.
from datetime import date, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


# Requirement 3.1 — Read-only conference, host, reviewer pool, and track schemas.
class ConferenceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    conference_id: int
    name: str
    acronym: str
    description: str
    city: str
    country: str
    start_date: date
    end_date: date
    submission_deadline: date
    review_deadline: date


class ConferenceHostRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    conference_id: int
    host_name: str


class ConferenceReviewerRead(BaseModel):
    reviewer_id: int
    given_name: str
    surname: str
    email: str
    years_experience: int
    expertise: list[str]


class TrackRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    track_id: int
    conference_id: int
    name: str
    description: str
    research_area: str
    coordinator_id: int


class TrackAnalyticsRead(BaseModel):
    track_id: int
    track_name: str
    conference_id: int
    distinct_papers: int
    distinct_authors: int


class ReviewerAnalyticsRead(BaseModel):
    reviewer_id: int
    full_name: str
    completed_reviews: int
    average_overall_score: float | None


class ConferenceAnalyticsRead(BaseModel):
    conference_id: int
    acronym: str
    total_papers: int
    accepted_papers: int
    average_overall_score: float | None


class AboveAverageReviewerRead(BaseModel):
    reviewer_id: int
    full_name: str
    review_count: int
    overall_average_review_count: float


class ConferenceAcceptanceRateRead(BaseModel):
    conference_id: int
    acronym: str
    accepted_count: int
    rejected_count: int
    acceptance_rate: float | None


class AcceptedPaperScheduleRead(BaseModel):
    paper_id: int
    paper_title: str
    conference_id: int
    conference_acronym: str
    track_name: str
    session_id: int
    session_title: str
    session_date: date
    start_time: str
    end_time: str
    room_label: str
    chair_full_name: str
    corresponding_author_full_name: str
    corresponding_author_email: str


class UpdateArmanPhoneResponse(BaseModel):
    updated_count: int
    email: str
    phone_number: str


class ExtendReviewDeadlinesResponse(BaseModel):
    updated_count: int
    astana_updated: int
    other_updated: int


class DeleteAminaWithdrawnPapersResponse(BaseModel):
    deleted_papers: int
    deleted_paper_ids: list[int]


class DeleteEmptyAstanaSessionsResponse(BaseModel):
    deleted_sessions: int
    deleted_session_ids: list[int]


# ---------------------------------------------------------------------------
# Requirement 0.4, 1.6, 1.7, 1.10, 1.11, 3.1, 3.2 — Users, Papers/Versions, Reviews, Sessions CRUD Schemas
# ---------------------------------------------------------------------------

PaperStatus = Literal[
    "submitted", "under review", "accepted", "rejected", "withdrawn"
]
ReviewRecommendation = Literal["accept", "reject"]


def _validate_non_empty_labels(values: list[str], field_name: str) -> list[str]:
    if not values:
        raise ValueError(f"{field_name} must contain at least one entry")
    for item in values:
        if not item or not item.strip():
            raise ValueError(f"{field_name} entries must be non-empty strings")
    if len(set(values)) != len(values):
        raise ValueError(f"{field_name} entries must be unique")
    return values


class AuthorProfileInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    orcid: str | None = None
    research_areas: list[str]

    @field_validator("research_areas")
    @classmethod
    def check_research_areas(cls, v: list[str]) -> list[str]:
        return _validate_non_empty_labels(v, "research_areas")


class AuthorProfileRead(BaseModel):
    orcid: str | None
    research_areas: list[str]


class ReviewerProfileInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    years_experience: int = Field(..., ge=0)
    expertise: list[str]

    @field_validator("expertise")
    @classmethod
    def check_expertise(cls, v: list[str]) -> list[str]:
        return _validate_non_empty_labels(v, "expertise")


class ReviewerProfileRead(BaseModel):
    years_experience: int
    expertise: list[str]


class UserWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    given_name: str
    surname: str
    email: str
    affiliation: str
    country: str
    phone_number: str
    author: AuthorProfileInput | None = None
    reviewer: ReviewerProfileInput | None = None


class UserRead(BaseModel):
    user_id: int
    given_name: str
    surname: str
    email: str
    affiliation: str
    country: str
    phone_number: str
    author: AuthorProfileRead | None
    reviewer: ReviewerProfileRead | None


class PaperAuthorInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    author_id: int
    author_position: int = Field(..., gt=0)
    is_corresponding: bool


class PaperAuthorRead(BaseModel):
    author_id: int
    author_position: int
    is_corresponding: bool


class PaperVersionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    file_location: str
    change_note: str | None = None


class PaperVersionRead(BaseModel):
    paper_id: int
    version_no: int
    file_location: str
    uploaded_at: str
    change_note: str | None


def _validate_paper_authors(
    authors: list[PaperAuthorInput],
) -> list[PaperAuthorInput]:
    if not authors:
        raise ValueError("authors must contain at least one author")
    corr_count = sum(1 for a in authors if a.is_corresponding)
    if corr_count != 1:
        raise ValueError("authors must contain exactly one corresponding author")
    if len({a.author_id for a in authors}) != len(authors):
        raise ValueError("duplicate author_id in authors")
    if len({a.author_position for a in authors}) != len(authors):
        raise ValueError("duplicate author_position in authors")
    return authors


class PaperCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    track_id: int
    title: str
    abstract: str
    submission_date: date
    status: PaperStatus
    authors: list[PaperAuthorInput]
    keywords: list[str] = Field(default_factory=list)
    version: PaperVersionInput | None = None
    versions: list[PaperVersionInput] | None = None

    @field_validator("authors")
    @classmethod
    def check_authors(cls, v: list[PaperAuthorInput]) -> list[PaperAuthorInput]:
        return _validate_paper_authors(v)

    @model_validator(mode="after")
    def check_version_or_versions(self) -> "PaperCreate":
        if self.version is None and self.versions is None:
            raise ValueError("either 'version' or 'versions' must be provided")
        if self.version is not None and self.versions is not None:
            raise ValueError("provide only one of 'version' or 'versions'")
        if self.versions is not None and len(self.versions) < 1:
            raise ValueError("'versions' must contain at least one version")
        return self


class PaperUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    track_id: int
    title: str
    abstract: str
    submission_date: date
    status: PaperStatus
    authors: list[PaperAuthorInput]
    keywords: list[str] = Field(default_factory=list)

    @field_validator("authors")
    @classmethod
    def check_authors(cls, v: list[PaperAuthorInput]) -> list[PaperAuthorInput]:
        return _validate_paper_authors(v)


class PaperRead(BaseModel):
    paper_id: int
    track_id: int
    title: str
    abstract: str
    submission_date: date
    status: str
    session_id: int | None
    authors: list[PaperAuthorRead]
    keywords: list[str]
    versions: list[PaperVersionRead]


class ReviewWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    paper_id: int
    reviewer_id: int
    overall_score: int = Field(..., ge=1, le=5)
    recommendation: ReviewRecommendation
    comments_for_authors: str
    confidential_comments: str | None = None
    review_submission_date: date


class ReviewRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    review_id: int
    paper_id: int
    reviewer_id: int
    overall_score: int
    recommendation: str
    comments_for_authors: str
    confidential_comments: str | None
    review_submission_date: date


class SessionWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conference_id: int
    title: str
    session_date: date
    start_time: time
    end_time: time
    room_label: str
    chair_id: int

    @model_validator(mode="after")
    def check_times(self) -> "SessionWrite":
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be strictly greater than start_time")
        return self


class SessionRead(BaseModel):
    session_id: int
    conference_id: int
    title: str
    session_date: date
    start_time: str
    end_time: str
    room_label: str
    chair_id: int
