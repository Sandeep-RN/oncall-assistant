"""The held-out subset: show the split, or write the `held_out` field for every question.

    python -m app.evals.holdout            # the split; is the file in step with the rule?
    python -m app.evals.holdout --write    # add or correct the field on every row

The rule is in questions.py (`held_out_by_rule`) and is fixed. This tool only copies its answer
into the file, so the split is visible in review; it cannot choose which questions are held out.
Exit codes: 0 ok, 1 the file is out of step with the rule (run --write), 2 a problem with the file.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from app.evals.questions import QuestionError, held_out_by_rule, load_questions


def write_flags(path: Path) -> int:
    """Set `held_out` on every row to the rule's answer; return how many rows changed.

    Only changed rows are re-serialised, so the diff shows just the new field. The file's line
    ending style is kept, and nothing is written when nothing changes (idempotent). The write goes
    through a temporary file, so a failure never leaves a half-written eval file.
    """
    text = path.read_bytes().decode("utf-8")
    eol = "\r\n" if "\r\n" in text else "\n"
    lines, changed = [], 0
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            lines.append(line)
            continue
        try:
            row = json.loads(line)
            wanted = held_out_by_rule(str(row["id"]))
        except (json.JSONDecodeError, KeyError, TypeError) as e:
            raise QuestionError(f"{path}: line {number}: {e}") from e
        if row.get("held_out") is not wanted:
            row["held_out"] = wanted
            line = json.dumps(row, ensure_ascii=False)
            changed += 1
        lines.append(line)
    if changed:
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_bytes((eol.join(lines) + eol).encode("utf-8"))
        os.replace(tmp, path)
    return changed


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m app.evals.holdout", description=__doc__)
    ap.add_argument("--file", type=Path, default=Path("evals/questions.jsonl"))
    ap.add_argument("--write", action="store_true", help="write the field on every row")
    args = ap.parse_args(argv)
    try:
        changed = write_flags(args.file) if args.write else 0
        questions = load_questions(args.file)  # refuses a hand-set value that breaks the rule
        rows = [json.loads(x) for x in args.file.read_text("utf-8").splitlines() if x.strip()]
    except (QuestionError, FileNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    held = [q for q in questions if q.held_out]
    answerable = sum(q.kind == "answerable" for q in held)
    print(
        f"{len(held)} of {len(questions)} questions are held out"
        f" ({answerable} answerable, {len(held) - answerable} unanswerable): "
        + ", ".join(q.id for q in held)
    )
    if args.write:
        print(f"{changed} row(s) changed")
        return 0
    missing = [r["id"] for r in rows if "held_out" not in r]
    if missing:
        print(f"the field is missing on {len(missing)} row(s); run --write", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
