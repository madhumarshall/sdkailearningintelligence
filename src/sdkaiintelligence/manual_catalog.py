"""Curated manual learning families over the academy's reviewed SDK guides."""

from __future__ import annotations

from dataclasses import dataclass

from sdkaiintelligence.production_ai_guides import production_ai_guides
from sdkaiintelligence.sdk_guides import SdkTopic, topics_for


@dataclass(frozen=True)
class ManualFamily:
    family_id: str
    title: str
    summary: str
    source_tracks: tuple[str, ...]
    topics: tuple[tuple[str, SdkTopic], ...]


def _cli_topics() -> tuple[tuple[str, str, SdkTopic], ...]:
    checked = "2026-12-05"
    return (
        (
            "copilot",
            "copilot-cli",
            SdkTopic(
                "Copilot CLI authentication and use",
                "Use GitHub Copilot from a terminal after selecting a repository and authenticating through the official CLI flow.",
                "copilot, /login, session, permissions",
                '''# Start an interactive Copilot session in the intended repository
copilot

# Inside Copilot CLI, use the documented login command if needed:
/login''',
                "Install GitHub Copilot CLI for the user and authenticate through /login. "
                "Starting the CLI itself does not automatically grant access to files outside the selected working directory.",
                "https://docs.github.com/en/copilot/how-tos/copilot-cli/set-up-copilot-cli/install-copilot-cli",
                checked,
                group="CLI and terminal workflow",
                architecture="Terminal -> Copilot CLI -> authenticated Copilot service/runtime -> reviewed local/repository tools.",
                integration=(
                    "1. Install Copilot CLI per user.\n"
                    "2. Start it from the intended repository.\n"
                    "3. Authenticate with /login.\n"
                    "4. Review requested permissions and tool actions before approval."
                ),
                scenario="Repository analysis, code changes, test repair, and safe command assistance.",
                expected="A terminal session opens and prompts for login or begins an authenticated session.",
                cautions="The CLI may access repository files and run approved tools. Review destructive commands and never paste tokens into chat.",
                example_language="bash",
            ),
        ),
        (
            "openai-codex-chatgpt",
            "codex-cli",
            SdkTopic(
                "Codex CLI workflow",
                "Use Codex CLI as a repository coding agent with scoped working-directory access, approvals, and a persistent developer session.",
                "codex, codex exec, approvals, MCP",
                '''# Interactive repository session
codex

# One bounded non-interactive task
codex exec "Run the targeted tests for this module and report failures"''',
                "Install Codex CLI and authenticate using its documented flow. A coding-agent session can read files and run approved commands.",
                "https://developers.openai.com/codex/cli/",
                checked,
                group="CLI and coding agent",
                architecture="Terminal -> Codex CLI -> model/provider runtime -> approval-gated repository tools.",
                integration=(
                    "1. Start Codex inside the intended repository.\n"
                    "2. Give a bounded task and validation command.\n"
                    "3. Review file/command actions and diffs.\n"
                    "4. Keep credentials in the CLI/provider configuration, not the prompt."
                ),
                scenario="Targeted code edits, test runs, debugging, and codebase questions.",
                expected="Codex opens a coding session or executes one bounded task and returns its result.",
                cautions="Non-interactive modes still need scope and approval design. Do not expose secrets or allow unrelated filesystem/network access.",
                example_language="bash",
            ),
        ),
        (
            "openai-codex-chatgpt",
            "chatgpt-product-vs-api",
            SdkTopic(
                "ChatGPT product versus OpenAI API",
                "ChatGPT is the conversational product; the OpenAI API/SDK is application integration and Codex CLI is a developer coding agent.",
                "ChatGPT, OpenAI API, Responses API, Codex CLI",
                '''# ChatGPT is a product surface.
# API applications use an SDK:
from openai import OpenAI

client = OpenAI()
print("Client configured; no paid request sent.")''',
                "The product/session, API account, and Codex CLI may share authentication or organization policies but are separate integration surfaces.",
                "https://platform.openai.com/docs/",
                checked,
                group="Product and API boundaries",
                architecture="User choice -> ChatGPT product, OpenAI API client, or Codex CLI -> different policy, session, billing, and data paths.",
                integration=(
                    "1. Decide whether the task is product use, application API integration, or repository coding assistance.\n"
                    "2. Select the matching authentication and data policy.\n"
                    "3. Keep API keys and files outside source control."
                ),
                scenario="Choosing whether to chat, build an API-backed feature, or edit a repository.",
                expected="The boundary is clear before implementation; no accidental API request is made.",
                cautions="A ChatGPT conversation is not an interchangeable SDK client. Account, privacy, retention, model, and billing behavior differ.",
                example_language="python",
            ),
        ),
        (
            "anthropic-claude",
            "claude-code",
            SdkTopic(
                "Claude Code workflow",
                "Use Claude Code as a terminal coding agent with project instructions, scoped tools, and reviewed changes.",
                "claude, project instructions, tools, MCP, approvals",
                '''# Start Claude Code in the intended repository
claude

# Give one bounded coding task and request a test command
# "Review src/auth.py and add only the targeted validation test."''',
                "Install Claude Code and complete its official login flow. Repository access and external tools depend on configuration and approval.",
                "https://docs.anthropic.com/en/docs/claude-code/overview",
                checked,
                group="CLI and coding agent",
                architecture="Terminal -> Claude Code -> Claude runtime -> approval-gated repository and MCP tools.",
                integration=(
                    "1. Open the intended repository.\n"
                    "2. Keep project instructions concise and non-secret.\n"
                    "3. Request one bounded task and verification.\n"
                    "4. Review file changes, commands, and tool permissions."
                ),
                scenario="Codebase analysis, implementation, tests, documentation, and approved MCP workflows.",
                expected="Claude Code opens a coding session or continues an existing local project session.",
                cautions="Review file and shell permissions. Do not put credentials in prompts, CLAUDE.md, or logs.",
                example_language="bash",
            ),
        ),
    )


