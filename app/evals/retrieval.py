"""Score retrieval against the eval set, using the real index and model (no LLM calls, no cost).

    python -m app.evals.retrieval                       # report only
    python -m app.evals.retrieval --min-recall 0.9      # exit 1 below the target (the M2 CI gate)
    python -m app.evals.retrieval --show-held-out       # final run only: name held-out questions

The held-out questions (questions.py, `held_out_by_rule`) are NOT part of the normal report: the
per-question lines, the best-score ranges a refusal threshold is chosen from and the --min-recall
gate all use the other questions only. The held-out set gets one separate line (its recall, no
questions named), so a system cannot grade itself on questions it was changed to fit.

Needs the index (python -m app.index) and the model (python -m app.embed.download).
Exit codes: 0 ok, 1 below --min-recall, 2 a problem with the file, the model or the database.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

import psycopg

from app.embed.model import DEFAULT_DIR, OnnxEmbedder
from app.evals.questions import Question, QuestionError, load_questions
from app.evals.score import Report, Search, evaluate
from app.index.select import CANDIDATES, EXTRA, same_document
from app.index.store import connect, search


def _score(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.2f}"  # None: the index returned nothing


def evaluate_split(
    questions: Sequence[Question], search: Search, *, k: int = 5, extra: int = 0
) -> tuple[Report, Report]:
    """(tuning report, held-out report): the same search, scored on the two sets separately."""
    tuning = [q for q in questions if not q.held_out]
    held = [q for q in questions if q.held_out]
    return (
        evaluate(tuning, search, k=k, extra=extra),
        evaluate(held, search, k=k, extra=extra),
    )


def _lines(report: Report) -> list[str]:
    lines = []
    for r in report.results:
        if r.kind == "answerable":
            mark = f"found at rank {r.rank}" if r.found else f"MISSED (best: {r.top_path})"
            lines.append(f"  {r.id:5} {mark}  [score {_score(r.top_score)}]  {r.question[:70]}")
        else:
            lines.append(
                f"  {r.id:5} unanswerable, best score {_score(r.top_score)} ({r.top_path})"
            )
    return lines


def _where(report: Report) -> str:
    where = f"the top {report.k}"
    if report.extra:
        where += f" plus up to {report.extra} same-document sections"
    return where


def render_held_out(report: Report, *, show: bool = False) -> str:
    """One aggregate line. The questions are named only with show=True (the final run)."""
    if not report.results:
        return "held-out: none"
    unanswerable = len(report.results) - report.answerable
    head = (
        f"held-out ({len(report.results)} questions: {report.answerable} answerable,"
        f" {unanswerable} unanswerable; kept out of the normal report)"
    )
    if report.recall is None:
        text = f"{head}: no answerable question, nothing to score"
    else:
        text = (
            f"{head}: right passage in {_where(report)}:"
            f" {report.found}/{report.answerable} = {report.recall:.0%}"
        )
    return chr(10).join([text, *_lines(report)]) if show else text


def render(report: Report) -> str:
    lines = _lines(report)
    answerable = [r.top_score for r in report.results if r.kind == "answerable"]
    unanswerable = [r.top_score for r in report.results if r.kind == "unanswerable"]
    lines.append("")
    if report.recall is not None:
        lines.append(
            f"right passage in {_where(report)}:"
            f" {report.found}/{report.answerable} = {report.recall:.0%}"
        )
        lowest = min((s for s in answerable if s is not None), default=None)
        lines.append(f"  best-passage score on answerable questions: lowest {_score(lowest)}")
    if unanswerable:
        scores = [s for s in unanswerable if s is not None]
        lines.append(
            f"unanswerable: {len(unanswerable)} questions, best-passage scores"
            f" {_score(min(scores, default=None))} to {_score(max(scores, default=None))}"
            " (a refusal threshold has to sit between this range and the answerable one)"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m app.evals.retrieval")
    ap.add_argument("--file", type=Path, default=Path("evals/questions.jsonl"))
    ap.add_argument("-k", type=int, default=5)
    ap.add_argument("--min-recall", type=float, help="exit 1 if recall is below this (0 to 1)")
    ap.add_argument("--model-dir", type=Path, default=DEFAULT_DIR)
    ap.add_argument(
        "--show-held-out",
        action="store_true",
        help="list the held-out questions too; for the final run, never while tuning",
    )
    ap.add_argument(
        "--no-same-document",
        action="store_true",
        help="score the plain top k, without the same-document rule the app uses (ADR 0004)",
    )
    args = ap.parse_args(argv)
    try:
        questions = load_questions(args.file)
        embedder = OnnxEmbedder(args.model_dir)
        with connect() as conn:
            if args.no_same_document:
                report, held = evaluate_split(
                    questions, lambda q: search(conn, embedder.embed_query(q), k=args.k), k=args.k
                )
            else:  # what the app does: the same function, the same candidates
                report, held = evaluate_split(
                    questions,
                    lambda q: same_document(
                        search(conn, embedder.embed_query(q), k=CANDIDATES), k=args.k
                    ),
                    k=args.k,
                    extra=EXTRA,
                )
    except (QuestionError, FileNotFoundError, psycopg.Error) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(render(report))
    print(render_held_out(held, show=args.show_held_out))
    if args.min_recall is not None and (report.recall or 0.0) < args.min_recall:
        print(f"below the target of {args.min_recall:.0%}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
