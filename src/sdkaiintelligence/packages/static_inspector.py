"""Static-first Python package inspection using source parsing and metadata."""

import ast
import importlib.metadata
import sys
from dataclasses import dataclass
from pathlib import Path

MAX_SOURCE_BYTES = 2 * 1024 * 1024
IGNORED_DIRECTORIES = {".git", ".venv", "__pycache__"}


class PackageInspectionError(ValueError):
    """Raised when a package cannot be safely inspected."""


@dataclass(frozen=True)
class PackageSymbol:
    name: str
    qualified_name: str
    kind: str
    source_file: str
    line: int
    end_line: int
    visibility: str
    signature: str | None = None
    docstring: str | None = None
    decorators: tuple[str, ...] = ()
    base_classes: tuple[str, ...] = ()


@dataclass(frozen=True)
class PackageModule:
    name: str
    source_file: str
    is_package: bool
    docstring: str | None
    imports: tuple[str, ...]
    symbols: tuple[PackageSymbol, ...]
    calls: tuple["PackageCall", ...]


@dataclass(frozen=True)
class PackageCall:
    module: str
    caller: str
    expression: str
    target: str | None
    resolution: str
    source_file: str
    line: int
    evidence: str = "static"


@dataclass(frozen=True)
class PackageInspection:
    name: str
    source_root: str
    distribution_name: str | None
    installed_version: str | None
    modules: tuple[PackageModule, ...]
    external_imports: tuple[str, ...]
    installed_dependencies: tuple[str, ...]
    declared_dependencies: tuple[str, ...]


def inspect_package(
    source_path: str | Path,
    *,
    package_name: str | None = None,
    distribution_name: str | None = None,
) -> PackageInspection:
    """Inspect Python files and installed metadata without importing the package."""
    requested_path = Path(source_path).expanduser()
    if not requested_path.exists():
        raise PackageInspectionError(f"Package path does not exist: {requested_path}")

    root = requested_path.resolve()
    if root.is_file():
        if root.suffix != ".py":
            raise PackageInspectionError(f"Expected a Python source file: {root}")
        source_root = root.parent
        files = [root]
        single_module = root.name != "__init__.py"
        inferred_name = root.stem if root.name != "__init__.py" else root.parent.name
    elif root.is_dir():
        source_root = root
        inferred_name = root.name
        single_module = False
        files = sorted(
            file
            for file in root.rglob("*.py")
            if not any(part in IGNORED_DIRECTORIES for part in file.parts)
        )
    else:
        raise PackageInspectionError(f"Package path is not a file or directory: {root}")

    if not files:
        raise PackageInspectionError(f"No Python source files found under: {source_root}")

    name = (package_name or inferred_name).strip()
    if not name.strip():
        raise PackageInspectionError("Package name must not be empty")

    modules: list[PackageModule] = []
    import_names: set[str] = set()
    pending_calls: list[tuple[str, str | None, str, str, str, int]] = []
    for file in files:
        resolved_file = file.resolve()
        if not resolved_file.is_relative_to(source_root):
            raise PackageInspectionError(f"Source file escapes package root: {file}")
        if resolved_file.stat().st_size > MAX_SOURCE_BYTES:
            raise PackageInspectionError(
                f"Source file exceeds {MAX_SOURCE_BYTES} bytes: {resolved_file}"
            )

        try:
            source = resolved_file.read_text(encoding="utf-8")
        except UnicodeDecodeError as error:
            raise PackageInspectionError(f"Source file is not UTF-8: {resolved_file}") from error

        try:
            tree = ast.parse(source, filename=str(resolved_file))
        except SyntaxError as error:
            raise PackageInspectionError(
                f"Cannot parse {resolved_file}:{error.lineno}: {error.msg}"
            ) from error

        if single_module:
            module_name, is_package = name, False
        else:
            module_name, is_package = _module_name(source_root, resolved_file, name)
        imports = _module_imports(tree)
        import_names.update(_import_roots(imports))
        symbols = _symbols(
            tree, module_name, resolved_file.relative_to(source_root).as_posix()
        )
        pending_calls.extend(
            _calls(tree, module_name, resolved_file.relative_to(source_root).as_posix())
        )
        modules.append(
            PackageModule(
                name=module_name,
                source_file=resolved_file.relative_to(source_root).as_posix(),
                is_package=is_package,
                docstring=ast.get_docstring(tree),
                imports=imports,
                symbols=symbols,
                calls=(),
            )
        )

    import_map = importlib.metadata.packages_distributions()
    package_root = name.split(".", maxsplit=1)[0]
    external_imports = tuple(
        sorted(
            import_name
            for import_name in import_names
            if import_name not in sys.stdlib_module_names and import_name != package_root
        )
    )
    installed_dependencies = _installed_dependencies(external_imports, import_map)

    resolved_distribution = distribution_name
    if resolved_distribution is None:
        candidates = import_map.get(package_root, [])
        if len(candidates) == 1:
            resolved_distribution = candidates[0]
    installed_version = _installed_version(resolved_distribution)
    declared_dependencies = _declared_dependencies(resolved_distribution)
    symbols = tuple(symbol for module in modules for symbol in module.symbols)
    calls = _resolve_calls(pending_calls, symbols)
    calls_by_module: dict[str, list[PackageCall]] = {}
    for call in calls:
        calls_by_module.setdefault(call.module, []).append(call)
    modules = [
        PackageModule(
            name=module.name,
            source_file=module.source_file,
            is_package=module.is_package,
            docstring=module.docstring,
            imports=module.imports,
            symbols=module.symbols,
            calls=tuple(calls_by_module.get(module.name, ())),
        )
        for module in modules
    ]

    return PackageInspection(
        name=name,
        source_root=str(source_root),
        distribution_name=resolved_distribution,
        installed_version=installed_version,
        modules=tuple(modules),
        external_imports=external_imports,
        installed_dependencies=installed_dependencies,
        declared_dependencies=declared_dependencies,
    )


