from __future__ import annotations

import datetime
import json
from pathlib import Path
from typing import Any, Dict, List


def generate_report(
    fusion_records: List[Dict[str, Any]],
    per_record_analysis: List[Dict[str, Any]],
    out_path: str | Path,
) -> Dict[str, Any]:
    """
    Creates a canonical report JSON and writes it to out_path.
    """
    out_path = Path(out_path)

    total_posts = sum(1 for _ in fusion_records)
    total_comments = 0
    for r in fusion_records:
        total_comments += len(r.get("comments") or [])

    # merge topics across all records
    merged_topics: Dict[str, List[Dict[str, Any]]] = {}
    for a in per_record_analysis:
        topics = a.get("topics") or {}
        for topic_name, hits in topics.items():
            merged_topics.setdefault(topic_name, []).extend(hits)

    topic_counts = {k: len(v) for k, v in merged_topics.items()}

    report = {
        "generated_at": datetime.datetime.now(datetime.UTC).isoformat().replace("+00:00", "Z"),
        "summary": {
            "total_posts": total_posts,
            "total_comments": total_comments,
            "topic_counts": topic_counts,
        },
        "topics": merged_topics,
        "contradictions": {"count": 0, "examples": []},
        "intrusion": {"count": 0, "examples": []},
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report

