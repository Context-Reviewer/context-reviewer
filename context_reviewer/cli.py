import argparse
import sys
from pathlib import Path

from utils.manifest import build_run_manifest, write_manifest_json
from utils.version import VERSION


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="context-reviewer",
        description="Deterministic content analysis system",
    )

    parser.add_argument(
        "--version",
        action="store_true",
        help="Show application version and exit",
    )

    subparsers = parser.add_subparsers(dest="command")

    p_manifest = subparsers.add_parser(
        "manifest",
        help="Write a deterministic run manifest (hash ledger) for inputs and rules",
    )
    p_manifest.add_argument(
        "--mode",
        choices=["snapshot", "live"],
        default="snapshot",
        help="Execution mode recorded in manifest (does not perform execution)",
    )
    p_manifest.add_argument(
        "--input",
        action="append",
        default=[],
        help="File or directory to include in input hashing (repeatable). If omitted, no inputs are hashed.",
    )
    p_manifest.add_argument(
        "--rules-dir",
        default="analysis/rules",
        help="Rules directory to hash (default: analysis/rules)",
    )
    p_manifest.add_argument(
        "--out",
        default="output/run_manifest.json",
        help="Manifest output path (default: output/run_manifest.json)",
    )
    p_manifest.add_argument(
        "--created-at-utc",
        default=None,
        help="Override manifest created_at_utc (RFC3339-like, e.g. 2026-02-16T00:00:00Z). Intended for tests.",
    )

    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()

    if args.version and args.command is None:
        print(f"context-reviewer {VERSION}")
        sys.exit(0)

    if args.command == "manifest":
        repo_root = Path(".").resolve()

        inputs = [Path(p) for p in args.input] if args.input else []
        rules_dir = Path(args.rules_dir)
        out_path = Path(args.out)

        manifest = build_run_manifest(
            version=VERSION,
            mode=args.mode,
            repo_root=repo_root,
            inputs=inputs,
            rules_dir=rules_dir,
            created_at_utc=args.created_at_utc,
        )
        write_manifest_json(manifest, out_path)
        print(str(out_path.as_posix()))
        sys.exit(0)

    if args.version and args.command is not None:
        # Subcommand + --version is ambiguous. Enforce deterministic behavior:
        # show version and exit (no side effects).
        print(f"context-reviewer {VERSION}")
        sys.exit(0)

    # Preserve prior default behavior
    print("Context-Reviewer execution requires mode selection.")