def _module_name(source_root: Path, source_file: Path, package_name: str) -> tuple[str, bool]:
    relative = source_file.relative_to(source_root)
    if relative.name == "__init__.py":
        nested_parts = relative.parent.parts
        parts = (package_name, *nested_parts)
        return ".".join(parts), True

    module_parts = relative.with_suffix("").parts
    return ".".join((package_name, *module_parts)), False


def _module_imports(tree: ast.Module) -> tuple[str, ...]:
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            imports.add(node.module)
    return tuple(sorted(imports))


def _import_roots(imports: tuple[str, ...]) -> set[str]:
    return {import_name.split(".", maxsplit=1)[0] for import_name in imports}


def _installed_dependencies(
    imports: tuple[str, ...],
    import_map: dict[str, list[str]],
) -> tuple[str, ...]:
    distributions = {
        distribution
        for import_name in imports
        for distribution in import_map.get(import_name, [])
    }
    installed: list[str] = []
    for distribution in sorted(distributions, key=str.casefold):
        version = _installed_version(distribution)
        if version is not None:
            installed.append(f"{distribution}=={version}")
    return tuple(installed)


def _installed_version(distribution_name: str | None) -> str | None:
    if distribution_name is None:
        return None
    try:
        return importlib.metadata.version(distribution_name)
    except importlib.metadata.PackageNotFoundError:
        return None


def _declared_dependencies(distribution_name: str | None) -> tuple[str, ...]:
    if distribution_name is None:
        return ()
    try:
        requirements = importlib.metadata.requires(distribution_name)
    except importlib.metadata.PackageNotFoundError:
        return ()
    return tuple(sorted(requirements or (), key=str.casefold))


def _symbols(tree: ast.Module, module_name: str, source_file: str) -> tuple[PackageSymbol, ...]:
    result: list[PackageSymbol] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            result.append(_function_symbol(node, module_name, source_file, owner=None))
        elif isinstance(node, ast.ClassDef):
            result.append(_class_symbol(node, module_name, source_file))
            for member in node.body:
                if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    result.append(
                        _function_symbol(member, module_name, source_file, owner=node.name)
                    )
    return tuple(result)


def _calls(
    tree: ast.Module, module_name: str, source_file: str
) -> list[tuple[str, str | None, str, str, str, int]]:
    result: list[tuple[str, str | None, str, str, str, int]] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            result.extend(_calls_in_scope(node, module_name, None, source_file))
        elif isinstance(node, ast.ClassDef):
            for member in node.body:
                if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    result.extend(_calls_in_scope(member, module_name, node.name, source_file))
    return result


def _calls_in_scope(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    module_name: str,
    owner: str | None,
    source_file: str,
) -> list[tuple[str, str | None, str, str, str, int]]:
    prefix = f"{module_name}.{owner}" if owner else module_name
    visitor = _CallVisitor()
    for statement in node.body:
        visitor.visit(statement)
    return [
        (module_name, owner, f"{prefix}.{node.name}", expression, source_file, line)
        for expression, line in visitor.calls
    ]


