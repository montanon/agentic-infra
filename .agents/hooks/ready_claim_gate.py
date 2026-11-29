#!/usr/bin/env python3
"""Stop hook: a final message that calls a PR ready needs a passing ``pr.sh ready`` this turn.

"Ready" was the most frequent correction in practice: PRs handed over with open review
threads, red jobs or conflicts, although the policy was written down several times.
``pr.sh ready N`` already checks all of it and prints ``READY #N`` on a pass, so this hook
asks one question of the turn that just ended: does its last message claim a PR is
ready, and if so, did ``pr.sh ready`` print ``READY`` for that PR since the user last
spoke? If not, Claude is sent back once to run it (``decision: block``) and either keep
the claim or replace it with what is still open.

A nudge, not a safety gate: it fires at most once per stop (``stop_hook_active``), and any
error lets the stop through. Claims are matched on phrases; negations ("not ready"),
questions ("is it ready to merge?") and plans ("I'll tell you once it's ready to merge") do
not fire.

Stdlib only; runs under any ``python3``.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Optional

CLAIM = re.compile(
    r"\b(?:ready\s+(?:to|for)\s+(?:merge|land|review|your\s+(?:review|merge))|mergeable|good\s+to\s+merge|safe\s+to\s+merge)\b",
    re.IGNORECASE,
)
NEGATION = re.compile(r"\b(?:not|isn'?t|aren'?t|never|no|none|neither|nor)\W+(?:\w+\W+){0,5}$", re.IGNORECASE)
# A future, conditional or past sentence describes a plan, not a hand-over.
NOT_A_HANDOVER = re.compile(
    r"\b(?:once|when|whenever|after|until|unless|if|before|as\s+soon\s+as|then|i'?ll|i\s+will|will\s+be|would)\b",
    re.IGNORECASE,
)
ALREADY_MERGED = re.compile(r"\b(?:merged|landed)\b", re.IGNORECASE)
PR_REF = re.compile(r"(?:#|\bPR\s*#?\s*)(\d{2,6})\b", re.IGNORECASE)
READY_LINE = re.compile(r"^READY #(\d+)\s*$", re.MULTILINE)
SENTENCE = re.compile(r"[^.!?\n]*(?:[.!?]+|\n|$)")
# "#10 is merged, and #11 is ready to merge": exclusions and PR numbers belong to a clause.
CLAUSE = re.compile(r"[,;:]|\s(?:but|while|whereas)\s|\s[-–—]\s")


def _text(content: object) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                parts.append(str(block.get("text", "")))
        return "\n".join(parts)
    return ""


def _is_human_turn(record: dict) -> bool:
    if record.get("type") != "user" or record.get("isMeta"):
        return False
    content = (record.get("message") or {}).get("content")
    if isinstance(content, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
        return False
    return bool(_text(content).strip())


def turn_records(lines: list[str]) -> list[dict]:
    """The records after the last message the user typed."""
    records = []
    for line in lines:
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    start = 0
    for i, rec in enumerate(records):
        if _is_human_turn(rec):
            start = i + 1
    return records[start:]


def final_text(records: list[dict]) -> str:
    for rec in reversed(records):
        if rec.get("type") == "assistant":
            text = _text((rec.get("message") or {}).get("content"))
            if text.strip():
                return text
    return ""


def claimed_prs(text: str) -> Optional[set[str]]:
    """PRs the text calls ready: a set of numbers, an empty set for an unnamed PR, None for no claim."""
    claimed: Optional[set[str]] = None
    for sentence in SENTENCE.findall(text):
        if sentence.rstrip().endswith("?"):
            continue
        offset = 0
        for clause in CLAUSE.split(sentence):
            offset = sentence.find(clause, offset)
            for m in CLAIM.finditer(clause):
                before = clause[: m.start()]
                # A condition ("once CI is green, …") governs the whole sentence; a negation or
                # "merged" only its own clause.
                plan = NOT_A_HANDOVER.search(sentence[: offset + m.start()])
                if plan or NEGATION.search(before) or ALREADY_MERGED.search(clause):
                    continue
                claimed = claimed if claimed is not None else set()
                claimed.update(PR_REF.findall(clause))
    return claimed


def proven_ready(records: list[dict]) -> set[str]:
    proven: set[str] = set()
    for rec in records:
        content = (rec.get("message") or {}).get("content")
        if rec.get("type") != "user" or not isinstance(content, list):
            continue
        for block in content:
            if isinstance(block, dict) and block.get("type") == "tool_result" and not block.get("is_error"):
                body = block.get("content")
                proven.update(READY_LINE.findall(body if isinstance(body, str) else _text(body)))
    return proven


def verdict(lines: list[str]) -> Optional[str]:
    """The reason to send Claude back, or None to let the stop through."""
    records = turn_records(lines)
    claimed = claimed_prs(final_text(records))
    if claimed is None:
        return None
    proven = proven_ready(records)
    if not claimed:
        if proven:
            return None
        subject, cmds = "a PR", "bash .agents/scripts/pr.sh ready <PR>"
    else:
        missing = sorted(claimed - proven)
        if not missing:
            return None
        subject = ", ".join(f"#{n}" for n in missing)
        cmds = "; ".join(f"bash .agents/scripts/pr.sh ready {n}" for n in missing)
    return (
        f"Your last message calls {subject} ready, but `pr.sh ready` has not printed READY for it this turn. "
        f"Run `{cmds}`. If it passes, keep the claim; if not, say what is still open instead of 'ready'."
    )


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        if payload.get("stop_hook_active"):
            return 0
        path = payload.get("transcript_path")
        if not path:
            return 0
        reason = verdict(Path(path).read_text(encoding="utf-8", errors="replace").splitlines())
    except Exception:  # a nudge must never trap a session
        return 0
    if reason:
        print(json.dumps({"decision": "block", "reason": reason}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
