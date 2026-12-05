"""Explicit provider dispatch for the academy's initial milestone."""

from sdkaiintelligence.specialists import Specialist, SpecialistResponse


class DuplicateSpecialistError(ValueError):
    """Raised when an SDK identifier is registered more than once."""


class SpecialistNotRegisteredError(LookupError):
    """Raised when a question targets an SDK without a registered specialist."""


class Orchestrator:
    """Dispatch questions to one explicitly selected SDK specialist."""

    def __init__(self) -> None:
        self._specialists: dict[str, Specialist] = {}

    @property
    def registered_sdk_ids(self) -> tuple[str, ...]:
        """Return registered identifiers in registration order."""
        return tuple(self._specialists)

    def register(self, sdk_id: str, specialist: Specialist) -> None:
        """Register a specialist under a normalized SDK identifier."""
        normalized_id = sdk_id.strip().lower()
        if not normalized_id:
            raise ValueError("SDK identifier must not be empty")
        if normalized_id in self._specialists:
            raise DuplicateSpecialistError(
                f"A specialist is already registered for '{normalized_id}'"
            )
        self._specialists[normalized_id] = specialist

    def dispatch(self, sdk_id: str, question: str) -> SpecialistResponse:
        """Send a question only to the specialist selected by SDK identifier."""
        normalized_id = sdk_id.strip().lower()
        if not normalized_id:
            raise ValueError("SDK identifier must not be empty")
        if not question.strip():
            raise ValueError("Question must not be empty")

        specialist = self._specialists.get(normalized_id)
        if specialist is None:
            raise SpecialistNotRegisteredError(
                f"No specialist is registered for '{normalized_id}'"
            )
        return specialist.answer(question)
