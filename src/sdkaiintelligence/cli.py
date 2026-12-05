"""Command-line entry point for package inspection and academy data."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
from dataclasses import asdict
from pathlib import Path
from textwrap import fill
from typing import Sequence

from sdkaiintelligence.certifications import TRACKS, StudyDomain, StudyTopic, StudyTrack
from sdkaiintelligence.docs.service import DocumentationService
from sdkaiintelligence.learning import (
    AcademyStore,
    LearningService,
    Lesson,
    SdkTrack,
    seed_builtin_catalog,
)
from sdkaiintelligence.latest import check_latest_release
from sdkaiintelligence.module_catalog import ModuleGuide, modules_for
from sdkaiintelligence.packages import (
    PackageInspectionError,
    PackageSymbol,
    inspect_package,
    render_package_report,
)
from sdkaiintelligence.packages.installed import discover_installed_packages
from sdkaiintelligence.sdk_guides import SdkTopic, groups_for, topics_for


class _ExitInteractive(Exception):
    pass


def _menu_input(prompt: str) -> str:
    choice = input(prompt).strip()
    if choice.lower() in {"q", "quit", "exit"}:
        raise _ExitInteractive
    return choice


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sdkaiintelligence")
    parser.add_argument(
        "--db",
        default=str(Path(".runtime") / "academy.sqlite3"),
        help="SQLite database path (default: .runtime/academy.sqlite3)",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("tracks", help="List registered SDK learning tracks")
    commands.add_parser("interactive", help="Open the interactive learning menu")

    inspect = commands.add_parser("inspect-package", help="Statically inspect a Python package")
    inspect.add_argument("path", type=Path)
    inspect.add_argument("--format", choices=("markdown", "json"), default="markdown")

    search = commands.add_parser("docs-search", help="Search saved official documentation")
    search.add_argument("sdk_id")
    search.add_argument("query")
    search.add_argument("--limit", type=int, default=5)

    refresh = commands.add_parser(
        "docs-refresh",
        help="Fetch a bounded batch of registered official documentation sources",
    )
    refresh.add_argument("sdk_id")
    refresh.add_argument("--limit", type=int, choices=range(1, 4), default=3)
    refresh.add_argument(
        "--source-id",
        action="append",
        dest="source_ids",
        help="Refresh only this registered source; may be supplied more than once",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "inspect-package":
        inspection = inspect_package(args.path)
        if args.format == "json":
            print(json.dumps(asdict(inspection), indent=2))
        else:
            print(render_package_report(inspection))
        return 0

    with AcademyStore(args.db) as store:
        seed_builtin_catalog(store)
        if args.command == "interactive":
            return _interactive(store)
        if args.command == "tracks":
            _print_tracks(store)
            return 0

        docs = DocumentationService(store)
        if args.command == "docs-search":
            for result in docs.search(args.sdk_id, args.query, limit=args.limit):
                print(f"[{result.source_id}] {result.source_url}")
                print(result.content)
                print()
            return 0

        docs.register_verified_track_sources(args.sdk_id)
        batch = docs.refresh_sdk(
            args.sdk_id,
            limit=args.limit,
            source_ids=tuple(args.source_ids) if args.source_ids else None,
        )
        for outcome in batch.outcomes:
            if outcome.not_modified:
                status = "not modified"
            elif outcome.changed:
                classification = outcome.change.classification if outcome.change else "changed"
                status = f"updated ({classification})"
            else:
                status = "unchanged"
            print(f"{outcome.source_id}: {status}")
        if batch.remaining_source_ids:
            print("Remaining sources: " + ", ".join(batch.remaining_source_ids))
    return 0


def _print_tracks(store: AcademyStore) -> None:
    for track in store.list_tracks():
        languages = ", ".join(track.languages)
        print(f"{track.sdk_id}\t{track.provider}\t{track.kind}\t{languages}")


def _print_lesson(lesson: Lesson) -> None:
    print(f"\n{lesson.title} [{lesson.sdk_id}/{lesson.lesson_id}]")
    for label, content in (
        ("Concept", lesson.concept),
        ("Architecture", lesson.architecture),
        ("Execution flow", lesson.execution_flow),
        ("Practical", lesson.practical),
        ("Expected output", lesson.expected_output),
    ):
        print(f"{label}: {content}")
    for label, items in (
        ("Common errors", lesson.common_errors),
        ("Assessment questions", lesson.assessment_questions),
        ("Sources", lesson.source_urls),
    ):
        print(f"{label}:")
        for item in items:
            print(f"  - {item}")
    print("Lesson remains in progress until its practical and assessment are validated.")


def _print_menu() -> None:
    print(
        "\n=== AI SDK Academy ===\n"
        "1. Choose an SDK and explore its topics\n"
        "2. View learning progress\n"
        "3. Find topics or search saved documentation\n"
        "c. Certification and developer learning (Copilot / Claude / OpenAI)\n"
        "u. Check latest release online, then browse guides\n"
        "h. Help\n"
        "0. Exit  |  q. Exit"
    )


def _print_symbols(symbols: tuple[PackageSymbol, ...]) -> None:
    if not symbols:
        print("No top-level classes or functions found by static analysis.")
    for symbol in symbols[:30]:
        print(f"- {symbol.kind}: {symbol.qualified_name}{symbol.signature or ''}")
        if symbol.docstring:
            print(f"  {symbol.docstring.splitlines()[0]}")
    if len(symbols) > 30:
        print(f"Showing 30 of {len(symbols)} symbols. Use inspect-package for the full report.")


def _show_installed_modules(track: SdkTrack) -> None:
    packages = discover_installed_packages(track.package_names)
    if not packages:
        print("No Python distribution is registered for this SDK.")
        return
    modules = []
    for package in packages:
        if package.version is None:
            print(f"{package.distribution}: not installed in the academy environment.")
        elif not package.metadata_available:
            print(f"{package.distribution} {package.version}: file metadata unavailable.")
        else:
            print(
                f"{package.distribution} {package.version}: "
                f"{len(package.modules)} recorded Python source modules."
            )
            modules.extend((package, module) for module in package.modules)
    if not modules:
        print("No installed Python source modules to explore. No packages were installed.")
        return

    page = 0
    page_size = 12
    while True:
        start = page * page_size
        visible = modules[start : start + page_size]
        print("\nInstalled Python modules (from package metadata):")
        for index, (_, module) in enumerate(visible, start=start + 1):
            print(f"{index}. {module.name}")
        options = ["0. Back", "q. Exit"]
        if page > 0:
            options.append("p. Previous")
        if start + page_size < len(modules):
            options.append("n. Next")
        print("  |  ".join(options))
        choice = _menu_input("Choose a module: ").lower()
        if choice == "0":
            return
        if choice == "n" and start + page_size < len(modules):
            page += 1
        elif choice == "p" and page > 0:
            page -= 1
        elif choice.isascii() and choice.isdigit() and start < int(choice) <= start + len(visible):
            package, module = modules[int(choice) - 1]
            try:
                inspection = inspect_package(
                    module.source_path,
                    package_name=module.name,
                    distribution_name=package.distribution,
                )
            except (PackageInspectionError, OSError) as error:
                print(f"Cannot inspect {module.name}: {error}")
                continue
            print(f"\n{module.name} ({package.distribution} {package.version})")
            print(f"Source: {module.source_path}")
            _print_symbols(inspection.modules[0].symbols)
        else:
            print("Choose a number shown above, or use the navigation options.")


def _show_source_modules() -> None:
    path = _menu_input("Python package folder or file path (Enter to cancel, q to exit): ")
    if not path:
        print("Source inspection cancelled.")
        return
    try:
        inspection = inspect_package(path)
    except (PackageInspectionError, OSError) as error:
        print(f"Cannot inspect source: {error}")
        return
    print("This path is user-provided; its SDK identity and version are not verified.")
    page = 0
    page_size = 12
    modules = inspection.modules
    while True:
        start = page * page_size
        visible = modules[start : start + page_size]
        print("\nPython source modules:")
        for index, module in enumerate(visible, start=start + 1):
            print(f"{index}. {module.name}")
        options = ["0. Back", "q. Exit"]
        if page > 0:
            options.append("p. Previous")
        if start + page_size < len(modules):
            options.append("n. Next")
        print("  |  ".join(options))
        choice = _menu_input("Choose a module: ").lower()
        if choice == "0":
            return
        if choice == "n" and start + page_size < len(modules):
            page += 1
        elif choice == "p" and page > 0:
            page -= 1
        elif choice.isascii() and choice.isdigit() and start < int(choice) <= start + len(visible):
            module = modules[int(choice) - 1]
            print(f"\n{module.name}\nSource: {inspection.source_root} / {module.source_file}")
            if module.docstring:
                print(fill(module.docstring, width=84))
            if module.imports:
                print(f"Imports: {', '.join(module.imports)}")
            _print_symbols(module.symbols)
        else:
            print("Choose a number shown above, or use the navigation options.")


def _show_topic_section(topic: SdkTopic, section: str) -> None:
    print(f"\n--- {topic.title} | {section} ---")
    if section == "Overview":
        print(fill(topic.description, width=84))
        if topic.scenario:
            print(f"\nExample scenario:\n{fill(topic.scenario, width=84)}")
        if not topic.integration:
            print("\nCoverage: overview only; detailed integration content is not yet available.")
    elif section == "How it works":
        print(fill(topic.architecture or "Detailed architecture is not yet available.", width=84))
    elif section == "Integration":
        details = topic.integration or topic.usage or "Integration steps are not yet available."
        for line in details.splitlines():
            print(fill(line, width=84, subsequent_indent="   "))
        print(f"\nKey APIs: {topic.api}")
    elif section == "Code example":
        if topic.example:
            print(f"Example language: {topic.example_language}")
        print(topic.example or "Code example: Not reviewed yet.")
        if topic.expected:
            print(f"\nExpected result:\n{fill(topic.expected, width=84)}")
        print("\nExamples are display only; the academy does not run them.")
    elif section == "Requirements and cautions":
        print(f"Before running:\n{fill(topic.requirements, width=84)}")
        if topic.cautions:
            print(f"\nIntegration cautions:\n{fill(topic.cautions, width=84)}")
    elif section == "Sources":
        print(f"Official source: {topic.source}")
        print(
            f"Documentation checked: {topic.checked_at}; not pinned to your installed "
            "SDK version. Examples have not been run against the provider."
        )


def _copy_example(example: str) -> None:
    if os.name == "nt":
        candidates = (("clip.exe",),)
    elif sys.platform == "darwin":
        candidates = (("pbcopy",),)
    else:
        candidates = (("wl-copy",), ("xclip", "-selection", "clipboard"),
                      ("xsel", "--clipboard", "--input"))
    command = next((candidate for candidate in candidates if shutil.which(candidate[0])), None)
    if command is None:
        print("Clipboard tool unavailable. Select and copy the example from the terminal.")
        return
    try:
        result = subprocess.run(
            command, input=example, text=True, capture_output=True, timeout=5, check=False
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        print(f"Could not copy to clipboard: {error}")
        return
    if result.returncode:
        print("Clipboard tool failed. Select and copy the example from the terminal.")
    else:
        print("Code copied to clipboard.")


def _explore_topic(topic: SdkTopic) -> None:
    sections = (
        "Overview", "How it works", "Integration", "Code example",
        "Requirements and cautions", "Sources",
    )
    _show_topic_section(topic, sections[0])
    while True:
        print(
            "\n1. Overview  |  2. How it works  |  3. Integration\n"
            "4. Code example  |  5. Requirements and cautions  |  6. Sources"
        )
        if topic.example:
            print("c. Copy code  |  0. Back to topics  |  q. Exit")
        else:
            print("0. Back to topics  |  q. Exit")
        choice = _menu_input("Choose a section: ").lower()
        if choice in {"", "0"}:
            return
        if choice == "c" and topic.example:
            _copy_example(topic.example)
        elif choice.isascii() and choice.isdigit() and 1 <= int(choice) <= len(sections):
            _show_topic_section(topic, sections[int(choice) - 1])
        else:
            print("Choose a section, 0 to go back, or q to exit.")


def _explore_group(name: str, topics: tuple[SdkTopic, ...]) -> None:
    while True:
        print(f"\n=== {name} ===")
        print("Choose a topic:")
        for index, topic in enumerate(topics, start=1):
            coverage = "integration guide" if topic.integration else "overview"
            print(f"{index}. {topic.title} [{coverage}]")
        print("0. Back to groups  |  q. Exit")
        choice = _menu_input("Your choice: ")
        if choice == "0":
            return
        if choice.isascii() and choice.isdigit() and 1 <= int(choice) <= len(topics):
            _explore_topic(topics[int(choice) - 1])
        else:
            print("Choose a number shown above.")


def _show_module_guide(module: ModuleGuide) -> None:
    while True:
        print(f"\n=== {module.name} [{module.kind}] ===")
        print(f"\nPurpose:\n{fill(module.purpose, width=84)}")
        print(f"\nHow to integrate:\n{fill(module.usage, width=84)}")
        print(f"\nExample:\n{module.example}")
        print(f"\nRequirements and safety:\n{fill(module.requirements, width=84)}")
        print(f"\nSource: {module.source}")
        print("Examples are displayed only and have not been run against the provider.")
        choice = _menu_input("c. Copy example  |  0. Back  |  q. Exit: ").lower()
        if choice in {"", "0"}:
            return
        if choice == "c":
            _copy_example(module.example)
        else:
            print("Choose c, 0, or q.")


def _browse_modules(track: SdkTrack) -> None:
    modules = modules_for(track.sdk_id)
    if not modules:
        print("\nReviewed module/package guides are not available for this SDK yet.")
        print("Use the existing source-inspection options to explore local Python source.")
        return
    while True:
        print(f"\n=== {track.display_name}: modules and API components ===")
        print("Selected, reviewed entry points only; not a complete module inventory.")
        for index, module in enumerate(modules, 1):
            print(f"{index}. {module.name} [{module.kind}] - {module.purpose}")
        print("0. Back  |  q. Exit")
        choice = _menu_input("Choose an entry: ")
        if choice == "0":
            return
        if choice.isascii() and choice.isdigit() and 1 <= int(choice) <= len(modules):
            _show_module_guide(modules[int(choice) - 1])
        else:
            print("Choose a number shown above.")


def _explore_sdk(track: SdkTrack) -> None:
    groups = groups_for(track.sdk_id)
    while True:
        print(f"\n=== {track.display_name} ===")
        print(f"Packages: {', '.join(track.package_names)}")
        print(f"m. Modules and API components ({len(modules_for(track.sdk_id))} reviewed)")
        if groups:
            print("Choose a group to browse its topics (no search needed):")
            for index, (name, topics) in enumerate(groups, start=1):
                count = len(topics)
                print(f"{index}. {name} ({count} topic{'s' if count != 1 else ''})")
        else:
            print("Reviewed topic guides are not available for this SDK yet.")
            print("No installation is needed to browse; choose another SDK for available guides.")
        modules_choice = len(groups) + 1
        source_choice = len(groups) + 2
        details_choice = len(groups) + 3
        print("\nAdvanced source inspection (not learning guides):")
        print(f"{modules_choice}. Explore installed Python modules")
        print(f"{source_choice}. Inspect a Python package folder or file")
        print(f"{details_choice}. SDK details and official sources")
        print("0. Back  |  q. Exit")
        choice = _menu_input("Your choice: ")
        if choice == "0":
            return
        if choice.lower() == "m":
            _browse_modules(track)
            continue
        if not choice.isascii() or not choice.isdigit():
            print("Choose a number shown above.")
            continue
        number = int(choice)
        if 1 <= number <= len(groups):
            name, topics = groups[number - 1]
            _explore_group(name, topics)
        elif number == modules_choice:
            _show_installed_modules(track)
        elif number == source_choice:
            _show_source_modules()
        elif number == details_choice:
            print(
                f"\n{track.display_name}\n"
                f"Provider: {track.provider}\n"
                f"Languages: {', '.join(track.languages)}\n"
                f"Packages: {', '.join(track.package_names)}"
            )
            print("Official sources:")
            for source in track.official_sources:
                print(f"- {source}")
        else:
            print("Choose a number shown above.")


def _choose_track(store: AcademyStore) -> SdkTrack | None:
    preferred = (
        "copilot-sdk",
        "openai-python",
        "openai-agents-python",
        "anthropic-python",
        "claude-agent-sdk-python",
        "mcp-python",
        "nvidia-nemo-agent-toolkit",
    )
    rank = {sdk_id: index for index, sdk_id in enumerate(preferred)}
    tracks = sorted(
        store.list_tracks(),
        key=lambda track: (rank.get(track.sdk_id, len(rank)), track.display_name.casefold()),
    )
    page_size = 8
    page = 0
    while True:
        start = page * page_size
        visible = tracks[start : start + page_size]
        print("\nChoose an SDK:")
        for index, track in enumerate(visible, start=start + 1):
            count = len(topics_for(track.sdk_id))
            coverage = f"{count} topic{'s' if count != 1 else ''}" if count else "no guides yet"
            print(f"{index}. {track.display_name} [{coverage}]")
        options = ["0. Back", "q. Exit"]
        if page > 0:
            options.append("p. Previous")
        if start + page_size < len(tracks):
            options.append("n. Next")
        print("  |  ".join(options))
        choice = _menu_input("Your choice: ").lower()
        if choice == "0":
            return None
        if choice == "n" and start + page_size < len(tracks):
            page += 1
        elif choice == "p" and page > 0:
            page -= 1
        elif choice.isascii() and choice.isdigit() and start < int(choice) <= start + len(visible):
            return tracks[int(choice) - 1]
        else:
            print("Choose a number shown above, or use the navigation options.")


def _show_progress(learning: LearningService, sdk_id: str) -> None:
    progress = learning.dashboard(sdk_id)
    print(
        f"\n{progress.display_name}\n"
        f"Completed lessons: {progress.completed_lessons}\n"
        f"Available lessons not started: {progress.pending_lessons}\n"
        f"Practicals pending: {progress.pending_practicals}"
    )
    if progress.current_lesson_id:
        lesson = learning.store.get_lesson(sdk_id, progress.current_lesson_id)
        if lesson is not None:
            print(f"Current lesson: {lesson.title}")
    elif progress.next_lesson_id:
        lesson = learning.store.get_lesson(sdk_id, progress.next_lesson_id)
        if lesson is not None:
            print(f"Next lesson: {lesson.title}")
    else:
        print("No lesson is currently available to start or resume.")


def _show_search(docs: DocumentationService, sdk_id: str, query: str) -> None:
    try:
        results = docs.search(sdk_id, query)
    except ValueError as error:
        print(f"Search error: {error}")
        return
    if not results:
        print("No matching saved documentation. Search is offline and may not be indexed yet.")
    for result in results:
        print(f"[{result.source_id}] {result.source_url}\n{result.content}")


def _guided_search(docs: DocumentationService, track: SdkTrack) -> None:
    topics = topics_for(track.sdk_id)
    groups = groups_for(track.sdk_id)
    if groups:
        print("\nAvailable topic groups:")
        for name, members in groups:
            count = len(members)
            print(f"  - {name} ({count} topic{'s' if count != 1 else ''})")
        print("Example searches: " + ", ".join(topic.title for topic in topics[:3]))
    else:
        print("No reviewed topics yet for this SDK.")
    print("Search covers reviewed topic guides and, separately, any saved documentation.")
    query = _menu_input("Search words, b to browse, 0 to go back, or q to exit: ")
    if not query or query == "0":
        return
    if query.casefold() == "b":
        _explore_sdk(track)
        return
    words = re.findall(r"\w+", query.casefold())
    matches = tuple(
        topic for topic in topics
        if words and all(
            any(term.startswith(word) for term in re.findall(
                r"\w+", " ".join((topic.title, topic.group, topic.description, topic.api,
                                    topic.usage, topic.architecture, topic.integration)).casefold()
            ))
            for word in words
        )
    )
    if matches:
        print("\nMatching reviewed topics:")
        for index, topic in enumerate(matches, start=1):
            group = next(name for name, members in groups if topic in members)
            print(f"{index}. {topic.title} [{group}]")
    else:
        print("No matching reviewed topics. Browse groups with option 1 instead.")
    print("\nSaved documentation results (separate from reviewed topics):")
    _show_search(docs, track.sdk_id, query)
    if not matches:
        return
    while True:
        choice = _menu_input("Choose a topic number, 0 to go back, or q to exit: ")
        if choice in {"", "0"}:
            return
        if choice.isascii() and choice.isdigit() and 1 <= int(choice) <= len(matches):
            _explore_topic(matches[int(choice) - 1])
        else:
            print("Choose a number shown above.")


def _show_latest(track: SdkTrack) -> None:
    print("\nChecking GitHub's latest published release; this uses the internet.")
    try:
        release = check_latest_release(track.sdk_id)
    except (OSError, ValueError, urllib.error.URLError) as error:
        print(f"Release check failed: {error}")
        return
    print(f"Latest GitHub release: {release.tag}")
    print(f"Published: {release.published_at}  |  Checked: {release.checked_at}")
    print(f"Release source: {release.source}")
    print("Release changes are not automatically analyzed. The following reviewed guides "
          "include explanations and examples, but are not verified for this release.")
    _explore_sdk(track)


def _show_study_topic(topic: StudyTopic, track: StudyTrack) -> None:
    while True:
        print(f"\n=== {topic.title} ===")
        for label, content in (
            ("Concept", topic.concept), ("How to use", topic.usage),
            ("Example", topic.example),
        ):
            formatted = content if label == "Example" and "\n" in content else fill(content, width=84)
            print(f"\n{label}:\n{formatted}")
        print(f"\nSource: {track.source}\n{track.outline_date}")
        if track.is_certification:
            print("Examples are original study scenarios, not official exam questions.")
        else:
            print("Examples are for learning, not an official certification syllabus.")
        choice = _menu_input("c. Copy example  |  0. Back  |  q. Exit: ").lower()
        if choice in {"", "0"}:
            return
        if choice == "c":
            _copy_example(topic.example)
        else:
            print("Choose c, 0, or q.")


def _study_domain(domain: StudyDomain, track: StudyTrack) -> None:
    while True:
        print(f"\n=== {domain.title} ===")
        for index, topic in enumerate(domain.topics, 1):
            print(f"{index}. {topic.title}")
        print("0. Back  |  q. Exit")
        choice = _menu_input("Choose a topic: ")
        if choice == "0":
            return
        if choice.isascii() and choice.isdigit() and 1 <= int(choice) <= len(domain.topics):
            _show_study_topic(domain.topics[int(choice) - 1], track)
        else:
            print("Choose a number shown above.")


def _study_track(track: StudyTrack) -> None:
    while True:
        print(f"\n=== {track.title} ===")
        print(track.outline_date)
        if track.is_certification:
            print("Study notes summarize objectives; they do not guarantee exam readiness.")
        else:
            print("This is not a verified certification. Examples may require credentials and incur costs.")
        for index, domain in enumerate(track.domains, 1):
            count = len(domain.topics)
            print(f"{index}. {domain.title} ({count} topic{'s' if count != 1 else ''})")
        print("0. Back  |  q. Exit")
        choice = _menu_input("Choose a domain: ")
        if choice == "0":
            return
        if choice.isascii() and choice.isdigit() and 1 <= int(choice) <= len(track.domains):
            _study_domain(track.domains[int(choice) - 1], track)
        else:
            print("Choose a number shown above.")


def _study_certifications() -> None:
    while True:
        print("\n=== Certification and developer learning tracks ===")
        for index, track in enumerate(TRACKS, 1):
            print(f"{index}. {track.title}")
        print("0. Back  |  q. Exit")
        choice = _menu_input("Choose a track: ")
        if choice == "0":
            return
        if choice.isascii() and choice.isdigit() and 1 <= int(choice) <= len(TRACKS):
            _study_track(TRACKS[int(choice) - 1])
        else:
            print("Choose a number shown above.")


def _start_or_resume(learning: LearningService, sdk_id: str) -> None:
    lesson = learning.resume_lesson(sdk_id)
    if lesson is None:
        print(f"No available verified lesson for {sdk_id}.")
        return
    if learning.store.lesson_status(sdk_id, lesson.lesson_id) != "in_progress":
        learning.start_lesson(sdk_id, lesson.lesson_id)
    _print_lesson(lesson)


def _interactive(store: AcademyStore) -> int:
    learning = LearningService(store)
    docs = DocumentationService(store)
    print("Welcome! Choose a number and press Enter. Browsing is offline; u checks online.")
    _print_menu()
    try:
        while True:
            line = input("academy> ").strip()
            parts = line.split(maxsplit=2)
            if not parts:
                continue
            command = parts[0].lower()
            if command in {"0", "q", "exit", "quit"} and len(parts) == 1:
                print("Goodbye.")
                return 0
            if command in {"5", "h", "help", "menu", "clear"} and len(parts) == 1:
                if command == "clear" and sys.stdout.isatty():
                    print("\033[2J\033[H", end="")
                print("Choose 1, select an SDK, then choose a group and topic.")
                print("Examples are displayed only; the academy does not run them.")
                _print_menu()
                continue
            if command == "c" and len(parts) == 1:
                _study_certifications()
                _print_menu()
                continue
            if command in {"1", "2", "3", "4", "tracks", "u"} and len(parts) == 1:
                track = _choose_track(store)
                if track is not None:
                    if command in {"1", "4", "tracks"}:
                        _explore_sdk(track)
                    elif command == "2":
                        _show_progress(learning, track.sdk_id)
                    elif command == "3":
                        _guided_search(docs, track)
                    elif command == "u":
                        _show_latest(track)
                _print_menu()
                continue
            if command not in {"learn", "resume", "progress", "search"}:
                print("Unknown command. Choose a menu number or type help.")
                continue
            if len(parts) < 2 or (command == "search" and len(parts) != 3) or (
                command != "search" and len(parts) != 2
            ):
                print("Invalid command arguments. Choose a menu number instead.")
                continue
            sdk_id = parts[1].lower()
            if store.get_track(sdk_id) is None:
                print(f"Unknown SDK track: {sdk_id}. Choose 1 to browse SDKs.")
                continue
            if command == "progress":
                _show_progress(learning, sdk_id)
            elif command == "search":
                _show_search(docs, sdk_id, parts[2])
            else:
                _start_or_resume(learning, sdk_id)
    except (_ExitInteractive, EOFError):
        print("\nGoodbye.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
