"""Contracts shared by provider-specific specialists."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class SpecialistResponse:
    """A specialist answer and the sources used to support it."""

    answer: str
    sources: tuple[str, ...] = ()


class Specialist(Protocol):
    """Provider-specific handler accepted by the orchestrator."""

    def answer(self, question: str) -> SpecialistResponse:
        """Answer a question using only this specialist's knowledge domain."""
