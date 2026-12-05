"""Original study notes organized by published certification objectives."""

from dataclasses import dataclass

from sdkaiintelligence.module_catalog import OPENAI_MODULES, OPENAI_SOURCE


@dataclass(frozen=True)
class StudyTopic:
    title: str
    concept: str
    usage: str
    example: str


@dataclass(frozen=True)
class StudyDomain:
    title: str
    topics: tuple[StudyTopic, ...]


@dataclass(frozen=True)
class StudyTrack:
    title: str
    outline_date: str
    source: str
    domains: tuple[StudyDomain, ...]
    is_certification: bool = True


COPILOT = StudyTrack(
    "GitHub Copilot certification (GH-300)",
    "Microsoft study guide: skills measured as of 2026-08-07; reviewed 2026-12-05",
    "https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/gh-300",
    (
        StudyDomain("Responsible AI (15-20%)", (
            StudyTopic("Responsible AI principles",
                "Generated answers can be wrong, biased, insecure, or unsuitable for the task.",
                "Identify the risk, minimize sensitive inputs, and assign a person to review important outcomes.",
                "A generated eligibility rule excludes a valid case. Compare it with the approved policy and add a test."),
            StudyTopic("Validate AI output",
                "An assistant proposes output; the developer remains responsible for accepting it.",
                "Review the diff, run focused tests and security checks, and verify any factual claims.",
                "Ask for a parser, test malformed input, and reject the change if it accepts invalid records."),
        )),
        StudyDomain("Copilot features (25-30%)", (
            StudyTopic("IDE suggestions and chat",
                "Inline completion predicts code near the cursor; chat supports conversational assistance.",
                "Enable the supported editor integration, give relevant context, and inspect suggestions before accepting.",
                "Add a function signature and ask chat for boundary tests; review the resulting test assertions."),
            StudyTopic("Copilot CLI and sessions",
                "The CLI assists with development tasks in a terminal; available commands depend on the installed version.",
                "Use interactive help to discover current commands, inspect proposed actions, and restrict tool permissions.",
                "Ask the CLI to explain a failing test, inspect the files it requests, and review its proposed fix."),
            StudyTopic("Agents, edits, MCP and delegation",
                "Agent workflows may inspect files and invoke tools; MCP connects external tools and data.",
                "Choose trusted tools and scope access, divide independent tasks, then review and test changes.",
                "Ask an agent to update a parser while a separate read-only task examines related test cases."),
            StudyTopic("Reviews, Spaces and shared instructions",
                "Copilot surfaces support review, shared context, and reusable repository instructions.",
                "Keep review standards specific and review AI findings against the actual code and project policies.",
                "Ask for correctness issues in a pull request and require file, evidence, and impact for each finding."),
            StudyTopic("Organization policies, audit and subscriptions",
                "Administrators control feature availability and can audit or manage access through supported interfaces.",
                "Use least-privilege administration, verify plan and policy eligibility, and audit changes.",
                "Before enabling a feature for a team, check the organization policy and review the audit trail."),
        )),
        StudyDomain("Data and architecture (10-15%)", (
            StudyTopic("Prompt data flow and filtering",
                "An assistant constructs model input from a prompt and selected context; filtering may occur around the request.",
                "Understand the applicable product, plan and organization data policies before supplying code or data.",
                "For a private repository, check the applicable data-handling settings before submitting a code excerpt."),
            StudyTopic("Suggestion lifecycle and limitations",
                "A suggestion depends on the available context and model behavior; it is not guaranteed to be correct.",
                "Review generated code for dependencies, security, correctness and compatibility.",
                "A generated query uses the wrong column: compare it with the schema and run a focused test."),
        )),
        StudyDomain("Prompting and context (10-15%)", (
            StudyTopic("Prompt structure and context",
                "Clear task, relevant inputs, constraints and expected output help make requests actionable.",
                "Provide only authorized context and state the desired behavior and boundaries.",
                "Explain this function. List side effects and one edge case; do not modify any files."),
            StudyTopic("Zero-shot, few-shot and iteration",
                "Zero-shot gives a task directly; few-shot adds examples that demonstrate the desired pattern.",
                "Start with a clear request, add representative input/output pairs when needed, then refine using test results.",
                "Convert labels to slugs: 'Blue Sky' -> 'blue-sky'; 'Fast API' -> 'fast-api'. Handle empty input."),
        )),
        StudyDomain("Developer productivity (10-15%)", (
            StudyTopic("Generation, refactoring and documentation",
                "Copilot can propose code, modernization and explanations, but does not replace engineering review.",
                "Specify compatibility constraints, review changes against existing behavior and run regression tests.",
                "Refactor this method without changing its public API; list assumptions and run existing tests."),
            StudyTopic("Testing, security and performance",
                "Generated tests and improvement suggestions are hypotheses, not proof of correctness or security.",
                "Ask for concrete edge cases and independently verify assertions, threats and measurements.",
                "For this date parser, propose tests for invalid dates, timezone boundaries and empty input."),
        )),
        StudyDomain("Privacy and safeguards (10-15%)", (
            StudyTopic("Privacy, exclusions and output ownership",
                "Content exclusions and privacy controls depend on product and organization configuration.",
                "Check applicable settings and documentation; verify license and organizational rules before reuse.",
                "Confirm a confidential directory is excluded, then test the configured behavior with non-sensitive files."),
            StudyTopic("Public-code filtering and troubleshooting",
                "Public-code matching filters and exclusions are configurable safeguards, not complete security controls.",
                "Verify policy settings and supported clients, then investigate symptoms with non-sensitive test data.",
                "A suggestion is missing: check client status, policies and exclusion rules before changing settings."),
        )),
    ),
)

