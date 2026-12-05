"""Discover installed Python modules through distribution metadata, without imports."""

from dataclasses import dataclass
from importlib import metadata
from pathlib import Path


@dataclass(frozen=True)
class InstalledModule:
    name: str
    source_path: Path


@dataclass(frozen=True)
class InstalledPackage:
    distribution: str
    version: str | None
    modules: tuple[InstalledModule, ...]
    metadata_available: bool


def discover_installed_packages(names: tuple[str, ...]) -> tuple[InstalledPackage, ...]:
    """List Python source modules recorded by each distribution in this environment."""
    packages = []
    for name in names:
        if name.startswith("@") or ":" in name:
            continue
        try:
            dist = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            packages.append(InstalledPackage(name, None, (), False))
            continue
        entries = dist.files
        modules: dict[str, InstalledModule] = {}
        root = Path(dist.locate_file("")).resolve()
        if entries is not None:
            for entry in entries:
                parts = entry.parts
                if not parts or ".." in parts or not parts[-1].endswith(".py"):
                    continue
                names_in_path = list(parts[:-1])
                if parts[-1] != "__init__.py":
                    names_in_path.append(parts[-1][:-3])
                if not names_in_path or not all(part.isidentifier() for part in names_in_path):
                    continue
                path = Path(dist.locate_file(entry)).resolve()
                if not path.is_relative_to(root) or not path.is_file():
                    continue
                module_name = ".".join(names_in_path)
                modules[module_name] = InstalledModule(module_name, path)
        packages.append(
            InstalledPackage(
                name,
                dist.version,
                tuple(modules[key] for key in sorted(modules)),
                entries is not None,
            )
        )
    return tuple(packages)
