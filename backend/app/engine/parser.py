from __future__ import annotations

import re

SOURCE_ALIASES = {
    "reddit": "reddit",
    "x": "x",
    "twitter": "x",
    "youtube": "youtube",
    "hn": "hn",
    "hacker news": "hn",
    "github": "github",
    "polymarket": "polymarket",
    "web": "web",
    "tiktok": "tiktok",
    "instagram": "instagram",
    "threads": "threads",
    "bluesky": "bluesky",
    "digg": "digg",
}

SOURCE_RESULT_RE = re.compile(r"✓\s+([^:]+):\s+(\d+)\s+results?", re.IGNORECASE)
RESEARCH_COMPLETE_RE = re.compile(r"✓ Research complete \(([\d.]+)s\)", re.IGNORECASE)
AUTO_RESOLVE_RE = re.compile(r"\[AutoResolve\]\s+([^:]+):\s+(.+)")
WARNING_RE = re.compile(r"\[last30days\]\s+Warning:\s+(.+)", re.IGNORECASE)
ERROR_RE = re.compile(r"✗\s+(.+)|\[last30days\]\s+Error:\s+(.+)", re.IGNORECASE)


def _normalize_source(label: str) -> str:
    key = label.strip().lower()
    return SOURCE_ALIASES.get(key, key.replace(" ", "_"))


def parse_stderr_line(line: str) -> dict | None:
    line = line.strip()
    if not line:
        return None

    match = RESEARCH_COMPLETE_RE.search(line)
    if match:
        return {"type": "research_complete", "elapsedSeconds": float(match.group(1))}

    match = SOURCE_RESULT_RE.search(line)
    if match:
        return {
            "type": "source_completed",
            "source": _normalize_source(match.group(1)),
            "count": int(match.group(2)),
        }

    match = AUTO_RESOLVE_RE.match(line)
    if match:
        return {
            "type": "auto_resolve",
            "field": match.group(1).strip().lower().replace(" ", "_"),
            "value": match.group(2).strip(),
        }

    match = WARNING_RE.match(line)
    if match:
        return {"type": "warning", "message": match.group(1).strip()}

    match = ERROR_RE.match(line)
    if match:
        message = match.group(1) or match.group(2)
        return {"type": "error", "message": message.strip()}

    if line.startswith("⏳") or "researching:" in line.lower():
        return {"type": "status", "message": line}

    return None
