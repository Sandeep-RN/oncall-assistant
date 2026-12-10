# oncall-assistant

An on-call assistant for a platform team: ask a question in plain language and
get a short answer that cites the exact runbook or decision record it came
from, or "I don't know" when the documents do not cover it.

This is a **mock customer engagement**. The "customer" is the platform team of
[oci-k8s-gitops-demo](https://github.com/Sandeep-RN/oci-k8s-gitops-demo),
role-played by the author; its documents and its single-node k3s platform are
real and public. The assistant is deployed onto that platform through its
GitOps repository, inside a hard resource cap, at no infrastructure cost.

**Status (2026-12-10):** milestone M1 MVP closed on 2026-11-23 (target was 2026-12-09). The M2 eval
work is done: the 100-question eval set was finished on 2026-12-09 (see [Score history](#score-history)).
Next is M3, starting with [#98](https://github.com/Sandeep-RN/oncall-assistant/issues/98). The assistant is
deployed at https://ask.sandeeprn.in through the platform's GitOps repository. Done: the corpus,
local embeddings and the pgvector index ([ADR 0001](docs/adr/0001-local-onnx-embeddings-on-python-314.md)),
`POST /ask` with cited answers or a refusal ([ADR 0002](docs/adr/0002-cite-or-refuse-one-openai-compatible-call.md)),
the retrieval eval (current score in [Score history](#score-history)), the container image on GHCR,
a one-file question page at `/` that shows every failure the edge or the app can send, and saved
answers when the free model tier is at its limit, and a daily token budget with demo tokens that lift
the public share ([ADR 0003](docs/adr/0003-saved-answers-on-capacity-limits-and-a-daily-budget.md)).

- [Customer brief](docs/customer-brief.md): problem, users, constraints, success criteria, delivery
- [Project brief](PROJECT_BRIEF.md): the facts and numbers, with sources, for anything written about this project
- [Glossary](GLOSSARY.md): the terms used in this repo and its issues
- [Issues and milestones](https://github.com/Sandeep-RN/oncall-assistant/milestones): app work
- [Platform side](https://github.com/Sandeep-RN/oci-k8s-gitops-demo/milestone/6): ADR 0025 and the gitops manifests

## Develop

Python **3.14** (not 3.15: ONNX Runtime has no 3.15 wheels yet, [ADR 0001](docs/adr/0001-local-onnx-embeddings-on-python-314.md)).

```bash
py -3.14 -m venv .venv && .venv/Scripts/python -m pip install -r requirements-dev.txt   # Linux/macOS: python3.14, .venv/bin/
.venv/Scripts/python -m app.embed.download        # the pinned model, about 130 MB, sha256 checked; once
docker compose up -d db                           # Postgres with pgvector on 127.0.0.1:5433
PGHOST=localhost PGPORT=5433 PGUSER=postgres PGDATABASE=postgres .venv/Scripts/python -m pytest -q
.venv/Scripts/ruff check . && .venv/Scripts/ruff format --check .
pip install pre-commit && pre-commit install      # gitleaks runs before every commit
```

Without the database or the model, those tests skip locally; CI provides both and fails on any skip.
Rules for contributors and agents: [CLAUDE.md](CLAUDE.md).

## Corpus

The assistant answers from the Markdown files of the three platform repos
(`app/corpus/sources.py` lists them; agent-instruction files are left out).

```bash
.venv/Scripts/python -m app.corpus                  # uses the commits pinned in corpus-lock.json
.venv/Scripts/python -m app.corpus --update-lock    # pin each repo's current head first
```

Each file is split at headings (levels 1 to 3) into passages of about 40 to 350 words. Code blocks
and tables are never cut. Every passage carries its repo, path, heading path, a permalink to the
heading at the pinned commit (the citation link) and the hash of its file. Output: `data/corpus.jsonl`
(git-ignored).

## Index

```bash
PGHOST=localhost PGPORT=5433 PGUSER=postgres PGDATABASE=postgres .venv/Scripts/python -m app.index
```

One run fetches each repo's current head (or `--lock corpus-lock.json` for the pinned commits),
embeds only new or changed files with the local model and writes them to Postgres with pgvector,
in one transaction under an advisory lock. Exit codes: 0 done, 1 a problem to look at, 2 another
run is in progress. Full run on the current corpus, in an x86 container test on a laptop: peak
memory 247 MiB ([ADR 0001](docs/adr/0001-local-onnx-embeddings-on-python-314.md)). On the arm64 node, held at its CPU
limit, the first full run took 7 min 4 s with a working set of 271 MiB, measured once
([demo #196](https://github.com/Sandeep-RN/oci-k8s-gitops-demo/issues/196)).

## Evals

`evals/questions.jsonl` is the fixed question set: answerable questions with the document (and
section) that holds the answer, and unanswerable ones the documents must not be able to answer.
Format and validation: `app/evals/questions.py`.

```bash
PGHOST=localhost PGPORT=5433 PGUSER=postgres PGDATABASE=postgres .venv/Scripts/python -m app.evals
.venv/Scripts/python -m app.evals --min-recall 0.9      # exit 1 below the target (the M2 CI gate)
.venv/Scripts/python -m app.evals --show-held-out       # the final run only: name the held-out questions
.venv/Scripts/python -m app.evals.holdout --write       # after adding a question: write its held_out field
```

The set has 100 questions (73 answerable, 27 unanswerable), by author:

- **39 drafted by Claude from the documents** and accepted by the owner (the v0 set: A01 to A28,
  U01 to U11). They were written with the answer section in view, so they are easier than real
  on-call questions and a good score on them was flattering.
- **19 written blind** (A29 to A42, U12 to U16): a subagent with no access to the documents wrote
  candidates, then each was classified by searching the pinned documents.
- **42 by the owner**, in their own words (`OA` and `OU` ids).

The set only grows: new questions, especially the owner's own, are added with their `author`.
Rules: a question is never edited to make it pass; it is changed only when its
expected source is wrong, with the reason in the pull request. Three labels were widened after the
first run (A09, A13, A24) once the other passages were checked to hold the answer too.

**Keep the labels true.** `python -m app.evals.labels` checks that every expected source (repo, path,
heading) of every question exists in the corpus at the commits in `corpus-lock.json`, using the
scorer's own matching rule, and exits 1 naming the question and the nearest real headings if not. CI
runs it on every pull request, so a renamed heading fails loudly instead of silently turning a question
into a miss. Moving the pin (`--update-lock`) is when it matters most: run it before opening that PR.

**Adding questions.** The target was about 100 questions, at least a third written by the owner
(`"author": "owner"`) and a quarter to a third unanswerable; the set reached it on 2026-12-09 (42
by the owner, 27 unanswerable). The format, how to write a good question
and the three commands to run are in [evals/owner-questions-template.md](evals/owner-questions-template.md).
`python -m app.evals.validate` checks the file's format (all problems at once, with line numbers) and
prints the progress toward that target; CI runs the same check in the test suite.

**Held-out questions.** About one question in five is held out: it is kept out of the normal report
(per-question lines, the best-score ranges a refusal threshold is chosen from, and the `--min-recall`
gate) and scored on its own line, which gives the count and the recall but names no question. The
choice is a fixed rule on the question's id (`held_out_by_rule` in `app/evals/questions.py`: SHA-256
of a fixed salt and the id, modulo 5), never by hand: each row carries `"held_out": true|false` and
the loader refuses a value that breaks the rule, so a question can neither be moved in or out to
improve a score nor reshuffled when questions are added. `--show-held-out` names them, for the final
run only. The held-out part is now 13 questions (11 answerable, 2 unanswerable). Two honest limits:
5 of the 13 (4 answerable) come from the v0 questions, which were all seen while the first retrieval
fixes were made (A01, #76), so that part is only as blind as the discipline from now on; and with 11
answerable questions one miss moves the held-out recall by about 9 points. The split is meant for
the questions added after v0.

This scores retrieval only, with no model calls and no cost: for each answerable question, is a
passage from the right document and section among the passages the model would get? That is the
top 5, plus up to 3 more sections when 4 of the 5 share a document
([ADR 0004](docs/adr/0004-same-document-expansion-of-retrieved-passages.md)); `--no-same-document`
scores the plain top 5. It also prints the best-passage score
of every question, because a refusal threshold has to be chosen from those ranges. Needs the index
(`python -m app.index`).

### Score history

One row per measurement, so the effect of every change is visible. Retrieval only: no model calls, no
cost. Commits are the short SHAs in `corpus-lock.json` (demo / app / gitops). Recall is the share of
answerable questions whose right passage was among those the model would be given; "top 5" is the
plain top 5 and "top 5 + same document" adds the sections ADR 0004 adds (the app's rule, so not
strictly a top-5 score). From 2026-12-08 the recall column is the normal report, which leaves the
held-out questions out; the held-out column is their own line. Rows before that had no split.

| Date | What changed | Corpus commits | Questions (answerable) | Retrieval | Recall | Held-out recall |
|---|---|---|---|---|---|---|
| 2026-11-21 | First run, set v0 ([#13](https://github.com/Sandeep-RN/oncall-assistant/pull/13)) | `2d70125` / `89f2586` / `6947c6d` | 39 (28) | top 5 | 25/28 = 89% | n/a, no split yet |
| 2026-11-23 | Corpus pin moved ([#51](https://github.com/Sandeep-RN/oncall-assistant/pull/51)) | `5ff5840` / `41911a5` / `4786429` | 39 (28) | top 5 | 25/28 = 89% | n/a, no split yet |
| 2026-11-28 | Same-document rule, same pin ([#76](https://github.com/Sandeep-RN/oncall-assistant/pull/76), [ADR 0004](docs/adr/0004-same-document-expansion-of-retrieved-passages.md)) | `5ff5840` / `41911a5` / `4786429` | 39 (28) | top 5 + same document | 26/28 = 93% | n/a, no split yet |
| 2026-12-08 | Held-out split added; nothing else changed | `5ff5840` / `41911a5` / `4786429` | 39 (28): 35 normal (24), 5 held out (4) | top 5 | 21/24 = 88% | 4/4 = 100% |
| 2026-12-08 | Same run, with the app's rule | `5ff5840` / `41911a5` / `4786429` | 39 (28): 35 normal (24), 5 held out (4) | top 5 + same document | 22/24 = 92% | 4/4 = 100% |
| 2026-12-09 | Set grows to 100 questions ([#94](https://github.com/Sandeep-RN/oncall-assistant/pull/94), [#95](https://github.com/Sandeep-RN/oncall-assistant/pull/95), [#96](https://github.com/Sandeep-RN/oncall-assistant/pull/96), [#97](https://github.com/Sandeep-RN/oncall-assistant/pull/97)); nothing else changed | `5ff5840` / `41911a5` / `4786429` | 100 (73): 87 normal (62), 13 held out (11) | top 5 | 39/62 = 63% | 10/11 = 91% |
| 2026-12-09 | Same run, with the app's rule | `5ff5840` / `41911a5` / `4786429` | 100 (73): 87 normal (62), 13 held out (11) | top 5 + same document | 40/62 = 65% | 10/11 = 91% |

Reading the last two rows: the whole set is 49/73 = 67% (top 5) and 50/73 = 68% (with the rule),
down from 26/28 = 93% on the 39 v0 questions. No code, corpus pin, splitter, query or ranking
changed between the rows; only the questions did. The v0 questions were written from the documents,
so they were flattering. The 61 new ones are the owner's words (42) or were written blind (19), and
the retrieval finds their sections less often. The figure fell because the measurement got more
honest, not because the system got worse. The held-out part is 11 answerable questions, so one
miss is about 9 points (see [Held-out questions](#evals)). The 22 misses of the normal report are
broken down in [Known misses](#known-misses). Add a row after any change to the corpus pin, the splitter, the
query or the ranking, with the numbers of `python -m app.evals` run on the pinned corpus
(`python -m app.index --lock corpus-lock.json` first).

### Known misses

Measured on 2026-12-09 on the pinned corpus, with the app's rule: 22 of the 62 answerable questions
in the normal report miss. The table says where the right section first ranks (the model is given
the top 5, plus up to 3 more sections from the same document).

| Right section's first rank | Misses |
|---|---|
| 6 to 8 | 6 |
| 9 to 10 | 2 (A05 and A08, accepted below) |
| 11 to 20 | 6 |
| beyond 20 | 8 |

Held-out: 1 miss of 11, beyond rank 10 (a count only; held-out questions are not named).

**A05 and A08 are accepted as known misses** (owner, 2026-12-09), with no change to the code, the
corpus or the labels; the written reasons are in the
[diagnosis](https://github.com/Sandeep-RN/oncall-assistant/issues/14#issuecomment-7527602725).

- **A05** (where Prometheus alerts go, and how that was set up): the question is vague, the top 5 hold
  the "where" half (the architecture diagram), and no variant that kept the rest of the set intact
  moved the how-to section into the top 5. The label is not wrong and is not widened to pass.
- **A08** (what must be restored after a rebuild, and why): it competes with A15 for the same ten
  rebuild passages, so every variant that lifted it pushed another question out. The one lever that
  works, a larger K (9 to 10), costs 1.7 to 1.9x the passages on every answer. The cost of accepting
  is real: a live answer gets "restore the sealing key" but not the reason.

**Not fixed by a larger K.** Plain top 10 gives 48/62 = 77% at 1.82x the passages, and 14 misses
remain. Twelve variants were tried on the whole set (a list fixed in advance), and none was adopted.
Hybrid keyword ranking gave +6 on the normal report (46/62) but lost 3 of the 11 held-out questions,
and its fused scores are not cosine similarities, so the best-passage score ranges a refusal threshold
is chosen from would no longer apply.
A re-ranker was not measured: a second model does not fit the pod's memory
([ADR 0025](https://github.com/Sandeep-RN/oci-k8s-gitops-demo/blob/main/docs/adr/0025-second-application-on-the-node-inside-a-hard-cap.md)).
The table of all variants is in the
[full-set measurement](https://github.com/Sandeep-RN/oncall-assistant/issues/14#issuecomment-7529440067).

**Labels are narrow.** Each answerable question names one or two sections, so a miss may have another
passage that also answers it. A label is changed only when its expected source is wrong, with the
reason in the pull request, never to make a question pass.

Nothing was tuned on these 100 questions; closing the retrieval gap is
[#98](https://github.com/Sandeep-RN/oncall-assistant/issues/98) (M3), to be measured on questions
nobody has tuned against.

**Not measured:** whether the answers are good (that needs a model; this scores only whether the
right section is among the passages the model is given), and a re-ranker.

## Ask

`POST /ask` with `{"question": "..."}` (3 to 500 characters) answers from the top 5 passages (up to 8, ADR 0004),
citing them as `[n]`, or says "I don't know" ([ADR 0002](docs/adr/0002-cite-or-refuse-one-openai-compatible-call.md)):

| Response | Meaning |
|---|---|
| 200 `kind: live` | an answer with `citations` (URL at the pinned commit, repo, path, section) |
| 200 `kind: refusal` | the documents do not answer it (`reason: model`), or the model cited nothing (`uncited`) |
| 401 `kind: unauthorized` | the `X-Demo-Token` header holds a token that matches none (never treated as a visitor) |
| 200 `kind: saved` | a capacity limit (the daily budget is spent, the provider's 429, or two answers already running): the `saved` answers, and `match` says which one is the visitor's own question, if any ([ADR 0003](docs/adr/0003-saved-answers-on-capacity-limits-and-a-daily-budget.md)) |
| 503 `kind: unavailable` | a fault: timeout, provider error, bad reply, database unavailable, or not configured; `notice` says which |

Every live answer carries `timings_ms` and `tokens`. Logs keep a hash and the length of the question,
never its text. `GET /saved` lists the saved answers (no database or key needed) and `GET /` is the
question page. FastAPI's `/docs`, `/redoc` and `/openapi.json` are not served; set
`ONCALL_ENABLE_API_DOCS=1` to turn them on locally (issue #47: `/docs` loads script from a CDN,
outside the page's CSP).

## Daily budget and demo tokens

Groq's free tier for `openai/gpt-oss-120b` allows, for everyone together (read in the Groq console
on 2026-11-28): 30 requests a minute, 1K requests a day, **8K tokens a minute** and 200K tokens a
day. An answer takes about 2 to 3K tokens, so the per-minute token limit is the first one reached:
about 3 answers a minute, 2 when the same-document rule adds passages (ADR 0004). A 429 from it
gives the saved answers. For the daily limit the assistant
counts tokens (not calls) in Postgres, in one small table, `llm_usage` ([ADR 0003](docs/adr/0003-saved-answers-on-capacity-limits-and-a-daily-budget.md)).
Visitors may use `PUBLIC_SHARE_PCT` (70%) of `DAILY_TOKENS_TOTAL`; when it is spent they get the
saved answers, and the check comes before the embedding, so a spent budget costs nothing. A **demo
token** (`X-Demo-Token`, or the "I have a demo token" box on the page) lifts the public share for its
holder: it may use what is left of the day's total. It does not lift the provider's own per-minute
limit or the edge's per-client limit. The day is a UTC day (Groq documents no daily reset time).

The app role is read-only; it writes only that table, and only inside an explicit
`SET TRANSACTION READ WRITE` (the platform repo grants it, and runs the same rules on a real Postgres
in CI). The cluster holds only the SHA-256 of each token, one file per token in `DEMO_TOKEN_DIR`;
a token added or revoked works with no restart, 1 to 5 minutes after the merge (ArgoCD syncs, then
the kubelet refreshes the mount within 3 to 16 s; measured in demo #218). A broken ledger never stops
an answer (it is logged as `budget_error`); a database that is down fails at once with a 503.

## Saved answers

Five pre-written answers in `app/saved/answers.json`, shown, clearly labelled, when the free model
tier is at its limit. They are drafted by the real pipeline over the pinned corpus, then read by a
person next to the passages they cite; the file's `note` says what was trimmed. Rebuild after the
corpus pin moves (a test fails until you do), then re-review the diff:

```bash
PGHOST=localhost PGPORT=5433 PGUSER=postgres PGDATABASE=postgres \
  .venv/Scripts/python -m app.index --lock corpus-lock.json   # the pinned corpus, not each repo's head
LLM_PROVIDER=kodekey PGHOST=localhost PGPORT=5433 PGUSER=postgres PGDATABASE=postgres \
  .venv/Scripts/python -m app.saved.build
```

```bash
# The development key from .env (git-ignored), laptop only; the cluster uses Groq.
set -a; . ./.env; set +a
LLM_PROVIDER=kodekey PGHOST=localhost PGPORT=5433 PGUSER=postgres PGDATABASE=postgres \
  .venv/Scripts/python -m app.answer "How do I roll back a bad deploy?"
```
