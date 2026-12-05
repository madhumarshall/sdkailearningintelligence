"""Curriculum setup, lesson resumption, validation, and progress dashboards."""

from sdkaiintelligence.learning.groups import GROUPS
from sdkaiintelligence.learning.models import LearningGroup, Lesson, SdkTrack, TrackProgress
from sdkaiintelligence.learning.store import AcademyStore


class LearningService:
    """Manage separate learning paths for registered SDKs."""

    def __init__(self, store: AcademyStore) -> None:
        self.store = store

    def register_track(self, track: SdkTrack) -> None:
        self.store.register_track(track)
        first_source = track.official_sources[:1]
        group_is_reviewed = bool(track.sources_checked_at and first_source)
        for ordinal, (group_id, title) in enumerate(GROUPS, start=1):
            is_introduction = group_id == "01"
            self.store.add_group(
                LearningGroup(
                    sdk_id=track.sdk_id,
                    group_id=group_id,
                    ordinal=ordinal,
                    title=title,
                    description=(
                        "Confirm this topic against the SDK's official sources before "
                        "adding provider-specific lessons."
                    ),
                    applicability=(
                        "supported" if is_introduction and group_is_reviewed else "unreviewed"
                    ),
                    review_sources=first_source if is_introduction and group_is_reviewed else (),
                    reviewed_at=track.sources_checked_at if is_introduction and group_is_reviewed else None,
                )
            )

        self.store.add_lesson(_orientation_lesson(track))

    def next_lesson(self, sdk_id: str) -> Lesson | None:
        lesson_id = self.store.recommended_lesson_id(sdk_id)
        return self.store.get_lesson(sdk_id, lesson_id) if lesson_id else None

    def lesson(self, sdk_id: str, lesson_id: str) -> Lesson | None:
        if not self.store.lesson_is_ready(sdk_id, lesson_id):
            return None
        return self.store.get_lesson(sdk_id, lesson_id)

    def resume_lesson(self, sdk_id: str) -> Lesson | None:
        lesson_id = (
            self.store.in_progress_lesson_id(sdk_id)
            or self.store.recommended_lesson_id(sdk_id)
        )
        return self.store.get_lesson(sdk_id, lesson_id) if lesson_id else None

    def start_lesson(self, sdk_id: str, lesson_id: str) -> Lesson:
        self.store.start_lesson(sdk_id, lesson_id)
        lesson = self.store.get_lesson(sdk_id, lesson_id)
        if lesson is None:
            raise LookupError(f"Unknown lesson: {sdk_id}/{lesson_id}")
        return lesson

    def record_practical_result(self, sdk_id: str, lesson_id: str, passed: bool) -> None:
        self.store.record_practical_result(sdk_id, lesson_id, passed)

    def record_assessment(self, sdk_id: str, lesson_id: str, score: float) -> None:
        self.store.record_assessment(sdk_id, lesson_id, score)

    def verify_lesson(
        self,
        sdk_id: str,
        lesson_id: str,
        *,
        source_urls: tuple[str, ...],
        checked_at: str,
    ) -> None:
        self.store.verify_lesson(
            sdk_id,
            lesson_id,
            source_urls=source_urls,
            checked_at=checked_at,
        )

    def complete_lesson(self, sdk_id: str, lesson_id: str) -> None:
        self.store.complete_lesson(sdk_id, lesson_id)

    def skip_lesson(self, sdk_id: str, lesson_id: str) -> None:
        self.store.skip_lesson(sdk_id, lesson_id)

    def dashboard(self, sdk_id: str) -> TrackProgress:
        return self.store.dashboard(sdk_id)

    def all_progress(self) -> tuple[TrackProgress, ...]:
        return tuple(self.store.dashboard(track.sdk_id) for track in self.store.list_tracks())


def _orientation_lesson(track: SdkTrack) -> Lesson:
    return Lesson(
        sdk_id=track.sdk_id,
        lesson_id="verify-official-basics",
        group_id="01",
        ordinal=1,
        title=f"Verify the official basics for {track.display_name}",
        concept=(
            "Distinguish a provider, SDK package, agent framework, protocol, and local "
            "import name before learning APIs."
        ),
        architecture=(
            "Use the linked official source to identify the product layer and supported "
            "language. Do not infer identical capabilities from another provider."
        ),
        execution_flow=(
            "Official source -> package/distribution name -> local version metadata -> "
            "source modules and public entry points."
        ),
        practical=(
            "Record the official source, supported language, distribution name, import "
            "name, and installed version. If the package is absent, record 'not installed'; "
            "do not install or execute it for this exercise."
        ),
        expected_output=(
            "A source-backed package identity record with unknown or unavailable fields "
            "marked explicitly."
        ),
        common_errors=(
            "Assuming a distribution name and Python import name are identical.",
            "Confusing a provider client with an agent framework or protocol SDK.",
            "Treating an unverified feature category as supported.",
        ),
        assessment_questions=(
            "What is the official source for this track?",
            "What is the difference between the package distribution name and import name?",
            "Which details remain unknown until the local package or official docs are inspected?",
        ),
        source_urls=track.official_sources,
        source_checked_at=track.sources_checked_at,
    )