def _wrapped_topics(
    family_id: str,
    source_tracks: tuple[str, ...],
) -> list[tuple[str, SdkTopic]]:
    return [
        (f"{sdk_id}:{index}", topic)
        for sdk_id in source_tracks
        for index, topic in enumerate(topics_for(sdk_id), 1)
    ]


def _rag_vector_topics() -> list[tuple[str, SdkTopic]]:
    provider_tracks = ("openai-python", "anthropic-python")
    vector_tracks = ("chroma", "faiss", "qdrant", "pgvector")
    topics: list[tuple[str, SdkTopic]] = []
    for sdk_id in provider_tracks:
        for index, topic in enumerate(topics_for(sdk_id), 1):
            if "rag" in topic.group.casefold() or "vector" in topic.group.casefold():
                topics.append((f"{sdk_id}:{index}", topic))
    for sdk_id in vector_tracks:
        for index, topic in enumerate(topics_for(sdk_id), 1):
            topics.append((f"{sdk_id}:{index}", topic))
    return topics


def _agentic_concepts() -> list[tuple[str, SdkTopic]]:
    checked = "2026-12-05"
    source = "https://modelcontextprotocol.io/specification/"
    topics = [
        SdkTopic(
            "Agent, agentic AI, and autonomous agent",
            "An agent is a program that can pursue a goal through model reasoning and tools. "
            "Agentic AI is the broader design pattern of goal-directed tool use and feedback. "
            "An autonomous agent operates across multiple decisions with bounded human involvement.",
            "goal, policy, model, tools, memory/state, feedback, termination",
            '''goal = "Answer with approved repository data"
policy = {"max_steps": 4, "human_approval_for_writes": True}
tools = {"search_repo": lambda query: ["bounded result"]}
memory = []
print(goal, policy, sorted(tools), memory)''',
            "No SDK or provider request is needed. This creates the four core parts of an agent boundary.",
            source,
            checked,
            group="Industry terminology",
            architecture="Goal + policy -> reasoning model -> selected tool -> result/observation -> next bounded decision.",
            integration="Separate a single model call, a tool-using agent, and an autonomous long-running workflow. "
                        "Apply permissions and termination to every level.",
            scenario="Choosing the right level of autonomy for a coding, support, research, or robotics task.",
            expected="A safe agent design names its goal, tools, memory, policy, limits, and stop conditions.",
            cautions="Autonomous does not mean unrestricted. Cap steps, tool scope, cost, data access, and write permissions.",
            example_language="python",
        ),
        SdkTopic(
            "Autonomy levels and human approval",
            "Autonomy is a spectrum: answer-only, suggested action, approved single action, bounded multi-step agent, and long-running autonomous workflow.",
            "approval mode, action class, risk level, stop conditions",
            '''ACTION_POLICY = {
    "read": "allow",
    "edit_local": "review",
    "send_message": "human_approval",
    "physical_action": "human_approval",
}
print(ACTION_POLICY)''',
            "The policy distinguishes read, reversible, communication, and physical/financial actions.",
            source,
            checked,
            group="Industry terminology",
            architecture="Proposed action -> deterministic policy -> approve/deny/defer -> execution -> audit.",
            integration="Classify actions before exposing tools. Keep approval outside the model prompt as an enforceable policy.",
            scenario="Safer coding agents, customer support workflows, and robotics control gates.",
            expected="High-impact actions cannot execute solely because a model requested them.",
            cautions="A prompt is not authorization. Payment, account access, destructive writes, messages, and physical actions require explicit policy.",
            example_language="python",
        ),
        SdkTopic(
            "Agent loop and termination",
            "A typical loop observes state, asks the model, validates a tool request, executes it, adds the result, and stops at success or a limit.",
            "observe, reason, act, observe, terminate",
            '''def agent_loop(max_steps=4):
    observation = {"task": "read", "done": False}
    for step in range(max_steps):
        print("step", step, "observation", observation)
        if observation["done"]:
            return "completed"
        observation = {"task": "read", "done": step == 1}
    return "limit_reached"

print(agent_loop())''',
            "No provider call is made; the function demonstrates bounded feedback and termination.",
            source,
            checked,
            group="Agent loop and autonomy",
            architecture="State -> model proposal -> validation -> tool/result -> state update -> stop or next bounded step.",
            integration="Define max steps, token/time budget, idempotency, tool allowlists, and success-shaped termination.",
            scenario="Repository tasks, research agents, support automation, and multi-step workflow assistants.",
            expected="The loop completes or returns limit_reached; it never runs forever.",
            cautions="A tool call is not guaranteed progress. Detect duplicate actions, cycles, and invalid success claims.",
            example_language="python",
        ),
        SdkTopic(
            "Memory, state, and context",
            "Agents need current task state, bounded conversation history, durable memory, and/or external retrieval; these are not the same thing.",
            "working memory, session state, durable memory, RAG",
            '''working = {"current_task": "audit config"}
session = [{"role": "user", "content": "Review DEV only"}]
durable = {"user_preference": "concise"}
retrieved = [{"source": "policy", "text": "Write access requires approval"}]
print(working, session, durable, retrieved)''',
            "Prints four different state categories without sending data anywhere.",
            source,
            checked,
            group="Memory and planning",
            architecture="Task state + session context + approved durable memory + retrieved evidence -> bounded model prompt.",
            integration="Keep volatile task state separate from durable memory. Require consent and retention policy for persistent memory.",
            scenario="Multi-turn coding assistants, support agents, long workflows, and RAG applications.",
            expected="The application can explain what is remembered, for whom, for how long, and from which source.",
            cautions="Do not persist secrets or customer data as memory. Retrieve facts for current authorization rather than trusting stale memory.",
            example_language="python",
        ),
        SdkTopic(
            "Planning and replanning",
            "Planning decomposes a goal into steps; replanning changes the remaining plan after real tool results, failures, or new evidence.",
            "plan, current step, observation, replan",
            '''plan = ["discover", "validate", "edit", "test"]
completed = []
observation = {"test_failed": False}
for step in plan:
    completed.append(step)
    if step == "test" and observation["test_failed"]:
        completed.append("replan")
print(completed)''',
            "Creates a deterministic plan and shows where a replan step can be inserted.",
            source,
            checked,
            group="Memory and planning",
            architecture="Goal -> proposed plan -> execute one bounded step -> observe result -> revise only remaining work.",
            integration="Store plans separately from tool results. Validate dependencies and do not let a plan approve its own risky action.",
            scenario="Coding tasks, investigations, data workflows, and operational runbooks.",
            expected="The agent can explain why the plan changed and what remains.",
            cautions="A fluent plan can be wrong. Revalidate assumptions against code, tools, and current state.",
            example_language="python",
        ),
        SdkTopic(
            "Tool calling, schemas, and permissions",
            "Tools are typed application capabilities that a model may request; deterministic code validates and executes them.",
            "JSON schema, tool allowlist, validator, permission policy",
            '''def search_repo(query: str) -> list[str]:
    if not 1 <= len(query) <= 120:
        raise ValueError("invalid query")
    return [f"result for {query}"]

tool_schema = {
    "name": "search_repo",
    "parameters": {"query": "string"},
    "permission": "read",
}
print(tool_schema, search_repo("deployment"))''',
            "Defines a read-only tool schema and a validated deterministic handler.",
            source,
            checked,
            group="Tools and approvals",
            architecture="Model tool request -> schema validation -> permission gate -> handler -> bounded result -> model continuation.",
            integration="Use narrow schemas, strict validation, allowlists, and separate read from write/action tools.",
            scenario="Repository search, database read, ticket lookup, MCP tools, and approved system actions.",
            expected="Invalid arguments and disallowed actions are rejected before any side effect.",
            cautions="Tool description is not authorization. Never execute arbitrary code or shell text returned by a model.",
            example_language="python",
        ),
        SdkTopic(
            "Multi-agent roles and handoffs",
            "Multiple agents divide specialized work, while a router/orchestrator controls state, ownership, and handoff conditions.",
            "router, specialist, handoff, shared state",
            '''agents = {
    "router": {"can": ["classify"]},
    "database": {"can": ["read_database"]},
    "writer": {"can": ["draft"]},
}
request = "Investigate this order"
next_agent = "database" if "order" in request else "writer"
print("handoff to", next_agent, agents[next_agent])''',
            "Selects a specialist with a simple deterministic handoff rule.",
            source,
            checked,
            group="Multi-agent systems",
            architecture="Router/orchestrator -> specialist context -> result -> shared bounded state -> final response/next handoff.",
            integration="Define ownership, handoff schema, shared-state scope, and stop conditions; avoid recursive or cyclic routing.",
            scenario="Triage plus specialists, research/reviewer pairs, and A2A service delegation.",
            expected="Every handoff has a reason, owner, bounded context, and return path.",
            cautions="More agents do not automatically mean better quality. They increase cost, coordination, and security surface.",
            example_language="python",
        ),
        SdkTopic(
            "Agent evaluation and observability",
            "Evaluate task success, tool correctness, safety, cost, latency, and termination using traces and deterministic checks.",
            "trace, evaluation rubric, task success, safety violation, token/cost",
            '''trace = {
    "task_success": True,
    "tool_failures": 0,
    "policy_violations": 0,
    "steps": 3,
    "latency_ms": 420,
}
release_gate = trace["task_success"] and trace["policy_violations"] == 0
print("release", release_gate, trace)''',
            "Applies a deterministic release gate to a small agent trace.",
            source,
            checked,
            group="Safety and evaluation",
            architecture="Run -> trace events -> deterministic assertions + quality review -> release/rollback decision.",
            integration="Record model/tool versions, task outcome, action approvals, cost, and failures without logging secrets or raw sensitive prompts.",
            scenario="Production agent release gates, regression tests, incident analysis, and provider migration.",
            expected="A release decision is based on measurable task and safety evidence.",
            cautions="Fluent output is not proof of correct tool behavior. Test safety and task completion separately.",
            example_language="python",
        ),
    ]
    existing_tracks = (
        "copilot-sdk",
        "openai-agents-python",
        "anthropic-python",
        "claude-agent-sdk-python",
        "mcp-python",
        "nvidia-nemo-agent-toolkit",
        "langgraph-python",
        "langchain-python",
    )
    selected: list[tuple[str, SdkTopic]] = [
        (f"agentic:{index}", topic) for index, topic in enumerate(topics, 1)
    ]
    for sdk_id in existing_tracks:
        for index, topic in enumerate(topics_for(sdk_id), 1):
            text = " ".join((topic.title, topic.group, topic.description)).casefold()
            if any(term in text for term in (
                "agent", "autonom", "tool", "handoff", "permission", "a2a",
                "graph", "memory", "session",
            )):
                selected.append((f"{sdk_id}:{index}", topic))
    return selected


