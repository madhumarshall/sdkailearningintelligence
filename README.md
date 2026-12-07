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

On Git Bash or Ubuntu, run the launcher directly:

```bash
./run.sh
```

If executable mode was not preserved by an archive or local copy, `bash run.sh`
is the fallback. A fresh Git clone preserves the committed executable mode.
The first run creates a project-local virtual environment; subsequent runs
reuse it. Python 3.12 or newer must already be installed: a virtual environment
cannot create Python itself. If Ubuntu reports that `venv` is unavailable,
install the venv package matching your Python version. The launcher does not
download Python or install packages.

## Manual runner: Copilot, Codex/ChatGPT, Claude, and NVIDIA robotics

Use the dedicated grouped runner when you want one menu-driven path without
learning-progress state or online release checks:

```bash
./run.sh manual
```

Or:

```bash
./runManually.py
```

The runner groups:

1. GitHub Copilot and Copilot CLI
2. OpenAI ChatGPT, Codex, Responses, and Agents
3. Anthropic Claude, Claude Code, and Claude Agent SDK
4. NVIDIA Robotics: Isaac Sim, Isaac ROS 2/cuVSLAM, Isaac Lab, Jetson, and sim-to-real
5. Shared MCP and agent engineering
6. RAG and Vector Databases
7. Agentic AI and Autonomous Agents
8. Production AI Engineering and Career Path

The Agentic AI family explicitly covers the industry terms **agent**, **agentic
AI**, **autonomous agent**, autonomy levels, bounded agent loops, planning and
replanning, memory/state, tools and schemas, multi-agent handoffs, human
approval, safety, and evaluation. It combines provider examples from Copilot,
OpenAI Agents, Claude Agent SDK, MCP, NVIDIA NeMo, LangGraph, and LangChain.

The Production AI Engineering family fills the industry gaps that are not
provider SDK features: asynchronous services, model selection, evaluation
datasets, prompt injection, privacy, observability, retries and cost budgets,
model gateways, fine-tuning/LoRA, local inference and quantization, RAG
freshness, multimodal systems, human approval, LLMOps, Kubernetes, product UX,
and a portfolio sequence. This is a practical AI-engineer roadmap rather than
only an agent-framework list.

Each topic shows:

- What it is
- Architecture and execution flow
- How to use it
- Reviewed or framework-specific snippet
- Requirements, cautions, and official source
- `c` copy snippet
- `w` safe step-by-step walkthrough
- Back and Exit

Walkthrough mode explains code one line at a time and does **not** call OpenAI,
Anthropic, Copilot, ROS 2, Jetson, Isaac Sim, or physical hardware. Copy/run
provider examples only after reviewing credentials, cost, data handling, and
approval requirements.

### Local manual UI

To browse the same complete `manual_catalog.py` data in a local browser:

```bash
bash runManuallyUi.sh
```

Choose Firefox explicitly on Ubuntu:

```bash
bash runManuallyUi.sh --browser firefox
```

Choose Microsoft Edge on Windows Git Bash:

```bash
bash runManuallyUi.sh --browser edge
```

Or invoke Python explicitly (recommended where direct script execution can
report an OS permission error):

```bash
python runManuallyUi.py
python runManuallyUi.py --no-browser
python runManuallyUi.py --browser edge
```

PowerShell:

```powershell
.\.venv-windows\Scripts\python.exe .\runManuallyUi.py --no-browser
```

The UI is bound to `127.0.0.1`, opens no outbound connection, and supports
search, family filtering, complete topic details, clipboard copying, Back,
Home, and **Quit server**. It is display-only: snippets are never executed.
Use `--browser default|firefox|edge|chrome`, `--host`, `--port`, and
`--no-browser` to control local startup. The default browser follows the
operating-system preference. If the selected browser is unavailable, the URL
is printed so it can be opened manually in Firefox/Mozilla or Edge.

Direct bounded commands:

```bash
bash run.sh manual --list
bash run.sh manual --family nvidia-robotics
bash run.sh manual --family openai-codex-chatgpt --topic codex-cli
bash run.sh manual --family anthropic-claude --topic claude-code
bash run.sh manual --family copilot --topic copilot-cli --copy
bash run.sh manual --family production-ai-engineering --topic "production-ai:1"
bash run.sh manual --family nvidia-robotics --topic "nvidia-robotics:8" --walkthrough
```

NVIDIA robotics examples target supported simulation/edge environments and
intentionally include no automatic robot actuation. The runManually wrapper and
new manual `m` option in the main academy menu are offline and no new packages
are installed.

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
On the SDK page, select a group and then a topic. Its concept, usage and
available example appear together without further selections. Enter `c` to copy
code, `0` to go back, or `q` to exit. Enter `a` on the SDK page only if you
want advanced module browsing or source inspection.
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
integrations, then `1` for MCP servers. For the agent loop, choose `1`
(Fundamentals and setup), then `2` (The agent loop). Each screen shows the
available explanation, usage, example, requirements and source together.
Topics without reviewed code are marked in their group; examples are not
fabricated. Clipboard copying on Linux requires `wl-copy`, `xclip` or `xsel`
and a working graphical clipboard. The academy does not run examples; model
calls require credentials, send data to providers and may cost money.
In SDK lists, use `n` and `p` for the next and previous pages, or `0` to go
back. Type `clear` to clear the screen and show the menu again.

Copilot's groups include the topics in the official feature guide index checked
on 2026-12-05, plus selected setup, security and diagnostics guides. Twenty-three core
topics have detailed integration guides; topics without reviewed code remain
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
For example, enter `1`, `4`, `7`, `1` to see the RAG explanation, integration
steps and example together. The example uses a small
keyword lookup; real vector search requires a separate embeddings provider
and vector index. The Voyage example requires its own package, credential and
approved external service.
OpenAI Agents includes a guide to hosted file-search RAG. NVIDIA NeMo Agent
Toolkit is SDK number 7 and has guides for agents, embeddings, retrieval,
evaluation, MCP and A2A. NVIDIA NIM is a separate inference service, not the
same product as NeMo Agent Toolkit. Configuration fragments need the
additional components stated in their integration and requirements tabs.
The MCP Python SDK has nine guides for version 2.x, including tools, resources,
prompts, transports and protocol types. OpenAI Python also has nine guides,
including embeddings and vector stores. Claude Agent, Google Gen AI, LangChain,
LangGraph, Amazon Bedrock, Chroma, Qdrant, FAISS and pgvector include selected
guides. These examples have not been run against the SDKs or a database.
Coverage is not exhaustive; many SDKs and concepts still lack guides or
reviewed code.

The **u** action contacts the GitHub API only when selected, for SDKs with a
configured official release repository. It shows the release tag, published
date, UTC check time and source, or reports a failure. It does not analyze
release notes or generate examples of new release features. The guides shown
after a successful check are reviewed separately and are **not verified for
that release**. Browsing and searching remain offline.
Under **a: Advanced tools**, **Explore installed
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
