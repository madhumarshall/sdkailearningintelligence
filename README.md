# AI SDK Academy

A lightweight, provider-isolated learning and documentation platform for AI SDKs.
The current implementation includes an explicit specialist dispatch core,
static-first Python package inspection, SQLite-backed learning progress,
official-source documentation snapshots and search, provisional change
detection, and a command-line interface. Provider model adapters, automatic
routing, comprehensive source-verified curricula, scheduled update checks,
and MCP integration are not implemented.

## Requirements

- Python 3.12 or newer
- No third-party runtime dependencies in the initial milestone

## Start the academy

Open Git Bash in this project folder and run:

```bash
bash run.sh
```

On Ubuntu, open a terminal in the project folder and run the same command.
The first run creates a project-local virtual environment; subsequent runs
reuse it. Python 3.12 or newer must already be installed: a virtual environment
cannot create Python itself. If Ubuntu reports that `venv` is unavailable,
install the venv package matching your Python version. The launcher does not
download Python or install packages.

At the `academy>` prompt, type:

1. `tracks` — list exact SDK identifiers.
2. `learn openai-python` — start or resume its available lesson.
3. `progress openai-python` — see progress.
4. `help` — see all commands; `exit` — quit.

Replace `openai-python` with an identifier from `tracks`. The current menu
accepts commands, not natural-language questions. It cannot yet review your
practical or record an assessment through the menu.

The database is `.runtime\academy.sqlite3` inside the project. When moving the
project, include `.runtime` if you want to keep progress. Do not copy
`.venv-windows` or `.venv-unix`; the launcher creates a fresh environment on
the other system. Ubuntu support is intended but has not been tested here.

## Use with an AI coding CLI

Open Copilot, Claude Code, Codex, or another coding CLI in this project folder
and ask it to read `AGENTS.md` and `README.md`. These describe the existing
services and safe usage. `CLAUDE.md` and `.github\copilot-instructions.md`
also point to the shared instructions. Automatic instruction discovery
depends on the CLI and its settings; explicitly ask it to read the files if
needed. This is codebase access, not an MCP server or a built-in model adapter.
The coding CLI needs its own installation and authentication.

## Verify

From this directory in Git Bash or Ubuntu:

```bash
bash run.sh test
```

## Current orchestration contract

An application registers a specialist under a provider/SDK identifier and
dispatches a question explicitly to that identifier. Unregistered specialists,
duplicate identifiers and empty questions are reported as errors. Automatic
provider detection is intentionally not implemented yet.

`inspect_package(path)` inventories Python modules, imports, top-level classes
and functions, class methods, signatures, annotations, defaults, decorators,
docstrings, source locations and available installed distribution versions.
It parses source with `ast` and reads installed metadata; it never imports or
executes the inspected package. It reports static-inferred call references,
imported/installed dependencies and declared distribution requirements.
`read_symbol_source`, `compare_package_versions` and
`render_package_report` support source navigation, static API comparisons and
Markdown inventory output. Runtime tracing, dependency conflict analysis,
vulnerability feeds and isolated execution labs are not implemented yet.

`AcademyStore` keeps the SDK registry, per-SDK learning groups, lessons,
practical results, assessments, and progress in one SQLite database. The
built-in catalog includes provider SDKs, agent frameworks, MCP, vector stores
and AI frameworks. Only the source-backed orientation lesson is enabled for
tracks whose official sources have been checked; other groups remain
unreviewed until their capabilities are verified, rather than inheriting
features from another SDK. A lesson cannot be completed without a passed
practical and assessment score of at least 70%.

`DocumentationService` registers sources only under an SDK's official
allowlisted HTTPS domains. Explicit refreshes are size-bounded, follow only
same-domain redirects, use ETag/Last-Modified when available, preserve
content-hashed snapshots, and index the latest snapshot with SQLite FTS5.
Text changes receive a provisional, rule-based classification and suggested
learning-group/lesson review links; curriculum content is never rewritten
automatically. Refresh batches are capped at three sources and return the
remaining source IDs for the next batch. There is no background scheduler yet.

Create an in-memory store for tests, or pass a file path for persistent
progress:

```python
from sdkaiintelligence.learning import AcademyStore, seed_builtin_catalog

with AcademyStore(r".runtime\academy.sqlite3") as store:
    seed_builtin_catalog(store)
```

For a verified track, register its official sources and refresh a bounded
batch explicitly with `DocumentationService`; the refresh call performs network
requests, while search reads only the latest saved snapshot for that SDK:

```python
from sdkaiintelligence.docs.service import DocumentationService
from sdkaiintelligence.learning import AcademyStore, seed_builtin_catalog

with AcademyStore(r".runtime\academy.sqlite3") as store:
    seed_builtin_catalog(store)
    docs = DocumentationService(store)
    docs.register_verified_track_sources("openai-python")
    batch = docs.refresh_sdk("openai-python")
    evidence = docs.search("openai-python", "Responses API")
```

Provider examples and documentation must remain isolated. Cross-provider
answers will be enabled only through an explicit comparison workflow.

## CLI

The launcher also exposes the existing non-interactive commands. The database
defaults to `.runtime\academy.sqlite3`; `--db` must appear before the
subcommand.

```bash
bash run.sh tracks
bash run.sh docs-search openai-python "Responses API"
bash run.sh docs-refresh openai-python --limit 3
bash run.sh --help
```

The interactive menu operates offline and uses exact SDK identifiers from
`tracks`. `learn` and `resume` start or resume an available verified lesson;
they never mark a lesson complete. Natural-language routing and interactive
assessment are not yet implemented.

`docs-refresh` performs an explicit network fetch from registered official
HTTPS sources. It never runs in the background. Search is local and uses
previously saved snapshots.
