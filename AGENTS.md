# AI SDK Academy: instructions for coding agents

- Read `README.md` for the launcher, interactive commands, architecture and
  current limitations. Use this same project and its existing services.
- From this directory run `bash run.sh`; use `bash run.sh test` for tests.
  CLI subcommands are available through `bash run.sh tracks` and
  `bash run.sh --help`. Do not send natural-language questions to `academy>`;
  its current interface accepts only the documented commands.
- `src/sdkaiintelligence/learning` owns the shared SQLite registry and learning
  state; `docs` handles saved documentation and updates; `packages` performs
  static inspection. Do not duplicate these services.
- Preserve provider isolation and distinguish source-verified information from
  assumptions. Do not claim unfinished provider adapters, MCP, automatic
  routing or comprehensive curricula are implemented.
- Never store secrets in project files or logs. Ask before network calls,
  package installation, executing inspected code, or destructive changes.
- Keep changes incremental and run relevant tests. The launcher creates a
  local virtual environment but does not install Python or dependencies.
