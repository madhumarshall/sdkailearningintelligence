"""Provider-isolated AI SDK academy."""

from sdkaiintelligence.orchestrator import (
    DuplicateSpecialistError,
    Orchestrator,
    SpecialistNotRegisteredError,
)
from sdkaiintelligence.packages import (
    PackageInspection,
    PackageInspectionError,
    PackageVersionDiff,
    compare_package_versions,
    inspect_package,
    read_symbol_source,
    render_package_report,
)
from sdkaiintelligence.learning import AcademyStore, LearningService, seed_builtin_catalog
from sdkaiintelligence.docs.service import DocumentationService, SourceTrustError
from sdkaiintelligence.specialists import SpecialistResponse

__all__ = [
    "AcademyStore",
    "DuplicateSpecialistError",
    "DocumentationService",
    "LearningService",
    "Orchestrator",
    "PackageInspection",
    "PackageInspectionError",
    "PackageVersionDiff",
    "SpecialistNotRegisteredError",
    "SpecialistResponse",
    "SourceTrustError",
    "compare_package_versions",
    "inspect_package",
    "read_symbol_source",
    "render_package_report",
    "seed_builtin_catalog",
]
