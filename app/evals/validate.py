"""Check the format of evals/questions.jsonl and show progress toward the target.

    python -m app.evals.validate               # offline, instant

Whether each source (repo, path, heading) exists in the corpus is a separate check that needs the
network: python -m app.evals.labels.

Written for a person typing JSON by hand: it reports EVERY problem in one run, each with its line
number and question id and a hint, instead of stopping at the first. A short file is not an error
(the set only grows); progress toward the target is printed as information.

The row rules themselves live in questions.py (`parse_row`), the same ones the loader and the eval
use, so this cannot drift from what the eval accepts. This adds what only helps an author: all
errors at once, typo hints, unknown fields, length limits, duplicate text, and the progress.
Exit codes: 0 no errors (warnings allowed), 1 errors in the file, 2 the file cannot be read.
"""

from __future__ import annotations

import argparse
import difflib
import json
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from app.corpus.sources import SOURCES
from app.evals.questions import KINDS, QuestionError, parse_row

# The target set out in oncall #14. One place, so the template and the report agree.
TARGET_TOTAL = 100
OWNER_SHARE = 1 / 3  # "at least a third" written by the owner
UNANSWERABLE_RANGE = (0.25, 1 / 3)  # "a quarter to a third"

FIELDS = ("id", "kind", "question", "sources", "gist", "author", "held_out")
SOURCE_FIELDS = ("repo", "path", "heading")
KNOWN_AUTHORS = ("owner", "claude")
MIN_QUESTION, MAX_QUESTION = 3, 500  # the same limits as POST /ask


@dataclass(frozen=True)
class Issue:
    line: int
    qid: str | None
    level: str  # "error" or "warning"
    message: str

    def __str__(self) -> str:
        who = f" ({self.qid})" if self.qid else ""
        return f"line {self.line}{who}: {self.message}"


def _hint(name: str, allowed: tuple[str, ...]) -> str:
    close = difflib.get_close_matches(name, allowed, n=1)
    return f"did you mean {close[0]!r}?" if close else f"allowed: {', '.join(allowed)}"


