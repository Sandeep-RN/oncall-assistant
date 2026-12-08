"""The eval set: questions with their expected sources, loaded from JSONL and validated.

One JSON object per line:

    {"id": "A01", "kind": "answerable", "question": "...",
     "sources": [{"repo": "owner/name", "path": "docs/x.md", "heading": "Triage"}],
     "gist": "what a correct answer says", "author": "owner", "held_out": false}
    {"id": "U01", "kind": "unanswerable", "question": "...", "sources": [], "gist": null}

Sources name a document (and optionally a section), never a passage id: ids change whenever the
splitter is tuned, documents and headings do not. `heading` is optional; when given, a passage
counts only if one of its headings starts with it (case ignored).

`held_out` marks the questions that are NOT looked at while tuning (see `held_out_by_rule`). It is
never chosen by hand: the loader refuses a value that disagrees with the rule, and a row without
the field gets the rule's answer. `python -m app.evals.holdout --write` writes the field.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

KINDS = ("answerable", "unanswerable")


class QuestionError(ValueError):
    """The eval file is wrong; the message says which line and why."""


# The held-out rule. FIXED: changing the salt or the modulus re-draws the split, which voids every
# held-out score recorded so far (a question tuned on could land in the held-out set). A test pins
# the result. It is a function of the id alone, so a question never moves in or out as the set grows
# (a share by position or by rank would shuffle whenever questions are added).
HOLDOUT_SALT = "oncall-eval-holdout-v1"
HOLDOUT_MODULUS = 5  # one question in five, about 20%


def held_out_by_rule(question_id: str) -> bool:
    digest = hashlib.sha256(f"{HOLDOUT_SALT}:{question_id}".encode()).hexdigest()
    return int(digest[:8], 16) % HOLDOUT_MODULUS == 0


@dataclass(frozen=True)
class Source:
    repo: str
    path: str
    heading: str | None = None


@dataclass(frozen=True)
class Question:
    id: str
    kind: str
    question: str
    sources: tuple[Source, ...]
    gist: str | None
    # Who wrote the question ("claude", "owner", ...). A set written by one author mostly from the
    # documents is easier than real on-call questions, so every question records its author and
    # the owner's own questions can be told apart (and weighed) later.
    author: str | None = None
    # Not looked at while tuning; scored and reported separately (oncall #14). Set by the rule.
    held_out: bool = False


def parse_row(row: dict) -> Question:
    """One row to a Question, or QuestionError. Also used by the validator (validate.py)."""
    for key in ("id", "kind", "question"):
        if key not in row:
            raise QuestionError(f"missing field {key!r}")
    if row["kind"] not in KINDS:
        raise QuestionError(f"kind must be one of {KINDS}, got {row['kind']!r}")
    if not str(row["question"]).strip():
        raise QuestionError("empty question")
    sources = tuple(
        Source(s["repo"], s["path"], s.get("heading")) for s in row.get("sources") or []
    )
    if row["kind"] == "answerable" and not sources:
        raise QuestionError("an answerable question needs at least one source")
    if row["kind"] == "unanswerable" and sources:
        raise QuestionError("an unanswerable question must not list sources")
    wanted = held_out_by_rule(str(row["id"]))
    if "held_out" in row and row["held_out"] is not wanted:  # also refuses "no", 0, null
        raise QuestionError(
            f"held_out must be {str(wanted).lower()} for {row['id']!r} by the fixed rule "
            "(app/evals/questions.py); it is never set by hand. "
            "Run: python -m app.evals.holdout --write"
        )
    return Question(
        str(row["id"]),
        row["kind"],
        row["question"].strip(),
        sources,
        row.get("gist"),
        row.get("author"),
        wanted,
    )


def load_questions(path: Path) -> list[Question]:
    questions: list[Question] = []
    seen: set[str] = set()
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            q = parse_row(json.loads(line))
            if q.id in seen:
                raise QuestionError(f"duplicate id {q.id!r}")
        except (json.JSONDecodeError, QuestionError, KeyError, TypeError) as e:
            raise QuestionError(f"{path}: line {number}: {e}") from e
        seen.add(q.id)
        questions.append(q)
    if not questions:
        raise QuestionError(f"{path}: no questions")
    return questions