class _CallVisitor(ast.NodeVisitor):
    def __init__(self) -> None:
        self.calls: list[tuple[str, int]] = []

    def visit_Call(self, node: ast.Call) -> None:
        self.calls.append((ast.unparse(node.func), node.lineno))
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        return

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        return

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        return

    def visit_Lambda(self, node: ast.Lambda) -> None:
        return


def _resolve_calls(
    pending: list[tuple[str, str | None, str, str, str, int]],
    symbols: tuple[PackageSymbol, ...],
) -> tuple[PackageCall, ...]:
    by_qualified_name = {symbol.qualified_name: symbol for symbol in symbols}
    by_name: dict[str, list[PackageSymbol]] = {}
    for symbol in symbols:
        by_name.setdefault(symbol.name, []).append(symbol)

    resolved: list[PackageCall] = []
    for module_name, owner, caller, expression, source_file, line in pending:
        target: str | None = None
        simple_name = expression.rsplit(".", maxsplit=1)[-1]
        if expression.startswith(("self.", "cls.")) and owner:
            candidate = f"{module_name}.{owner}.{simple_name}"
            if candidate in by_qualified_name:
                target = candidate
        elif "." not in expression:
            owner_candidate = f"{module_name}.{owner}.{expression}" if owner else ""
            module_candidate = f"{module_name}.{expression}"
            if owner_candidate in by_qualified_name:
                target = owner_candidate
            elif module_candidate in by_qualified_name:
                target = module_candidate
            else:
                candidates = by_name.get(expression, [])
                if len(candidates) == 1:
                    target = candidates[0].qualified_name

        resolved.append(
            PackageCall(
                module=module_name,
                caller=caller,
                expression=expression,
                target=target,
                resolution="resolved_local" if target else "unresolved",
                source_file=source_file,
                line=line,
            )
        )
    return tuple(resolved)


def _class_symbol(node: ast.ClassDef, module_name: str, source_file: str) -> PackageSymbol:
    return PackageSymbol(
        name=node.name,
        qualified_name=f"{module_name}.{node.name}",
        kind="class",
        source_file=source_file,
        line=node.lineno,
        end_line=node.end_lineno or node.lineno,
        visibility=_visibility(node.name),
        docstring=ast.get_docstring(node),
        decorators=tuple(ast.unparse(decorator) for decorator in node.decorator_list),
        base_classes=tuple(ast.unparse(base) for base in node.bases),
    )


def _function_symbol(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    module_name: str,
    source_file: str,
    owner: str | None,
) -> PackageSymbol:
    prefix = f"{module_name}.{owner}" if owner else module_name
    return PackageSymbol(
        name=node.name,
        qualified_name=f"{prefix}.{node.name}",
        kind="method" if owner else "function",
        source_file=source_file,
        line=node.lineno,
        end_line=node.end_lineno or node.lineno,
        visibility=_visibility(node.name),
        signature=_signature(node),
        docstring=ast.get_docstring(node),
        decorators=tuple(ast.unparse(decorator) for decorator in node.decorator_list),
    )


def _visibility(name: str) -> str:
    return "internal" if name.startswith("_") else "public"


def _signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    arguments = node.args
    positional = arguments.posonlyargs + arguments.args
    default_offset = len(positional) - len(arguments.defaults)
    rendered: list[str] = []

    for index, argument in enumerate(positional):
        default = arguments.defaults[index - default_offset] if index >= default_offset else None
        rendered.append(_render_argument(argument, default))
        if arguments.posonlyargs and index == len(arguments.posonlyargs) - 1:
            rendered.append("/")

    if arguments.vararg is not None:
        rendered.append("*" + _render_argument(arguments.vararg))
    elif arguments.kwonlyargs:
        rendered.append("*")

    for argument, default in zip(arguments.kwonlyargs, arguments.kw_defaults, strict=True):
        rendered.append(_render_argument(argument, default))

    if arguments.kwarg is not None:
        rendered.append("**" + _render_argument(arguments.kwarg))

    result = f"({', '.join(rendered)})"
    if node.returns is not None:
        result += f" -> {ast.unparse(node.returns)}"
    return result


def _render_argument(argument: ast.arg, default: ast.expr | None = None) -> str:
    rendered = argument.arg
    if argument.annotation is not None:
        rendered += f": {ast.unparse(argument.annotation)}"
    if default is not None:
        rendered += f" = {ast.unparse(default)}"
    return rendered
