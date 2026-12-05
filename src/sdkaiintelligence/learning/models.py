"""Typed curriculum, registry, and progress records."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SdkTrack:
    sdk_id: str
    display_name: str
    provider: str
    kind: str
    package_names: tuple[str, ...]
    languages: tuple[str, ...]
    official_sources: tuple[str, ...]
    sources_checked_at: str | None = None


@dataclass(frozen=True)
class LearningGroup:
    sdk_id: str
    group_id: str
    ordinal: int
    title: str
    description: str
    applicability: str = "unreviewed"
    review_sources: tuple[str, ...] = ()
    reviewed_at: str | None = None


@dataclass(frozen=True)
class Lesson:
    sdk_id: str
    lesson_id: str
    group_id: str
    ordinal: int
    title: str
    concept: str
    architecture: str
    execution_flow: str
    practical: str
    expected_output: str
    common_errors: tuple[str, ...]
    assessment_questions: tuple[str, ...]
    source_urls: tuple[str, ...]
    source_checked_at: str | None
    estimated_minutes: int = 30
    prerequisites: tuple[str, ...] = ()


@dataclass(frozen=True)
class TrackProgress:
    sdk_id: str
    display_name: str
    total_lessons: int
    verified_lessons: int
    completed_lessons: int
    completed_groups: int
    pending_lessons: int
    pending_practicals: int
    in_progress_lessons: int
    latest_assessment_score: float | None
    next_lesson_id: str | None
    current_lesson_id: str | None
    current_group_id: str | None
