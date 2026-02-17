from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


@dataclass(frozen=True)
class HashedFile:
    path: str
    size_bytes: int
    sha256: str


def _sha256_bytes(data: bytes) -> str:
    h = hashlib.sha256()
    h.update(data)
    return h.hexdigest()


def sha256_file(path: Path) -> Tuple[int, str]:
    """
    Compute SHA-256 for a file in a deterministic, streaming way.
    Returns: (size_bytes, sha256_hex)
    """
    h = hashlib.sha256()
    size = 0
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            size += len(chunk)
            h.update(chunk)
    return size, h.hexdigest()


def collect_files(paths: List[Path]) -> List[Path]:
    """
    Expand a list of file/dir paths into a deterministic, sorted list of files.
    - Directories are traversed recursively
    - Only regular files are included
    - Sorting is by POSIX-like string path for stability
    """
    files: List[Path] = []
    for p in paths:
        if p.is_dir():
            for child in p.rglob("*"):
                if child.is_file():
                    files.append(child)
        elif p.is_file():
            files.append(p)

    # Deterministic ordering
    files_sorted = sorted({f.resolve() for f in files}, key=lambda x: x.as_posix())
    return files_sorted


def hash_files(files: List[Path], *, base_dir: Path) -> List[HashedFile]:
    """
    Hash a list of files and return stable records with paths relative to base_dir.
    """
    records: List[HashedFile] = []
    base_dir_resolved = base_dir.resolve()

    for f in sorted(files, key=lambda x: x.as_posix()):
        size, digest = sha256_file(f)
        try:
            rel = f.resolve().relative_to(base_dir_resolved).as_posix()
        except ValueError:
            # If file is outside base_dir, fall back to absolute POSIX path deterministically
            rel = f.resolve().as_posix()

        records.append(HashedFile(path=rel, size_bytes=size, sha256=digest))

    return records


def hash_rules_dir(rules_dir: Path, *, base_dir: Path) -> Dict[str, Any]:
    """
    Hash all *.json rules under rules_dir (non-recursive) deterministically.
    Returns:
      {
        "rules_dir": "...",
        "files": [...],
        "ruleset_sha256": "..."
      }
    """
    if not rules_dir.exists():
        files: List[Path] = []
    else:
        files = sorted([p for p in rules_dir.glob("*.json") if p.is_file()], key=lambda x: x.as_posix())

    hashed = hash_files(files, base_dir=base_dir)

    # Stable ruleset hash: sha256 over concatenation of "path\0sha\0" in order
    parts = []
    for hf in hashed:
        parts.append(hf.path)
        parts.append("\0")
        parts.append(hf.sha256)
        parts.append("\0")
    ruleset_sha = _sha256_bytes("".join(parts).encode("utf-8"))

    return {
        "rules_dir": str(rules_dir.as_posix()),
        "files": [hf.__dict__ for hf in hashed],
        "ruleset_sha256": ruleset_sha,
    }


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def build_run_manifest(
    *,
    version: str,
    mode: str,
    repo_root: Path,
    inputs: List[Path],
    rules_dir: Path,
    created_at_utc: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Create a deterministic manifest structure.
    - File listing order is deterministic
    - Hashes are deterministic
    - Timestamp can be injected for test determinism
    """
    if created_at_utc is None:
        created_at_utc = utc_now_iso()

    repo_root = repo_root.resolve()

    input_files = collect_files(inputs)
    input_records = hash_files(input_files, base_dir=repo_root)

    rules_info = hash_rules_dir(rules_dir, base_dir=repo_root)

    manifest: Dict[str, Any] = {
        "manifest_version": "1.0",
        "app": {
            "name": "context-reviewer",
            "version": version,
        },
        "run": {
            "mode": mode,
            "created_at_utc": created_at_utc,
        },
        "inputs": {
            "paths": [str(p.as_posix()) for p in inputs],
            "files": [hf.__dict__ for hf in input_records],
            "inputs_sha256": _sha256_bytes(
                json.dumps([hf.__dict__ for hf in input_records], sort_keys=True, separators=(",", ":")).encode("utf-8")
            ),
        },
        "rules": rules_info,
    }

    return manifest


def write_manifest_json(manifest: Dict[str, Any], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
