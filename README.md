# AI SDK Academy

A lightweight, provider-isolated learning and documentation platform for AI SDKs.
The current implementation includes an explicit specialist dispatch core,
static-first Python package inspection, SQLite-backed learning progress,
official-source documentation snapshots and search, provisional change
detection, selected live release checks, and a command-line interface. Provider model adapters, automatic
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

At the `academy>` prompt, choose a number and press Enter:

1. **Explore an SDK** — then choose an SDK, a group and a topic.
2. **View learning progress** — then choose the SDK.
3. **Find topics or search saved documentation** — choose an SDK, see its groups
   and suggested terms, then search. Reviewed topics can be selected; saved
   documents are reported separately and may not yet be indexed.
4. **u: Check latest release online** — choose an SDK to check GitHub's latest
   published release and then browse its existing guides.
5. **c: Certification and developer learning** — choose GitHub Copilot GH-300,
   Claude Certified Architect - Foundations, or OpenAI developer learning.
   The OpenAI track is **not a verified certification syllabus**. Select a domain and topic to see its concept,
   usage, example and source together. `c` copies the example, `0` goes back,
   and `q` exits. These are original study notes, not official questions or a
   guarantee of exam readiness.
Type **h** for help or **0** to exit. Once you choose an SDK, its topics
appear in groups; you do not need to choose the SDK again or enter search words.
Press **m** from any SDK page to browse reviewed modules and API components:
each entry shows its purpose, integration guidance, example, requirements and
source, and **c** copies its example. MCP Python 2.x and OpenAI Python have
eight entries each; Anthropic Python and OpenAI Agents have four each. These
are selected entry points, not exhaustive inventories.
Other SDKs show that module guides are not available yet. OpenAI entries such as
`client.responses` are client API resources, not Python module names. OpenAI
examples can use the network, incur costs and send data; replace placeholders
and provide credentials securely before running them.
The SDK list shows how many topics are available; **no guides yet** means
that track is not covered. The advanced source-inspection options are not
learning guides and never install packages. From search, type `b` to browse
groups instead of entering search words.

The certification tracks are separate from the SDK guides. GH-300 summarizes
the skill headings in Microsoft's 2026-08-07 outline. Claude covers all 30 task
statements in Anthropic's CCAR-F v1.0 guide (effective July 2026). These are
concise explanations, not complete coverage of every detail in the exam
outlines; outlines may change.

For Copilot, enter `1` at `academy>`, `1` for Copilot SDK, `3` for Tools and
integrations, then `1` for MCP servers. The topic explains its purpose, how to
use it, an example scenario, requirements and an official source. Topics marked
**integration guide** also include the runtime flow, integration steps, a
Python example fragment, expected behavior and cautions. For the agent loop,
choose `1` (Fundamentals and setup), then `2` (The agent loop) instead.
At a topic, choose a section: **1 Overview**, **2 How it works**,
**3 Integration**, **4 Code example**, **5 Requirements and cautions** or
**6 Sources**. Enter `0` to go back or `q` to exit from any menu. Enter `c` to copy
the topic's code to the system clipboard, or select it in the terminal if clipboard
support is unavailable. On Linux, copying requires `wl-copy`, `xclip` or
`xsel` and a working graphical clipboard. Code examples are displayed
only when reviewed; otherwise follow the official source for language-specific
examples. The academy does not run examples; model calls require credentials
and may cost money.
In SDK lists, use `n` and `p` for the next and previous pages, or `0` to go
back. Type `clear` to clear the screen and show the menu again.

Copilot's groups include the topics in the official feature guide index checked
on 2026-12-05, plus selected setup, security and diagnostics guides. Sixteen core
topics have detailed integration guides; topics marked **overview** remain
brief introductions, not complete API reference or reviewed code examples.
The Python fragments require an existing configured client or session and are
not executed by the academy. SDKs and
their documentation change; check the linked source for your version.
Anthropic Python now has 22 integration guides covering fundamentals, responses,
tools, images, token counts, batches, reliability, RAG, vectors and autonomous
tool loops. To browse them, enter
`1`, `4`, then select a group and topic. Replace `YOUR_MODEL` with an
available model before running applicable examples. The MCP example is a
fragment requiring an existing connection. These guides summarize selected
SDK topics, not the entire Claude API documentation.
For example, enter `1`, `4`, `7`, `1`, then `2`, `3` or `4` to explore the
RAG explanation, integration steps or example. The example uses a small
keyword lookup; real vector search requires a separate embeddings provider
and vector index. The Voyage example requires its own package, credential and
approved external service.
OpenAI Agents includes a guide to hosted file-search RAG. NVIDIA NeMo Agent
Toolkit is SDK number 7 and has guides for agents, embeddings, retrieval,
evaluation, MCP and A2A. NVIDIA NIM is a separate inference service, not the
same product as NeMo Agent Toolkit. Configuration fragments need the
additional components stated in their integration and requirements tabs.
The MCP Python SDK has four guides for version 2.x: tools, resources, prompts,
and in-process client testing. These examples have not been run against the SDK.
Other reviewed topic guides cover parts of OpenAI Python and Claude Agent SDK.
Coverage is not exhaustive; many SDKs and concepts still lack detailed guides.

The **u** action contacts the GitHub API only when selected, for SDKs with a
configured official release repository. It shows the release tag, published
date, UTC check time and source, or reports a failure. It does not analyze
release notes or generate examples of new release features. The guides shown
after a successful check are reviewed separately and are **not verified for
that release**. Browsing and searching remain offline.
Other SDKs show their registered
details and official sources rather than generic lessons. **Explore installed
Python modules** lists source modules using package metadata in the academy
environment and statically reads selected module symbols without importing the
package. Packages absent from that environment are reported as not installed.
**Inspect a Python package folder or file** browses local source without
installing it; a user-provided path is not automatically verified as belonging
to the selected SDK. Compiled or dynamically generated APIs may not appear.

The menu does not yet answer natural-language questions, review practicals,
or record assessments. Advanced typed commands such as `learn openai-python`
still work.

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
