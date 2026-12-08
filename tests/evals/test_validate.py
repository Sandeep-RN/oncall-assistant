"""The question-file validator: instant, complete feedback for someone typing JSON by hand.

It must report EVERY problem in one run (not stop at the first), with the line number and the id,
and it must tell progress toward the target (100 questions, a third the owner's, a quarter to a
third unanswerable) without failing the file for being short: the set only grows.
"""

import json

import pytest

from app.evals.questions import held_out_by_rule
from app.evals.validate import main, progress, validate

REPO = "Sandeep-RN/oci-k8s-gitops-demo"


def ans(qid="A01", **over):
    row = {
        "id": qid,
        "kind": "answerable",
        "question": f"how do I deal with thing {qid}?",
        "sources": [{"repo": REPO, "path": "docs/a.md", "heading": "Triage"}],
        "gist": "what a right answer says",
        "author": "owner",
        "held_out": held_out_by_rule(qid),
    }
    return row | over


def unans(qid="U01", **over):
    row = {
        "id": qid,
        "kind": "unanswerable",
        "question": f"what is the secret of {qid}?",
        "sources": [],
        "gist": None,
        "author": "owner",
        "held_out": held_out_by_rule(qid),
    }
    return row | over


def write(tmp_path, rows):
    p = tmp_path / "q.jsonl"
    lines = [r if isinstance(r, str) else json.dumps(r) for r in rows]
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def errors(tmp_path, rows):
    issues, _ = validate(write(tmp_path, rows))
    return [i for i in issues if i.level == "error"]


def messages(issues):
    return " | ".join(f"line {i.line} {i.qid}: {i.message}" for i in issues)


def test_a_good_file_has_no_errors(tmp_path):
    assert errors(tmp_path, [ans("A01"), unans("U01")]) == []


def test_every_problem_is_reported_in_one_run_with_its_line_number_and_id(tmp_path):
    rows = [ans("A01", question="x"), ans("A02"), ans("A03", sources=[]), unans("U01", gist="g")]
    found = errors(tmp_path, rows)
    assert [(i.line, i.qid) for i in found] == [(1, "A01"), (3, "A03"), (4, "U01")]


def test_bad_json_names_the_line_and_the_run_goes_on(tmp_path):
    found = errors(tmp_path, [ans("A01"), "{not json", ans("A03", sources=[])])
    assert [i.line for i in found] == [2, 3]
    assert "JSON" in found[0].message


def test_an_unknown_field_is_an_error_with_a_suggestion(tmp_path):
    found = errors(tmp_path, [{**ans(), "sourcs": []}, {**ans("A02"), "heldout": True}])
    assert "sourcs" in found[0].message and "did you mean" in found[0].message
    assert "sources" in found[0].message and "held_out" in found[1].message


def test_the_author_is_required_and_an_unusual_one_is_only_a_warning(tmp_path):
    rows = [ans("A01", author=""), {k: v for k, v in ans("A02").items() if k != "author"}]
    assert len(errors(tmp_path, rows)) == 2
    issues, _ = validate(write(tmp_path, [ans("A03", author="someone")]))
    assert [i.level for i in issues] == ["warning"] and "owner" in issues[0].message


@pytest.mark.parametrize("text", ["ab", "x" * 501, "   ", None, 7])
def test_the_question_length_matches_the_ask_limit(tmp_path, text):
    assert len(errors(tmp_path, [ans(question=text)])) == 1


def test_duplicate_ids_and_duplicate_question_text_are_errors(tmp_path):
    found = errors(tmp_path, [ans("A01"), ans("A01", question="another?"), ans("A02")])
    assert len(found) == 1 and "duplicate id" in found[0].message
    same = ans("A03", question="Same question?"), ans("A04", question="same  question? ")
    assert "same question as" in messages(errors(tmp_path, list(same)))


