import argparse
import sys

from utils.version import VERSION


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="context-reviewer",
        description="Deterministic content analysis system",
    )
    parser.add_argument(
        "--version",
        action="store_true",
        help="Show application version and exit",
    )

    args = parser.parse_args()

    if args.version:
        print(f"context-reviewer {VERSION}")
        sys.exit(0)

    print("Context-Reviewer execution requires mode selection.")
