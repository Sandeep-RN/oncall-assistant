"""The label check: every expected source of every question must still exist in the corpus.

A renamed heading or a moved document would otherwise turn a question into a silent miss, and the
score would fall with no sign of why. These tests use a small made-up corpus (no network); the real
check runs in CI against the pinned commits (python -m app.evals.labels).
"""

import json

import pytest

from app.corpus.corpus import Document
from app.corpus.fetch import FetchError
from app.corpus.sources import Source as CorpusSource
from app.corpus.split import split_markdown
from app.evals.labels import check_labels, main
from app.evals.questions import Question, Source
from app.evals.score import is_hit

REPO = "o/r"
SHA = "a" * 40

# Two long-enough sections and one tiny one (under 40 words), which the splitter carries into the
# next section: its heading never appears in any passage's heading path.
FILLER = " ".join(["word"] * 60)
DOC = f"""# Runbook

## Triage

{FILLER}

## Tiny

Just a few words here.

## Database (503)

{FILLER}
"""


def passages(text=DOC, path="docs/a.md", repo=REPO):
    return split_markdown(text, repo=repo, path=path, commit=SHA)


def question(qid="A01", path="docs/a.md", heading="Triage", repo=REPO, kind="answerable"):
    sources = (Source(repo, path, heading),) if kind == "answerable" else ()
    return Question(qid, kind, "q?", sources, "g" if sources else None, "owner")


def test_labels_that_exist_pass():
    qs = [
        question(heading="Triage"),
        question("A02", heading="Database"),
        question("A03", heading=None),
    ]
    assert check_labels(qs, passages()) == []


def test_a_renamed_heading_fails_and_names_the_question_and_the_nearest_heading():
    problems = check_labels([question("A07", heading="Triage steps")], passages())
    assert len(problems) == 1
    p = problems[0]
    assert p.question_id == "A07" and "heading" in p.reason
    # The message is what a person reads in the CI log: id, the label, and what exists instead.
    text = str(p)
    assert "A07" in text and "Triage steps" in text and "Triage" in text.split("did you mean")[-1]


def test_a_moved_or_deleted_document_fails_and_suggests_a_similar_path():
    problems = check_labels([question(path="docs/runbooks/a.md")], passages())
    assert len(problems) == 1 and "document" in problems[0].reason
    assert "docs/a.md" in str(problems[0])


def test_a_repo_that_is_not_in_the_corpus_fails():
    problems = check_labels([question(repo="o/other")], passages())
    assert len(problems) == 1 and "repo" in problems[0].reason


def test_a_section_too_short_to_be_a_passage_fails_because_the_eval_could_never_find_it():
    # "Tiny" is in the file, but the splitter folded it into the next section. The scorer matches
    # on passage headings, so the question would always miss. The check must agree with the scorer.
    qs = [question(heading="Tiny")]
    assert not any(is_hit(p, qs[0].sources) for p in passages())
    assert len(check_labels(qs, passages())) == 1


def test_the_check_agrees_with_the_scorer_on_every_heading_form():
    # Case is ignored and a heading may be a prefix of the real one, exactly as in is_hit.
    qs = [question(heading="database"), question("A02", heading="Runbook")]
    assert check_labels(qs, passages()) == []


def test_unanswerable_questions_have_no_labels_and_are_skipped():
    assert check_labels([question("U01", kind="unanswerable")], passages()) == []


def test_every_broken_label_is_reported_not_just_the_first():
    qs = [question("A01", heading="Gone"), question("A02", path="docs/gone.md")]
    assert [p.question_id for p in check_labels(qs, passages())] == ["A01", "A02"]


def test_a_question_with_two_sources_needs_each_of_them_to_exist():
    # A widened label (two accepted sources) must not hide that one of them was renamed.
    q = Question(
        "A09",
        "answerable",
        "q?",
        (Source(REPO, "docs/a.md", "Triage"), Source(REPO, "docs/a.md", "Renamed")),
        "g",
        "owner",
    )
    problems = check_labels([q], passages())
    assert len(problems) == 1 and "Renamed" in str(problems[0])


# --- the command line -------------------------------------------------------------------------


def write_files(tmp_path, rows):
    qfile = tmp_path / "q.jsonl"
    qfile.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    lock = tmp_path / "lock.json"
    lock.write_text(json.dumps({REPO: SHA}), encoding="utf-8")
    return qfile, lock


def row(qid="A01", heading="Triage"):
    return {
        "id": qid,
        "kind": "answerable",
        "question": "q?",
        "gist": "g",
        "sources": [{"repo": REPO, "path": "docs/a.md", "heading": heading}],
    }


def fake_build(sources, commits, **kwargs):
    assert commits == {REPO: SHA}  # the pinned commit is what gets read
    return [Document(REPO, "docs/a.md", SHA, "h", tuple(passages()))]


def run(tmp_path, rows, build=fake_build, capsys=None):
    qfile, lock = write_files(tmp_path, rows)
    code = main(["--file", str(qfile), "--lock", str(lock)], build=build, sources=())
    return code, capsys.readouterr() if capsys else None


def test_exit_0_when_every_label_exists(tmp_path, capsys):
    code, out = run(tmp_path, [row()], capsys=capsys)
    assert code == 0 and "1 label" in out.out


def test_a_deliberately_broken_label_makes_the_check_fail_loudly(tmp_path, capsys):
    code, out = run(tmp_path, [row("A01"), row("A02", heading="Renamed heading")], capsys=capsys)
    assert code == 1
    assert "A02" in out.err and "Renamed heading" in out.err and "A01" not in out.err


def test_a_corpus_that_cannot_be_read_is_exit_2_not_a_pass(tmp_path, capsys):
    def broken(sources, commits, **kwargs):
        raise FetchError("GitHub unreachable")

    code, out = run(tmp_path, [row()], build=broken, capsys=capsys)
    assert code == 2 and "GitHub unreachable" in out.err


def test_a_bad_question_file_is_exit_2(tmp_path, capsys):
    code, out = run(tmp_path, [{"id": "A01"}], capsys=capsys)
    assert code == 2 and "line 1" in out.err


def test_a_lock_without_a_pin_for_a_corpus_repo_is_exit_2(tmp_path, capsys):
    qfile, lock = write_files(tmp_path, [row()])
    lock.write_text(json.dumps({"o/else": SHA}), encoding="utf-8")
    code = main(
        ["--file", str(qfile), "--lock", str(lock)], build=fake_build, sources=(CorpusSource(REPO),)
    )
    assert code == 2 and "no pin" in capsys.readouterr().err


@pytest.mark.parametrize("heading", ["Triage", "triage"])
def test_exit_code_follows_the_scorer_for_the_same_label(tmp_path, capsys, heading):
    code, _ = run(tmp_path, [row(heading=heading)], capsys=capsys)
    assert code == 0