@pytest.mark.parametrize(
    "row, word",
    [
        (ans(sources=[]), "source"),
        (ans(gist=""), "gist"),
        (ans(gist=None), "gist"),
        (unans(sources=[{"repo": REPO, "path": "docs/a.md"}]), "unanswerable"),
        (unans(gist="something"), "gist"),
        (ans(kind="maybe"), "kind"),
    ],
)
def test_answerable_needs_sources_and_a_gist_unanswerable_needs_neither(tmp_path, row, word):
    assert word in messages(errors(tmp_path, [row]))


@pytest.mark.parametrize(
    "source, word",
    [
        ({"repo": "someone/else", "path": "docs/a.md"}, "repo"),
        ({"repo": REPO, "path": "docs/a.txt"}, ".md"),
        ({"repo": REPO, "path": "docs/a.md", "heading": "  "}, "heading"),
        ({"repo": REPO, "path": "docs/a.md", "heading": "T", "page": 3}, "page"),
        ({"path": "docs/a.md"}, "repo"),
        ("docs/a.md", "object"),
    ],
)
def test_a_source_needs_a_known_repo_a_markdown_path_and_only_known_keys(tmp_path, source, word):
    assert word in messages(errors(tmp_path, [ans(sources=[source])]))


def test_a_held_out_value_that_breaks_the_rule_is_an_error_but_a_missing_one_is_a_warning(tmp_path):
    wrong = ans("A03", held_out=not held_out_by_rule("A03"))
    assert "held_out" in messages(errors(tmp_path, [wrong]))
    missing = {k: v for k, v in ans("A01").items() if k != "held_out"}
    issues, _ = validate(write(tmp_path, [missing]))
    assert [i.level for i in issues] == ["warning"] and "holdout --write" in issues[0].message


# --- progress ---------------------------------------------------------------------------------


def test_progress_counts_the_owners_share_and_the_unanswerable_share(tmp_path):
    rows = [ans("A01", author="claude"), ans("A02"), unans("U01"), unans("U02", author="claude")]
    _, parsed = validate(write(tmp_path, rows))
    text = "\n".join(progress(parsed))
    assert "4 questions" in text and "of 100" in text
    assert "owner 2" in text and "need 32 more" in text  # a third of 100 is 34
    assert "unanswerable 2" in text and "50%" in text and "above" in text


def test_progress_says_when_the_unanswerable_share_is_in_range(tmp_path):
    rows = [ans(f"A{n:02d}") for n in range(3)] + [unans("U01")]  # 1 of 4 = 25%
    _, parsed = validate(write(tmp_path, rows))
    assert "in range" in "\n".join(progress(parsed))


# --- the command line -------------------------------------------------------------------------


def test_exit_codes(tmp_path, capsys):
    good = write(tmp_path, [ans("A01")])
    assert main(["--file", str(good)]) == 0
    assert "0 errors" in capsys.readouterr().out
    bad = write(tmp_path, [ans("A01", sources=[])])
    assert main(["--file", str(bad)]) == 1
    assert "line 1" in capsys.readouterr().err
    assert main(["--file", str(tmp_path / "missing.jsonl")]) == 2


def test_a_short_file_is_not_an_error(tmp_path):
    assert main(["--file", str(write(tmp_path, [ans("A01")]))]) == 0


def test_the_committed_file_has_no_errors():
    """The same check the owner runs, so a bad edit fails in CI too."""
    from pathlib import Path

    issues, _ = validate(Path("evals/questions.jsonl"))
    assert [i for i in issues if i.level == "error"] == []


def test_the_examples_in_the_owner_template_pass_the_validator(tmp_path):
    """The owner copies from the template; a wrong example would teach the error."""
    import re
    from pathlib import Path

    text = Path("evals/owner-questions-template.md").read_text(encoding="utf-8")
    examples = re.findall(r"```json\n(.+?)\n```", text, flags=re.S)
    assert len(examples) == 2
    issues, parsed = validate(write(tmp_path, examples))
    assert [i for i in issues if i.level == "error"] == []
    assert [r["kind"] for r in parsed] == ["answerable", "unanswerable"]
    assert all(r["author"] == "owner" for r in parsed)
