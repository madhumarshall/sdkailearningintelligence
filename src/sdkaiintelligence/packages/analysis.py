"""Static package-source navigation, version comparisons, and report rendering."""

from dataclasses import dataclass
from pathlib import Path

from sdkaiintelligence.packages.static_inspector import (
    MAX_SOURCE_BYTES,
    PackageInspection,
    PackageInspectionError,
    PackageSymbol,
)


@dataclass(frozen=True)
class SymbolChange:
    qualified_name: str
    changed_fields: tuple[str, ...]
    previous_signature: str | None
    current_signature: str | None


@dataclass(frozen=True)
class PackageVersionDiff:
    package_name: str
    previous_version: str | None
    current_version: str | None
    added_symbols: tuple[str, ...]
    removed_symbols: tuple[str, ...]
    changed_symbols: tuple[SymbolChange, ...]
    added_dependencies: tuple[str, ...]
    removed_dependencies: tuple[str, ...]


def compare_package_versions(
    previous: PackageInspection,
    current: PackageInspection,
) -> PackageVersionDiff:
    """Compare two static inspections without importing either package version."""
    if previous.name != current.name:
        raise ValueError("Package names must match to compare versions")

    previous_symbols = {symbol.qualified_name: symbol for symbol in _all_symbols(previous)}
    current_symbols = {symbol.qualified_name: symbol for symbol in _all_symbols(current)}
    added = sorted(current_symbols.keys() - previous_symbols.keys())
    removed = sorted(previous_symbols.keys() - current_symbols.keys())
    changed = [
        _symbol_change(name, previous_symbols[name], current_symbols[name])
        for name in sorted(previous_symbols.keys() & current_symbols.keys())
    ]

    old_dependencies = set(previous.declared_dependencies)
    new_dependencies = set(current.declared_dependencies)
    return PackageVersionDiff(
        package_name=current.name,
        previous_version=previous.installed_version,
        current_version=current.installed_version,
        added_symbols=tuple(added),
        removed_symbols=tuple(removed),
        changed_symbols=tuple(change for change in changed if change.changed_fields),
        added_dependencies=tuple(sorted(new_dependencies - old_dependencies, key=str.casefold)),
        removed_dependencies=tuple(sorted(old_dependencies - new_dependencies, key=str.casefold)),
    )


def read_symbol_source(inspection: PackageInspection, symbol: PackageSymbol) -> str:
    """Read the exact source lines for a symbol from its inspected package root."""
    root = Path(inspection.source_root).resolve()
    source = (root / symbol.source_file).resolve()
    if not source.is_relative_to(root):
        raise PackageInspectionError(f"Symbol source escapes package root: {symbol.source_file}")
    if source.stat().st_size > MAX_SOURCE_BYTES:
        raise PackageInspectionError(f"Symbol source exceeds {MAX_SOURCE_BYTES} bytes: {source}")
    lines = source.read_text(encoding="utf-8").splitlines()
    if symbol.line < 1 or symbol.end_line < symbol.line or symbol.end_line > len(lines):
        raise PackageInspectionError(
            f"Symbol source range is no longer valid: {symbol.qualified_name}"
        )
    return "\n".join(lines[symbol.line - 1 : symbol.end_line])


def render_package_report(inspection: PackageInspection) -> str:
    """Render a concise Markdown package and API inventory."""
    version = inspection.installed_version or "not installed / unknown"
    lines = [
        f"# Package: {inspection.name}",
        "",
        f"- Source root: `{inspection.source_root}`",
        f"- Distribution: `{inspection.distribution_name or 'unknown'}`",
        f"- Installed version: `{version}`",
        "- Analysis: static source parsing; inspected code was not imported or executed",
        "",
        "## Modules",
        "",
    ]

    for module in inspection.modules:
        lines.extend(
            [
                f"### `{module.name}`",
                "",
                f"- Source: `{module.source_file}`",
                f"- Package module: `{module.is_package}`",
            ]
        )
        if module.imports:
            lines.append(f"- Imports: {', '.join(f'`{name}`' for name in module.imports)}")
        if module.docstring:
            lines.extend(["", module.docstring])
        if module.symbols:
            lines.extend(["", "Symbols:"])
            for symbol in module.symbols:
                signature = symbol.signature or ""
                lines.append(
                    f"- `{symbol.qualified_name}{signature}` "
                    f"({symbol.kind}, {symbol.visibility}, {symbol.source_file}:{symbol.line})"
                )
                if symbol.base_classes:
                    bases = ", ".join(f"`{base}`" for base in symbol.base_classes)
                    lines.append(f"  - Bases: {bases}")
                if symbol.decorators:
                    decorators = ", ".join(f"`@{item}`" for item in symbol.decorators)
                    lines.append(f"  - Decorators: {decorators}")
                if symbol.docstring:
                    lines.append(f"  - {symbol.docstring}")
        if module.calls:
            lines.extend(["", "Static call references (inferred, not runtime-observed):"])
            for call in module.calls:
                target = f" -> `{call.target}`" if call.target else ""
                lines.append(
                    f"- `{call.caller}` calls `{call.expression}`{target} "
                    f"({call.resolution}, {call.source_file}:{call.line})"
                )
        lines.append("")

    if inspection.external_imports:
        lines.extend(
            [
                "## External Imports",
                "",
                ", ".join(f"`{name}`" for name in inspection.external_imports),
                "",
            ]
        )
    if inspection.installed_dependencies:
        lines.extend(
            [
                "## Installed Dependencies",
                "",
                *[f"- `{dependency}`" for dependency in inspection.installed_dependencies],
                "",
            ]
        )
    if inspection.declared_dependencies:
        lines.extend(
            [
                "## Distribution Requirements",
                "",
                *[f"- `{dependency}`" for dependency in inspection.declared_dependencies],
                "",
            ]
        )
    return "\n".join(lines).rstrip() + "\n"


def _all_symbols(inspection: PackageInspection) -> tuple[PackageSymbol, ...]:
    return tuple(symbol for module in inspection.modules for symbol in module.symbols)


def _symbol_change(
    qualified_name: str,
    previous: PackageSymbol,
    current: PackageSymbol,
) -> SymbolChange:
    fields = (
        "kind",
        "signature",
        "visibility",
        "decorators",
        "base_classes",
    )
    changed_fields = tuple(
        field for field in fields if getattr(previous, field) != getattr(current, field)
    )
    return SymbolChange(
        qualified_name=qualified_name,
        changed_fields=changed_fields,
        previous_signature=previous.signature,
        current_signature=current.signature,
    )
