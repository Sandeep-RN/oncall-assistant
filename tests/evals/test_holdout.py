"""The held-out subset: chosen by a fixed rule, never by hand, and kept out of the tuning report.

A tuned system must not grade itself on the questions it was tuned on (oncall #14). The rule is a
pure function of the question id, so a question never moves in or out as the set grows.
"""

import json

import pytest

from app.evals.holdout import write_flags
from app.evals.questions import Question, QuestionError, Source, held_out_by_rule, load_questions
from app.evals.retrieval import evaluate_split, render, render_held_out
from app.index.store import Hit

REPO = "o/r"


def row(qid, kind="answerable", **extra):
    base = {"id": qid, "kind": kind, "question": f"question {qid}?", **extra}
    if kind == "answerable":
        base |= {"gist": "g", "sources": [{"repo": REPO, "path": f"docs/{qid}.md"}]}
    else:
        base |= {"gist": None, "sources": []}
    return base


def write(tmp_path, rows):
    p = tmp_path / "q.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    return p


# --- the rule ---------------------------------------------------------------------------------


def test_the_rule_is_pinned_so_nobody_can_quietly_re_roll_it():
    # If these change, the split changed and every past held-out score is void. Do not edit
    # this test to make it pass; that is the exact thing the held-out set exists to prevent.
    held = [i for i in ("A01", "A03", "A10", "A14", "A21", "U06", "U01") if held_out_by_rule(i)]
    assert held == ["A03", "A10", "A14", "A21", "U06"]


def test_the_rule_depends_only_on_the_id():
    assert held_out_by_rule("X42") == held_out_by_rule("X42")


def test_about_a_fifth_of_ids_are_held_out():
    share = sum(held_out_by_rule(f"Q{n:04d}") for n in range(2000)) / 2000
    assert 0.17 < share < 0.23


# --- the field --------------------------------------------------------------------------------


def test_a_row_without_the_field_gets_the_rules_answer(tmp_path):
    qs = load_questions(write(tmp_path, [row("A01"), row("A03")]))
    assert [q.held_out for q in qs] == [False, True]


def test_a_matching_field_is_accepted(tmp_path):
    qs = load_questions(write(tmp_path, [row("A01", held_out=False), row("A03", held_out=True)]))
    assert [q.held_out for q in qs] == [False, True]


@pytest.mark.parametrize("qid, wrong", [("A01", True), ("A03", False)])
def test_a_hand_edited_field_is_refused_with_the_line_number(tmp_path, qid, wrong):
    with pytest.raises(QuestionError, match="held_out") as e:
        load_questions(write(tmp_path, [row(qid, held_out=wrong)]))
    assert "line 1" in str(e.value) and "rule" in str(e.value)


def test_the_field_must_be_true_or_false(tmp_path):
    with pytest.raises(QuestionError, match="held_out"):
        load_questions(write(tmp_path, [row("A01", held_out="no")]))


def test_the_committed_file_carries_the_field_on_every_row():
    """Run `python -m app.evals.holdout --write` after adding a question."""
    from pathlib import Path

    rows = [json.loads(x) for x in Path("evals/questions.jsonl").read_text("utf-8").splitlines()]
    assert all("held_out" in r for r in rows), "run: python -m app.evals.holdout --write"
    assert any(r["held_out"] for r in rows) and not all(r["held_out"] for r in rows)


def test_write_adds_the_field_and_a_second_run_changes_nothing(tmp_path):
    p = write(tmp_path, [row("A01"), row("A03")])
    assert write_flags(p) == 2  # rows changed
    first = p.read_bytes()
    assert [json.loads(x)["held_out"] for x in first.decode().splitlines()] == [False, True]
    assert write_flags(p) == 0 and p.read_bytes() == first


def test_write_refuses_a_file_it_cannot_read_instead_of_half_writing_it(tmp_path):
    p = tmp_path / "q.jsonl"
    p.write_text(json.dumps(row("A01")) + "\n{not json\n", encoding="utf-8")
    before = p.read_bytes()
    with pytest.raises(QuestionError, match="line 2"):
        write_flags(p)
    assert p.read_bytes() == before


# --- the report -------------------------------------------------------------------------------


def hit(path, score=0.8):
    return Hit("id", REPO, path, ("T", "S"), "https://x", "text", score)


def question(qid, kind="answerable"):
    sources = (Source(REPO, f"docs/{qid}.md"),) if kind == "answerable" else ()
    return Question(
        qid, kind, f"question {qid}?", sources, "g", "owner", held_out=held_out_by_rule(qid)
    )


QS = [
    question("A01"),
    question("A02"),
    question("A03"),
    question("A10"),
    question("U06", "unanswerable"),
]
# A03 and A10 are held out; the search finds the right document for A01 and A03 only.
FOUND = {"question A01?": "docs/A01.md", "question A03?": "docs/A03.md"}


def search(q):
    return [hit(FOUND.get(q, "docs/other.md"))]


def test_the_tuning_report_leaves_the_held_out_questions_out():
    tuning, held = evaluate_split(QS, search, k=5)
    assert {r.id for r in tuning.results} == {"A01", "A02"}
    assert {r.id for r in held.results} == {"A03", "A10", "U06"}
    assert tuning.recall == pytest.approx(0.5) and held.recall == pytest.approx(0.5)


def test_the_normal_output_names_no_held_out_question_and_shows_only_the_aggregate():
    tuning, held = evaluate_split(QS, search, k=5)
    text = render(tuning) + "\n" + render_held_out(held)
    for hidden in ("A03", "A10", "U06", "question A03?"):
        assert hidden not in text
    assert "held-out" in text and "1/2" in text and "50%" in text


def test_show_held_out_lists_each_question_for_the_final_run():
    _, held = evaluate_split(QS, search, k=5)
    text = render_held_out(held, show=True)
    assert "A03" in text and "found at rank 1" in text and "MISSED" in text


def test_the_best_score_range_for_a_refusal_threshold_comes_from_the_tuning_set_only():
    qs = [question("A01"), question("U06", "unanswerable")]  # U06 is held out
    tuning, held = evaluate_split(qs, lambda q: [hit("docs/x.md", score=0.5)], k=5)
    assert "unanswerable" not in render(tuning)
    assert "1 unanswerable" in render_held_out(held)


def test_a_set_with_no_held_out_questions_says_so_instead_of_crashing():
    tuning, held = evaluate_split([question("A01")], search, k=5)
    assert held.results == ()
    assert "none" in render_held_out(held)
