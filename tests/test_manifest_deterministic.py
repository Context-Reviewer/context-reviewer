from pathlib import Path

from utils.manifest import build_run_manifest


def test_manifest_is_deterministic_for_fixed_timestamp(tmp_path: Path):
    # Arrange: create deterministic input files
    repo_root = tmp_path / "repo"
    repo_root.mkdir()

    inputs_dir = repo_root / "inputs"
    inputs_dir.mkdir()

    f1 = inputs_dir / "a.txt"
    f2 = inputs_dir / "b.txt"
    f1.write_text("alpha\n", encoding="utf-8")
    f2.write_text("beta\n", encoding="utf-8")

    rules_dir = repo_root / "analysis" / "rules"
    rules_dir.mkdir(parents=True)
    r1 = rules_dir / "rule1.json"
    r2 = rules_dir / "rule2.json"
    r1.write_text('{"name":"r1"}\n', encoding="utf-8")
    r2.write_text('{"name":"r2"}\n', encoding="utf-8")

    # Act: build manifest twice with identical timestamp
    created = "2026-02-16T00:00:00Z"
    m1 = build_run_manifest(
        version="0.3.0-test",
        mode="snapshot",
        repo_root=repo_root,
        inputs=[inputs_dir],
        rules_dir=rules_dir,
        created_at_utc=created,
    )
    m2 = build_run_manifest(
        version="0.3.0-test",
        mode="snapshot",
        repo_root=repo_root,
        inputs=[inputs_dir],
        rules_dir=rules_dir,
        created_at_utc=created,
    )

    # Assert: stable structure and hashes
    assert m1 == m2
    assert m1["run"]["created_at_utc"] == created
    assert m1["rules"]["ruleset_sha256"] == m2["rules"]["ruleset_sha256"]
    assert m1["inputs"]["inputs_sha256"] == m2["inputs"]["inputs_sha256"]