CLAUDE = StudyTrack(
    "Claude Certified Architect - Foundations (CCAR-F)",
    "Anthropic exam guide v1.0, effective July 2026; reviewed 2026-12-05",
    "https://anthropic-partners.skilljar.com/claude-certified-architect-foundations-certification",
    (
        StudyDomain("Agent architecture and orchestration (27%)", (
            StudyTopic("1.1 Agent loops",
                "A tool-use response requests work; the application runs approved tools and returns their results. "
                "An end-turn response ends the model's turn.",
                "Inspect stop reasons and preserve tool-call IDs; apply independent safety and cost limits.",
                "Model requests lookup_order -> app validates access -> returns matching tool result -> model responds."),
            StudyTopic("1.2 Coordinator and specialists",
                "A coordinator divides work, routes evidence between isolated specialists and combines their results.",
                "Select specialists based on the task; inspect gaps and explicitly pass findings with source metadata.",
                "Research agent finds sources; analysis agent receives citations; coordinator checks gaps before synthesis."),
            StudyTopic("1.3 Subagent context and invocation",
                "Subagents do not automatically share the coordinator's conversation; their tool access is configured.",
                "Provide the objective, relevant evidence and constraints in the delegated task; allow only necessary tools.",
                "Delegate: 'Review these two files for null handling; return file, line and evidence; do not edit.'"),
            StudyTopic("1.4 Workflow gates and handoffs",
                "A policy requirement enforced in application code is stronger than an instruction to the model.",
                "Check prerequisites before sensitive actions and provide structured context when escalating.",
                "Block a refund until verified identity and policy checks pass; hand the case summary to a human otherwise."),
            StudyTopic("1.5 Hooks and normalization",
                "Hooks can inspect tool calls or results, including policy checks and output transformations.",
                "Enforce critical rules before side effects; normalize tool data before giving it to the model.",
                "Pre-tool check rejects an unauthorized refund; post-tool processing converts timestamps to ISO 8601."),
            StudyTopic("1.6 Task decomposition",
                "Fixed steps suit predictable workflows; adaptive decomposition suits open-ended investigation.",
                "Use independent per-file reviews followed by a cross-file pass, or adapt subtasks to discoveries.",
                "Review each changed file for local bugs, then trace how the changed API affects its callers."),
            StudyTopic("1.7 Sessions, resumption and forks",
                "Resuming keeps prior context; forking explores alternatives from a shared baseline.",
                "When underlying files changed, tell the agent and re-read affected evidence rather than trusting stale results.",
                "Resume a named investigation after a code change and ask the agent to recheck the modified repository files."),
        )),
        StudyDomain("Tool design and MCP (18%)", (
            StudyTopic("2.1 Tool contracts",
                "Clear names, descriptions and schemas help a model distinguish similar tools.",
                "Specify purpose, inputs, outputs, constraints and when the tool should be used.",
                "Name one tool search_public_docs and another get_private_order; document authorization and expected IDs."),
            StudyTopic("2.2 Structured tool errors",
                "A timeout, invalid argument, denied permission and empty successful result require different handling.",
                "Return explicit failure category and retryability; do not disguise an error as an empty result.",
                '{"status":"error","category":"permission","retryable":false,"message":"Access denied"}'),
            StudyTopic("2.3 Tool selection and scope",
                "An agent's tool set should match its responsibilities; tool-choice settings control model selection.",
                "Restrict tools by role and enforce sensitive authorization outside the model.",
                "Give a research agent read-only search tools, not refund or account-update operations."),
            StudyTopic("2.4 MCP integration",
                "MCP servers expose tools and resources; configurations can be personal or shared with a project.",
                "Configure trusted servers and credentials securely; review tool permissions and resource scope.",
                "Share a project MCP configuration that references a token environment variable, not a literal secret."),
            StudyTopic("2.5 Built-in file and shell tools",
                "Glob locates paths; Grep finds content; Read inspects; Edit and Write change files; Bash runs commands.",
                "Use the narrowest suitable tool and inspect files before editing or executing commands.",
                "Find test paths with Glob, locate a function with Grep, then Read its callers before making changes."),
        )),
        StudyDomain("Claude Code workflows (20%)", (
            StudyTopic("3.1 CLAUDE.md hierarchy",
                "User, project and directory instructions have different scopes; personal files are not team-shared.",
                "Put shared standards in versioned project instructions and use focused rule files when appropriate.",
                "Keep team test conventions in project CLAUDE.md and personal preferences in the user-level file."),
            StudyTopic("3.2 Commands and skills",
                "Commands and skills package repeatable workflows; skill configuration can define tool access and context.",
                "Share project-level workflows when the team needs them; keep personal variants separately named.",
                "Create a review skill that requests evidence and permits only the tools needed for review."),
            StudyTopic("3.3 Path-specific rules",
                "Rules with path patterns apply relevant conventions to matching files instead of every task.",
                "Scope rules to the file types or paths they govern, and test that the patterns match.",
                "Use a rule scoped to test files to describe fixture conventions without applying it to unrelated code."),
            StudyTopic("3.4 Plan mode versus direct execution",
                "Planning is useful when scope or architecture is uncertain; a clear small fix may not need a separate plan.",
                "Explore and compare approaches before broad migrations; implement narrow, understood changes directly.",
                "Plan a multi-service migration first; directly fix a well-understood validation error in one function."),
            StudyTopic("3.5 Iterative refinement",
                "Examples and test failures provide concrete feedback when natural-language requirements are ambiguous.",
                "Supply representative cases, inspect results and iterate on specific failures.",
                "Input: empty date -> validation error. Input: valid date -> parsed value. Add a leap-day case."),
            StudyTopic("3.6 CI and independent review",
                "Non-interactive execution and structured results can integrate an assistant into CI.",
                "Use restricted credentials and explicit permissions; validate output and independently review generated changes.",
                "Run a separate review job on a diff and require structured findings with file, evidence and severity."),
        )),
        StudyDomain("Prompting and structured output (20%)", (
            StudyTopic("4.1 Specific review criteria",
                "Concrete criteria reduce ambiguous findings better than vague instructions to be careful.",
                "Define what to report, what to ignore, and the evidence required.",
                "Report only comments that contradict observable code behavior; include the file and conflicting code."),
            StudyTopic("4.2 Few-shot examples",
                "Examples demonstrate the intended classification or output structure to the model.",
                "Use representative cases including ambiguous and negative examples; check for overfitting.",
                "Example: missing optional field -> null; unsupported value -> 'unclear'; do not invent facts."),
            StudyTopic("4.3 Schema-constrained extraction",
                "Schemas constrain output shape, but syntactically valid fields can still contain incorrect facts.",
                "Choose tool selection deliberately, allow unknown values, and validate extracted values against the source.",
                "Extract invoice number and optional due date; return null when no due date appears."),
            StudyTopic("4.4 Validation and retry feedback",
                "Validation detects semantic and structural problems; a retry cannot recover information missing from the source.",
                "Return specific validation errors to a bounded retry; escalate or mark missing data rather than guessing.",
                "If stated total differs from the sum of items, ask for re-extraction with the discrepancy identified."),
            StudyTopic("4.5 Batch processing",
                "Asynchronous batches suit latency-tolerant work, not requests that must finish before a blocking decision.",
                "Correlate results using request IDs, track failures and retry only eligible failed items.",
                "Submit nightly document extraction with a unique ID per document; separately retry failed records."),
            StudyTopic("4.6 Independent and multi-pass review",
                "A separate review context can challenge assumptions made while generating a change.",
                "Review individual files, then assess cross-file behavior; validate each finding against code.",
                "Use one session to implement a change and another to independently examine the final diff and tests."),
        )),
        StudyDomain("Context and reliability (15%)", (
            StudyTopic("5.1 Preserve important context",
                "Long conversations and verbose tool outputs can obscure exact facts or exhaust context.",
                "Keep key IDs, dates and amounts in a structured facts block and trim irrelevant tool fields.",
                "Preserve order ID, refund amount and date separately from a narrative case summary."),
            StudyTopic("5.2 Escalation and ambiguity",
                "Human requests, unresolved ambiguity and policy exceptions need explicit escalation or clarification.",
                "Honor an explicit human request and ask for an additional identifier when multiple records match.",
                "Two customers share a name: ask for another approved identifier instead of picking one."),
            StudyTopic("5.3 Multi-agent error propagation",
                "A coordinator needs structured failure details to distinguish partial success, empty results and errors.",
                "Recover transient errors locally when appropriate; report attempts, partial results and remaining gaps.",
                "Return timeout, attempted query and partial sources rather than claiming the search found nothing."),
            StudyTopic("5.4 Large-codebase context",
                "Long explorations benefit from bounded tasks and persistent, source-linked findings.",
                "Delegate distinct investigations when appropriate and hand off exact evidence rather than assumptions.",
                "Record the controller, service and repository paths before starting a new focused investigation."),
            StudyTopic("5.5 Human review and confidence",
                "Model confidence is not a calibrated guarantee of correctness or authorization.",
                "Route high-impact or ambiguous decisions to people and evaluate confidence against real outcomes.",
                "Require a human to approve an exceptional refund and display the policy evidence and uncertainty."),
            StudyTopic("5.6 Provenance and uncertainty",
                "A synthesized answer should retain source references and make gaps or disagreement visible.",
                "Pass source IDs and locations through each stage and separate verified facts from inference.",
                "For each research finding include its document, location and date; flag unsupported conclusions."),
        )),
    ),
)

def _openai_topics(*indices: int) -> tuple[StudyTopic, ...]:
    return tuple(
        StudyTopic(
            OPENAI_MODULES[index].name,
            OPENAI_MODULES[index].purpose,
            f"{OPENAI_MODULES[index].usage} {OPENAI_MODULES[index].requirements}",
            OPENAI_MODULES[index].example,
        )
        for index in indices
    )


OPENAI_LEARNING = StudyTrack(
    "OpenAI developer learning (not a verified certification)",
    "Selected Python API topics; no official developer certification syllabus verified.",
    OPENAI_SOURCE,
    (
        StudyDomain("Clients and text generation", _openai_topics(0, 1, 7)),
        StudyDomain("Embeddings, files and retrieval", _openai_topics(2, 3, 4)),
        StudyDomain("Model discovery and safety", _openai_topics(5, 6)),
    ),
    is_certification=False,
)

TRACKS = (COPILOT, CLAUDE, OPENAI_LEARNING)
