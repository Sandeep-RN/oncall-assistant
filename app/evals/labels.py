"""Keep the labels true: every expected source of every question must still exist in the corpus.

    python -m app.evals.labels                  # the corpus at the commits in corpus-lock.json

A renamed heading or a moved document would otherwise turn a question into a silent miss: the
recall would fall and nothing would say why. This fails loudly instead, naming the question and the
nearest headings that do exist. It reads the same passages the scorer reads and uses the scorer's
own matching rule (`is_hit`), so "the label exists" and "the question can be found" mean the same
thing. In particular a section too short to be a passage (the splitter folds it into the next one)
fails here too, because the scorer could never match it.

Needs the network (the repos' tarballs at the pinned commits; public, no token needed) but no
database, no model and no LLM. Run by CI.
Exit codes: 0 every label exists, 1 at least one is broken, 2 a problem with a file or the fetch.
"""

from __future__ import annotations

import argparse
import difflib
import sys
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from app.corpus.corpus import Document, build, read_lock
from app.corpus.fetch import FetchError
from app.corpus.sources import SOURCES
from app.corpus.sources import Source as CorpusSource
from app.corpus.split import Passage
from app.evals.questions import Question, QuestionError, Source, load_questions
from app.evals.score import is_hit

Build = Callable[..., list[Document]]

_MAX_SUGGESTIONS = 4
_FOLDED_NOTE = (
    "a section under 40 words is folded into the next one and is not a passage heading, "
    "so the scorer cannot match it either"
)


@dataclass(frozen=True)
class LabelProblem:
    question_id: str
    source: Source
    reason: str
    suggestions: tuple[str, ...] = ()

    def __str__(self) -> str:
        where = f"{self.source.repo} {self.source.path}"
        if self.source.heading is not None:
            where += f" (heading {self.source.heading!r})"
        text = f"{self.question_id}: {self.reason}: {where}"
        if self.suggestions:
            text += "; did you mean: " + " | ".join(self.suggestions)
        if self.source.heading is not None and "heading" in self.reason:
            text += f" [{_FOLDED_NOTE}]"
        return text


def _close(wanted: str, candidates: Iterable[str]) -> tuple[str, ...]:
    unique = list(dict.fromkeys(candidates))
    close = difflib.get_close_matches(wanted, unique, n=_MAX_SUGGESTIONS, cutoff=0.4)
    # Nothing similar: show what is there, so a person can see how the document is organised.
    return tuple(close or unique[:_MAX_SUGGESTIONS])


def check_labels(questions: Sequence[Question], passages: Iterable[Passage]) -> list[LabelProblem]:
    """One problem per expected source that no passage satisfies. Pure: no network, no files."""
    by_repo: dict[str, dict[str, list[Passage]]] = {}
    for p in passages:
        by_repo.setdefault(p.repo, {}).setdefault(p.path, []).append(p)

    problems: list[LabelProblem] = []
    for q in questions:
        for s in q.sources:  # each listed source must exist, not just one of them
            docs = by_repo.get(s.repo)
            if docs is None:
                problems.append(
                    LabelProblem(q.id, s, "repo is not in the corpus", tuple(sorted(by_repo)))
                )
            elif s.path not in docs:
                problems.append(
                    LabelProblem(q.id, s, "document is not in the corpus", _close(s.path, docs))
                )
            elif s.heading is not None and not any(is_hit(p, [s]) for p in docs[s.path]):
                headings = (h for p in docs[s.path] for h in p.heading_path)
                problems.append(
                    LabelProblem(
                        q.id, s, "no passage has this heading", _close(s.heading, headings)
                    )
                )
    return problems


def main(
    argv: list[str] | None = None,
    *,
    build: Build = build,
    sources: Sequence[CorpusSource] = SOURCES,
) -> int:
    ap = argparse.ArgumentParser(prog="python -m app.evals.labels", description=__doc__)
    ap.add_argument("--file", type=Path, default=Path("evals/questions.jsonl"))
    ap.add_argument("--lock", type=Path, default=Path("corpus-lock.json"))
    args = ap.parse_args(argv)
    try:
        questions = load_questions(args.file)
        lock = read_lock(args.lock)
        missing = [s.repo for s in sources if s.repo not in lock]
        if missing:
            raise FetchError(f"{args.lock} has no pin for {', '.join(missing)}; use --update-lock")
        docs = build(sources, lock)
    except (QuestionError, FileNotFoundError, FetchError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    problems = check_labels(questions, (p for d in docs for p in d.passages))
    labels = sum(len(q.sources) for q in questions)
    if problems:
        print(
            f"{len(problems)} of {labels} expected sources do not exist in the corpus at the "
            "pinned commits. A question is never edited to make it pass: if the document really "
            "was renamed, fix the label and say why in the pull request.",
            file=sys.stderr,
        )
        for p in problems:
            print(f"  {p}", file=sys.stderr)
        return 1
    pins = ", ".join(f"{repo.split('/')[-1]}@{sha[:7]}" for repo, sha in sorted(lock.items()))
    print(f"checked {labels} label(s) of {len(questions)} questions: all exist ({pins})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
