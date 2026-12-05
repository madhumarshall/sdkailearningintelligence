"""Command-line entry point for package inspection and academy data."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path
from typing import Sequence

from sdkaiintelligence.docs.service import DocumentationService
from sdkaiintelligence.learning import AcademyStore, LearningService, Lesson, seed_builtin_catalog
from sdkaiintelligence.packages import inspect_package, render_package_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sdkaiintelligence")
    parser.add_argument(
        "--db",
        default=str(Path(".runtime") / "academy.sqlite3"),
        help="SQLite database path (default: .runtime/academy.sqlite3)",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("tracks", help="List registered SDK learning tracks")
    commands.add_parser("interactive", help="Open the offline interactive learning menu")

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


def _interactive(store: AcademyStore) -> int:
    learning = LearningService(store)
    docs = DocumentationService(store)
    print(
        "Offline SDK Academy. Type help to see what you can do.\n"
        "Start with: tracks\n"
        "Then try:   learn openai-python"
    )
    while True:
        try:
            line = input("academy> ").strip()
        except EOFError:
            print()
            return 0
        parts = line.split(maxsplit=2)
        if not parts:
            continue
        command = parts[0].lower()
        if command in {"exit", "quit"} and len(parts) == 1:
            return 0
        if command == "help" and len(parts) == 1:
            print(
                "tracks                         List available SDK identifiers\n"
                "learn openai-python            Start or resume a verified lesson\n"
                "resume openai-python           Resume the current lesson\n"
                "progress openai-python         Show learning progress\n"
                "search openai-python responses Search saved documentation (offline)\n"
                "help                           Show this guide\n"
                "exit                           Close the academy\n"
                "Replace openai-python with an identifier from tracks."
            )
            continue
        if command == "tracks" and len(parts) == 1:
            _print_tracks(store)
            continue
        if command not in {"learn", "resume", "progress", "search"}:
            print("Unknown command. Type help for available commands.")
            continue
        if len(parts) < 2 or (command == "search" and len(parts) != 3) or (
            command != "search" and len(parts) != 2
        ):
            print("Invalid command arguments. Type help for usage.")
            continue
        sdk_id = parts[1].lower()
        if store.get_track(sdk_id) is None:
            print(f"Unknown SDK track: {sdk_id}. Type tracks for exact identifiers.")
            continue
        if command == "progress":
            progress = learning.dashboard(sdk_id)
            print(
                f"{progress.display_name}: {progress.completed_lessons} completed, "
                f"{progress.pending_lessons} pending, "
                f"{progress.pending_practicals} practicals pending. "
                f"Current: {progress.current_lesson_id or 'none'}; "
                f"next: {progress.next_lesson_id or 'none'}."
            )
        elif command == "search":
            try:
                results = docs.search(sdk_id, parts[2])
            except ValueError as error:
                print(f"Search error: {error}")
                continue
            if not results:
                print("No matching saved documentation.")
            for result in results:
                print(f"[{result.source_id}] {result.source_url}\n{result.content}")
        else:
            lesson = learning.resume_lesson(sdk_id)
            if lesson is None:
                print(f"No available verified lesson for {sdk_id}.")
                continue
            if store.lesson_status(sdk_id, lesson.lesson_id) != "in_progress":
                learning.start_lesson(sdk_id, lesson.lesson_id)
            _print_lesson(lesson)


if __name__ == "__main__":
    raise SystemExit(main())