def manual_families() -> tuple[ManualFamily, ...]:
    additions = _cli_topics()
    specs = (
        (
            "copilot",
            "GitHub Copilot and Copilot CLI",
            "Copilot SDK sessions, tool calls, MCP, streaming, repository workflows, and CLI usage.",
            ("copilot-sdk",),
        ),
        (
            "openai-codex-chatgpt",
            "OpenAI ChatGPT, Codex, and Agents",
            "Responses/embeddings, Codex CLI, ChatGPT product boundaries, and OpenAI agent workflows.",
            ("openai-python", "openai-agents-python"),
        ),
        (
            "anthropic-claude",
            "Anthropic Claude and Claude Code",
            "Messages, streaming, tools, Claude Agent SDK, Claude Code, and safety boundaries.",
            ("anthropic-python", "claude-agent-sdk-python"),
        ),
        (
            "nvidia-robotics",
            "NVIDIA Robotics and Simulation",
            "Isaac Sim, Isaac ROS 2, cuVSLAM, Isaac Lab, Jetson deployment, and sim-to-real safety.",
            ("nvidia-robotics",),
        ),
        (
            "shared-agent-engineering",
            "Shared MCP and Agent Engineering",
            "MCP tools/resources/transports, NVIDIA NeMo agent tooling, permissions, structured workflows, and safe agent integration.",
            ("mcp-python", "nvidia-nemo-agent-toolkit"),
        ),
        (
            "rag-vector-databases",
            "RAG and Vector Databases",
            "Embeddings, chunking, retrieval, OpenAI/Claude RAG, Chroma, FAISS, Qdrant, and pgvector.",
            (
                "openai-python",
                "anthropic-python",
                "chroma",
                "faiss",
                "qdrant",
                "pgvector",
            ),
        ),
        (
            "agentic-ai-autonomous-agents",
            "Agentic AI and Autonomous Agents",
            "Industry terminology, autonomy levels, agent loops, planning, memory, tool permissions, multi-agent handoffs, safety, and evaluation.",
            (
                "copilot-sdk",
                "openai-agents-python",
                "anthropic-python",
                "claude-agent-sdk-python",
                "mcp-python",
                "nvidia-nemo-agent-toolkit",
                "langgraph-python",
                "langchain-python",
            ),
        ),
        (
            "production-ai-engineering",
            "Production AI Engineering and Career Path",
            "AI-engineer foundations, evaluation, security, RAG operations, model adaptation, serving, LLMOps, deployment, UX, and portfolio projects.",
            (),
        ),
    )
    families = []
    for family_id, title, summary, tracks in specs:
        if family_id == "rag-vector-databases":
            topics = _rag_vector_topics()
        elif family_id == "agentic-ai-autonomous-agents":
            topics = _agentic_concepts()
        elif family_id == "production-ai-engineering":
            topics = [
                (f"production-ai:{index}", topic)
                for index, topic in enumerate(production_ai_guides(SdkTopic), 1)
            ]
        else:
            topics = _wrapped_topics(family_id, tracks)
        for addition_family, addition_key, topic in additions:
            if addition_family == family_id:
                topics.append((addition_key, topic))
        families.append(ManualFamily(
            family_id=family_id,
            title=title,
            summary=summary,
            source_tracks=tracks,
            topics=tuple(topics),
        ))
    return tuple(families)


def manual_family_map() -> dict[str, ManualFamily]:
    return {family.family_id: family for family in manual_families()}
