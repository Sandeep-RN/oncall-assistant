# Your questions for the eval set (template and rules)

> **Status 2026-12-10:** issue #14 closed on 2026-12-09 with 100 questions (73 answerable,
> 27 unanswerable). Counts below that say "39" describe the file when this template was written.
> New questions now go into the fresh batch tracked in
> [#98](https://github.com/Sandeep-RN/oncall-assistant/issues/98); the rules and format still apply.

Written for the owner, who adds questions to `evals/questions.jsonl`. This was issue
[#14](https://github.com/Sandeep-RN/oncall-assistant/issues/14); the file is the fixed question set the
assistant is scored on.

## Why your own questions matter

The 39 questions in the file at the time were written by Claude from the documents, so they use the documents' own
words and are easier than a real 3 a.m. question. A score on them is flattering. Questions in **your**
words, written the way you would type them at 3 a.m. with an alert open, are the ones that tell the
truth. So the target is:

| What | Target |
|---|---|
| Questions in total | about **100** (the file had 39 when this was written; 100 on 2026-12-09) |
| Written by you (`"author": "owner"`) | **at least a third**: 34 or more of 100 |
| Unanswerable (the documents do not cover it) | **a quarter to a third**: 25 to 33 of 100 |

`python -m app.evals.validate` prints where you stand against these numbers every time you run it.

## How to write a good question

1. **Write the question before you open the documents.** If you copy their wording the question is
   easy, and easy questions hide problems. Typos, half sentences and vague wording are fine: that is
   what a real question looks like ("where do alerts go", "why is kubectl dead after rebuild").
2. **Write what you would really ask**, one thing per question. 3 to 500 characters.
3. **Mix the kinds.**
   - *Answerable*: the documents do hold the answer. Name the document (and the section if you know).
   - *Unanswerable*: it sounds like something the documents would cover, but they do not (a different
     tool, a person to call, a number nobody wrote down). The right answer is "I don't know". Check by
     searching the three repos' Markdown for the key words before you call it unanswerable. A good one
     is a plausible trap, not an absurd one ("what is the capital of France" tests nothing).
4. **Include a few from real life.** When a real alert or a real "where is this written?" comes up, add
   it the same day (also in #98's batch).

## The format

One JSON object per line, appended to the end of `evals/questions.jsonl`. Use ids that start with `OA`
(answerable) or `OU` (unanswerable) and a number, so yours are easy to tell from Claude's `A01`...`U11`:
`OA01`, `OA02`, ..., `OU01`, ...

An answerable question:

```json
{"id": "OA01", "kind": "answerable", "question": "alerts firing but nobody got pinged, where do they go?", "sources": [{"repo": "Sandeep-RN/oci-k8s-gitops-demo", "path": "docs/runbooks/access.md", "heading": "Discord webhook for alerts"}], "gist": "Alertmanager posts to a Discord channel through a webhook sealed in a SealedSecret.", "author": "owner"}
```

An unanswerable one (no sources, `gist` is `null`):

```json
{"id": "OU01", "kind": "unanswerable", "question": "who do I phone when the node is down at night?", "sources": [], "gist": null, "author": "owner"}
```

| Field | What to put |
|---|---|
| `id` | Unique. `OA` + number or `OU` + number. |
| `kind` | `"answerable"` or `"unanswerable"`. |
| `question` | Your words, 3 to 500 characters. |
| `sources` | Answerable: one or more places the answer is. Unanswerable: exactly `[]`. |
| `sources[].repo` | One of `Sandeep-RN/oci-k8s-gitops-demo`, `Sandeep-RN/oci-k8s-gitops-demo-app`, `Sandeep-RN/oci-k8s-gitops-demo-gitops`. |
| `sources[].path` | The Markdown file in that repo, for example `docs/runbooks/access.md`. |
| `sources[].heading` | Optional. The section that holds the answer. It only has to **start with** the heading's text (case ignored). Leave it out if any part of the document is a right answer. |
| `gist` | Answerable: one or two sentences saying what a right answer contains. Unanswerable: `null`. |
| `author` | `"owner"` for everything you write. **This field is how your share is counted.** |
| `held_out` | You do not write this. See below. |

If the right answer is in two documents, list both in `sources`; either one counts as a hit.

Heading tip: the heading must be one that is a heading of at least 40 words of text. A very short
section is folded into the next one by the splitter and cannot be matched. The label check (below)
tells you if that happens.

## The rule you must keep

**A question is never edited to make it pass.** If the assistant misses your question, that is the
information, not a mistake to repair. The only reason to change an existing question is that its
**expected source is wrong** (you pointed at the wrong document, or the document was renamed), and then
the pull request says why. If a miss makes you want to rephrase the question, add a *second* question
instead and keep both.

## The held-out part (nothing for you to decide)

About one question in five is automatically held out: kept out of the normal report, scored on its own
line, so changes to the assistant cannot be fitted to it. Which ones is decided by a fixed rule on the
id, not by you or by Claude. After you add questions, run `--write` (below) and the field is filled in.
Do not edit it by hand: the loader refuses a value that breaks the rule.

## Adding questions: three commands, then a pull request

From the repo root, in Git Bash (use `.venv/bin/python` on Linux or macOS):

```bash
# 1. Is the format right? Offline, instant, shows ALL problems at once and your progress.
.venv/Scripts/python -m app.evals.validate

# 2. Write the held_out field on the new rows (the rule decides, you don't).
.venv/Scripts/python -m app.evals.holdout --write

# 3. Does every source (repo, path, heading) really exist in the documents? Needs the network.
.venv/Scripts/python -m app.evals.labels
```

Then open a pull request with the new lines. Do not run the answer-quality eval or anything that spends
model tokens just to check a question: the retrieval score needs none
(`python -m app.evals`, see the README, "Evals").

## Checklist before you open the pull request

- [ ] `author` is `"owner"` on every line you wrote
- [ ] Validator: `0 errors`
- [ ] `holdout --write` run; the diff only adds lines (and `"held_out"` on the new ones)
- [ ] Label check passes (every source exists)
- [ ] No existing question was changed to make it pass; if one was, the pull request says why
- [ ] Each unanswerable question was checked by searching the documents
