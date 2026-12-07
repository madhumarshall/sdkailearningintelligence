"""Curated manual learning families over the academy's reviewed SDK guides."""

from __future__ import annotations

from dataclasses import dataclass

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
    )
    families = []
    for family_id, title, summary, tracks in specs:
        topics = (
            _rag_vector_topics()
            if family_id == "rag-vector-databases"
            else _wrapped_topics(family_id, tracks)
        )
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
