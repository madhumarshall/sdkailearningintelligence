"""Manual grouped navigator for Copilot, OpenAI, Claude, and NVIDIA robotics."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Sequence

from sdkaiintelligence.manual_catalog import ManualFamily, manual_families
from sdkaiintelligence.sdk_guides import SdkTopic

BACK = "__back__"
EXIT = "__exit__"


def copy_code(source: str) -> tuple[bool, str]:
    if os.name == "nt" and shutil.which("powershell.exe"):
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", "$input | Set-Clipboard"],
            input=source, text=True, capture_output=True, check=False,
        )
        if result.returncode == 0:
            return True, "Windows clipboard"
    for executable, arguments in (
        (shutil.which("pbcopy"), []),
        (shutil.which("wl-copy"), []),
        (shutil.which("xclip"), ["-selection", "clipboard"]),
        (shutil.which("xsel"), ["--clipboard", "--input"]),
    ):
        if executable:
            result = subprocess.run(
                [executable, *arguments],
                input=source, text=True, capture_output=True, check=False,
            )
            if result.returncode == 0:
                return True, executable
    return False, "No clipboard utility is available. Select/copy the code from the terminal."


def menu(title: str, choices: list[tuple[str, object]], *, back: bool = True) -> object:
    print(f"\n=== {title} ===")
    for index, (label, _) in enumerate(choices, 1):
        print(f"{index}. {label}")
    if back:
        print("0. Back  |  q. Exit")
    else:
        print("0. Exit  |  q. Exit")
    while True:
        try:
            selected = input("Select: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            return EXIT
        if selected in {"q", "quit", "exit", "0"}:
            return EXIT if selected != "0" or not back else BACK
        if selected.isdigit() and 1 <= int(selected) <= len(choices):
            return choices[int(selected) - 1][1]
        print("Choose a number shown above, 0, or q.")


def print_topic(topic: SdkTopic) -> None:
    print(f"\n=== {topic.title} ===")
    for label, content in (
        ("What it is", topic.description),
        ("How it works", topic.architecture),
        ("How to use", topic.integration or topic.usage),
        ("When to use it", topic.scenario),
        ("Expected result", topic.expected),
        ("Requirements", topic.requirements),
        ("Safety and cautions", topic.cautions),
    ):
        if content:
            print(f"\n{label}:\n{content}")
    print(f"\nExample ({topic.example_language}):\n{topic.example or 'No reviewed example.'}")
    print(f"\nOfficial source: {topic.source} (checked {topic.checked_at})")
    print("\nThe manual runner displays and explains code only; it does not execute provider or robotics calls.")


def step_explanation(line: str) -> str:
    lowered = line.casefold().strip()
    if lowered.startswith(("from ", "import ")):
        return "Load the SDK or standard module; this may fail if the package is not installed."
    if "open(" in lowered or "read_text" in lowered:
        return "Read local data; review the path and allowed scope first."
    if "create_session" in lowered or "session" in lowered:
        return "Build the agent session/configuration and review permissions before sending work."
    if ".create(" in lowered or "responses." in lowered or "messages." in lowered:
        return "This is a provider request boundary; running it sends data and may incur cost."
    if "tool" in lowered and ("def " in lowered or "@" in lowered):
        return "Define an application-controlled tool and explicit parameter contract."
    if "world.step" in lowered or "simulation" in lowered:
        return "Advance or configure simulation state; no physical robot command is produced by this line."
    if "launch" in lowered or "node(" in lowered:
        return "Prepare or launch a ROS 2 process graph; verify topics, frames, and QoS before running."
    if "print(" in lowered:
        return "Display local data for observation."
    if not lowered or lowered.startswith(("#", "//")):
        return "Comment or visual separator."
    return "Execute this local configuration/data step; inspect values and policy before any external call."


def walkthrough(topic: SdkTopic, *, automatic: bool = False, delay: float = 0.6) -> None:
    print(f"\n=== Safe step-by-step walkthrough: {topic.title} ===")
    integration_steps = [
        line.strip() for line in topic.integration.splitlines() if line.strip()
    ]
    if integration_steps:
        print("\nIntegration flow:")
        for number, step in enumerate(integration_steps, 1):
            print(f"{number}. {step}")
    lines = (topic.example or "").splitlines()
    if not lines:
        print("No reviewed snippet is available.")
        return
    print("\nCode walkthrough (display only; no provider, ROS, Jetson, or robot call is executed):")
    auto = automatic
    for number, line in enumerate(lines, 1):
        print(f"\n[{number}/{len(lines)}] {line}")
        print("Why this line: " + step_explanation(line))
        if not auto:
            try:
                choice = input("Enter=next  a=auto  0=stop: ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                return
            if choice == "0":
                return
            if choice == "a":
                auto = True
        elif delay:
            time.sleep(delay)
    print(f"\nExpected result: {topic.expected or 'Review the provider/application result for this snippet.'}")


def family_groups(family: ManualFamily) -> list[tuple[str, list[tuple[str, SdkTopic]]]]:
    grouped: dict[str, list[tuple[str, SdkTopic]]] = {}
    for key, topic in family.topics:
        grouped.setdefault(topic.group, []).append((key, topic))
    return list(grouped.items())


def show_topic(topic: SdkTopic) -> object:
    while True:
        print_topic(topic)
        prompt = (
            "\nc. Copy snippet  |  w. Safe walkthrough  |  0. Back  |  q. Exit: "
            if topic.example
            else "\n0. Back  |  q. Exit: "
        )
        try:
            choice = input(prompt).strip().lower()
        except (EOFError, KeyboardInterrupt):
            return EXIT
        if choice in {"", "0"}:
            return BACK
        if choice in {"q", "quit", "exit"}:
            return EXIT
        if choice == "c" and topic.example:
            copied, target = copy_code(topic.example)
            print(f"Copied to {target}." if copied else target)
        elif choice == "w" and topic.example:
            walkthrough(topic)
        else:
            print("Choose an option shown above.")


def show_group(group: str, topics: list[tuple[str, SdkTopic]]) -> object:
    while True:
        selected = menu(
            group,
            [(topic.title, topic) for _, topic in topics],
        )
        if selected == BACK or selected == EXIT:
            return selected
        result = show_topic(selected)
        if result == EXIT:
            return EXIT


def show_family(family: ManualFamily) -> object:
    groups = family_groups(family)
    while True:
        selected = menu(
            family.title,
            [
                (f"{name} ({len(topics)})", (name, topics))
                for name, topics in groups
            ],
        )
        if selected == BACK or selected == EXIT:
            return selected
        name, topics = selected
        result = show_group(name, topics)
        if result == EXIT:
            return EXIT


def run_manual(
    *,
    family_id: str | None = None,
    topic_key: str | None = None,
    list_only: bool = False,
    copy: bool = False,
    automatic_walkthrough: bool = False,
    delay: float = 0.6,
) -> int:
    families = manual_families()
    family_map = {family.family_id: family for family in families}
    if list_only:
        if family_id and family_id not in family_map:
            print(f"Unknown family: {family_id}", file=sys.stderr)
            return 2
        visible = [family_map[family_id]] if family_id else families
        for family in visible:
            print(f"\n[{family.family_id}] {family.title} - {len(family.topics)} topics")
            for key, topic in family.topics:
                print(f"  {key:<55} {topic.title} [{topic.group}]")
        return 0
    if family_id:
        family = family_map.get(family_id)
        if not family:
            print(f"Unknown family: {family_id}", file=sys.stderr)
            return 2
        if topic_key:
            matches = [(key, topic) for key, topic in family.topics if key == topic_key]
            if not matches:
                print(f"Unknown topic key: {topic_key}", file=sys.stderr)
                return 2
            topic = matches[0][1]
            print_topic(topic)
            if copy and topic.example:
                copied, target = copy_code(topic.example)
                print(f"Copied to {target}." if copied else target)
                return 0 if copied else 1
            if automatic_walkthrough and topic.example:
                walkthrough(topic, automatic=True, delay=delay)
            return 0
        if show_family(family) == EXIT:
            return 0
        return 0

    while True:
        selected = menu(
            "AI and Robotics Manual Runner",
            [
                (f"{family.title} ({len(family.topics)} topics)\n   {family.summary}", family)
                for family in families
            ],
            back=False,
        )
        if selected == EXIT:
            return 0
        if show_family(selected) == EXIT:
            return 0


def add_parser_arguments(parser: object) -> None:
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--family")
    parser.add_argument("--topic")
    parser.add_argument("--copy", action="store_true")
    parser.add_argument("--walkthrough", action="store_true")
    parser.add_argument("--delay", type=float, default=0.6)
