#!/usr/bin/env python3
"""Portable wrapper for the AI and robotics manual runner."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if sys.version_info < (3, 12):
    print(
        f"Python 3.12+ is required; found {sys.version.split()[0]}. "
        "Use bash run.sh manual for project-local detection."
    )
    raise SystemExit(2)
sys.path.insert(0, str(ROOT / "src"))

from sdkaiintelligence.manual_runner import add_parser_arguments, run_manual


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    add_parser_arguments(parser)
    args = parser.parse_args()
    return run_manual(
        family_id=args.family,
        topic_key=args.topic,
        list_only=args.list,
        copy=args.copy,
        automatic_walkthrough=args.walkthrough,
        delay=args.delay,
    )


if __name__ == "__main__":
    raise SystemExit(main())