def _normal(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def _row_issues(row: dict, repos: set[str]) -> list[tuple[str, str]]:
    """(level, message) for one row, all of them."""
    out: list[tuple[str, str]] = []

    def err(message: str) -> None:
        out.append(("error", message))

    for key in row:
        if key not in FIELDS:
            err(f"unknown field {key!r}; {_hint(key, FIELDS)}")
    for key in ("id", "kind", "question"):
        if key not in row:
            err(f"missing field {key!r}")
    kind = row.get("kind")
    if "kind" in row and kind not in KINDS:
        err(f"kind must be one of {KINDS}, got {kind!r}")

    question = row.get("question")
    if "question" in row:
        if not isinstance(question, str):
            err("question must be text")
        elif not MIN_QUESTION <= len(question.strip()) <= MAX_QUESTION:
            err(f"question must be {MIN_QUESTION} to {MAX_QUESTION} characters (the /ask limit)")

    author = row.get("author")
    if not isinstance(author, str) or not author.strip():
        err('author is required: "owner" for your own questions')
    elif author not in KNOWN_AUTHORS:
        out.append(
            ("warning", f"author {author!r} is not one of {KNOWN_AUTHORS}; is that intended?")
        )

    sources = row.get("sources", [])
    if not isinstance(sources, list):
        err("sources must be a list")
        sources = []
    for s in sources:
        if not isinstance(s, dict):
            err('each source must be an object like {"repo": ..., "path": ..., "heading": ...}')
            continue
        for key in s:
            if key not in SOURCE_FIELDS:
                err(f"unknown source field {key!r}; {_hint(key, SOURCE_FIELDS)}")
        if s.get("repo") not in repos:
            err(
                f"source repo {s.get('repo')!r} is not a corpus repo; "
                f"one of: {', '.join(sorted(repos))}"
            )
        path = s.get("path")
        if not isinstance(path, str) or not path.endswith(".md"):
            err(f"source path must be a Markdown file ending in .md, got {path!r}")
        if "heading" in s and (not isinstance(s["heading"], str) or not s["heading"].strip()):
            err("source heading must be text; leave the key out to accept the whole document")

    gist = row.get("gist")
    if kind == "answerable":
        if not sources:
            err("an answerable question needs at least one source")
        if not isinstance(gist, str) or not gist.strip():
            err("an answerable question needs a gist: what a right answer says")
    elif kind == "unanswerable":
        if sources:
            err('an unanswerable question must have "sources": [] (the documents do not cover it)')
        if gist is not None:
            err('an unanswerable question must have "gist": null')

    if not out or all(level == "warning" for level, _ in out):
        # The loader's own rules last (the held_out rule, for one), so nothing is judged twice.
        try:
            parse_row(row)
        except QuestionError as e:
            err(str(e))
    if "held_out" not in row and kind in KINDS:
        out.append(("warning", "no held_out field; run: python -m app.evals.holdout --write"))
    return out


def validate(path: Path) -> tuple[list[Issue], list[dict]]:
    """Every issue in the file, and the rows that parsed as JSON objects (for the progress)."""
    repos = {s.repo for s in SOURCES}
    issues: list[Issue] = []
    rows: list[dict] = []
    seen_ids: dict[str, int] = {}
    seen_text: dict[str, str] = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as e:
            issues.append(
                Issue(number, None, "error", f"not valid JSON ({e.msg}, column {e.colno})")
            )
            continue
        if not isinstance(row, dict):
            issues.append(Issue(number, None, "error", "each line must be one JSON object"))
            continue
        qid = str(row["id"]) if "id" in row else None
        for level, message in _row_issues(row, repos):
            issues.append(Issue(number, qid, level, message))
        if qid is not None:
            if qid in seen_ids:
                issues.append(
                    Issue(
                        number, qid, "error", f"duplicate id (first used on line {seen_ids[qid]})"
                    )
                )
            seen_ids.setdefault(qid, number)
        text = row.get("question")
        if isinstance(text, str) and text.strip():
            key = _normal(text)
            if key in seen_text and seen_text[key] != qid:
                issues.append(Issue(number, qid, "error", f"same question as {seen_text[key]}"))
            seen_text.setdefault(key, qid or "?")
        rows.append(row)
    if not rows and not issues:
        issues.append(Issue(1, None, "error", "no questions in the file"))
    return issues, rows


def progress(rows: list[dict]) -> list[str]:
    """Where the set stands against the target, as plain lines. Information, never an error."""
    total = len(rows)
    owner = sum(r.get("author") == "owner" for r in rows)
    unans = sum(r.get("kind") == "unanswerable" for r in rows)
    lines = [f"{total} questions of {TARGET_TOTAL} ({max(TARGET_TOTAL - total, 0)} more to go)"]
    need_owner = math.ceil(max(total, TARGET_TOTAL) * OWNER_SHARE) - owner
    lines.append(
        f"  owner {owner}: "
        + (f"need {need_owner} more to reach a third" if need_owner > 0 else "a third reached")
    )
    low, high = UNANSWERABLE_RANGE
    share = unans / total if total else 0.0
    where = "below" if share < low else "above" if share > high else "in range"
    lines.append(
        f"  unanswerable {unans} = {share:.0%}: {where}"
        f" (wanted {low:.0%} to {high:.0%}; at {TARGET_TOTAL} questions that is"
        f" {math.ceil(TARGET_TOTAL * low)} to {math.floor(TARGET_TOTAL * high)})"
    )
    return lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m app.evals.validate", description=__doc__)
    ap.add_argument("--file", type=Path, default=Path("evals/questions.jsonl"))
    args = ap.parse_args(argv)
    try:
        issues, rows = validate(args.file)
    except (OSError, UnicodeDecodeError) as e:
        print(f"error: cannot read {args.file}: {e}", file=sys.stderr)
        return 2
    errors = [i for i in issues if i.level == "error"]
    for i in issues:
        print(f"  {i.level}: {i}", file=sys.stderr if i.level == "error" else sys.stdout)
    print(chr(10).join(progress(rows)))
    print(f"{len(errors)} errors, {len(issues) - len(errors)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
