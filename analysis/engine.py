from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("analysis_engine")


@dataclass(frozen=True)
class Rule:
    name: str
    version: str
    match_type: str  # "keyword" | "regex"
    keywords: List[str]
    pattern: Optional[str] = None
    topic: str = "topics"  # default bucket if not provided

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> "Rule":
        name = str(d.get("name", "")).strip() or "Unnamed Rule"
        version = str(d.get("version", "1.0")).strip() or "1.0"
        match_type = str(d.get("match_type", "keyword")).strip().lower()

        topic = str(d.get("topic", "topics")).strip() or "topics"

        keywords = d.get("keywords") or []
        if not isinstance(keywords, list):
            keywords = [str(keywords)]

        keywords = [str(k).strip() for k in keywords if str(k).strip()]

        pattern = d.get("pattern")
        if pattern is not None:
            pattern = str(pattern)

        return Rule(
            name=name,
            version=version,
            match_type=match_type,
            keywords=keywords,
            pattern=pattern,
            topic=topic,
        )


class AnalysisEngine:
    """
    Loads JSON rules from analysis/rules/*.json and applies them to fusion records.

    A fusion record shape (from analysis.fusion) looks like:
      {
        "post": {... "body": "...", "post_url": "..."},
        "comments": [{"comment_text": "...", "hash": "...", "post_url": "..."}],
        "meta": {...}
      }
    """

    def __init__(self, rules_dir: Path) -> None:
        self.rules_dir = rules_dir
        self.rules: List[Rule] = []
        self._load_rules()

    def _load_rules(self) -> None:
        self.rules = []
        if not self.rules_dir.exists():
            logger.info("Rules directory does not exist: %s", self.rules_dir)
            return

        for p in sorted(self.rules_dir.glob("*.json")):
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                rule = Rule.from_dict(data)
                self.rules.append(rule)
            except Exception as e:
                logger.warning("Skipping invalid rule %s: %s", p, e)

        logger.info("Loaded %d analysis rules from %s", len(self.rules), str(self.rules_dir))

    def analyze_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """
        Returns analysis metadata for ONE fusion record.
        """
        post = record.get("post") or {}
        comments = record.get("comments") or []

        hits: List[Dict[str, Any]] = []

        # analyze post body
        post_text = str(post.get("body") or "")
        hits.extend(self._apply_rules(
            text=post_text,
            source_kind="post",
            post_url=str(post.get("post_url") or ""),
            comment_hash=None,
        ))

        # analyze each comment text
        for c in comments:
            c_text = str(c.get("comment_text") or "")
            hits.extend(self._apply_rules(
                text=c_text,
                source_kind="comment",
                post_url=str(c.get("post_url") or post.get("post_url") or ""),
                comment_hash=str(c.get("hash") or ""),
            ))

        # bucket hits by topic name
        topics: Dict[str, List[Dict[str, Any]]] = {}
        for h in hits:
            t = h["topic"]
            topics.setdefault(t, []).append(h)

        topic_counts = {k: len(v) for k, v in topics.items()}

        return {
            "topic_counts": topic_counts,
            "topics": topics,
        }

    def _apply_rules(
        self,
        text: str,
        source_kind: str,
        post_url: str,
        comment_hash: Optional[str],
    ) -> List[Dict[str, Any]]:
        if not text:
            return []

        text_l = text.lower()
        out: List[Dict[str, Any]] = []

        for rule in self.rules:
            if rule.match_type == "keyword":
                # any keyword hit = match
                for kw in rule.keywords:
                    if kw.lower() in text_l:
                        out.append({
                            "topic": rule.name,  # rule name is the visible bucket
                            "rule": rule.name,
                            "version": rule.version,
                            "match": kw,
                            "source_kind": source_kind,
                            "post_url": post_url,
                            "comment_hash": comment_hash,
                            "snippet": _snippet(text, kw),
                        })
                        break

            elif rule.match_type == "regex":
                pat = rule.pattern
                if not pat:
                    continue
                try:
                    m = re.search(pat, text, flags=re.IGNORECASE)
                except re.error:
                    continue
                if m:
                    out.append({
                        "topic": rule.name,
                        "rule": rule.name,
                        "version": rule.version,
                        "match": m.group(0),
                        "source_kind": source_kind,
                        "post_url": post_url,
                        "comment_hash": comment_hash,
                        "snippet": _snippet(text, m.group(0)),
                    })

            else:
                # unknown match_type -> ignore
                continue

        return out


def _snippet(text: str, needle: str, radius: int = 60) -> str:
    try:
        idx = text.lower().index(needle.lower())
    except ValueError:
        return text[: (radius * 2)].strip()

    start = max(0, idx - radius)
    end = min(len(text), idx + len(needle) + radius)
    return text[start:end].strip()
