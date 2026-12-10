# Project brief: oncall-assistant

The single source of facts about this project for anything written about it
somewhere else: a resume, a portfolio page, a profile, a post, an interview
answer. **Last verified: 2026-11-29** for the items listed below (milestone M1
closed on 2026-11-23); everything else keeps its date.

Checked on 2026-12-09: the retrieval eval on the 100-question set (the official
`python -m app.evals` run on the pinned corpus, local embeddings, no model
called) and the question counts by author.

Checked on 2026-11-29: the 7-day results posted on demo #196, merged pull
requests, M2's issues, the latest CI run on `main`, and the public site's status
codes (GET only). The retrieval figures for the same-document rule were measured
on 2026-11-28 ([PR #76](https://github.com/Sandeep-RN/oncall-assistant/pull/76),
ADR 0004) and not re-run. **Not re-checked:** the corpus counts, the plain top-5
eval on the latest docs, the per-answer tokens and times, the x86 and first-run
node memory figures, the quota dry run, the token revoke drill, the database
permission checks, the cost, Groq's data terms, the live index, and `POST /ask`
(not called: it spends the provider's budget). The "Problems found and fixed"
rows were not re-read issue by issue.

## How to use this file

For a person, or for an AI assistant working in another project:

1. **Use only the facts and numbers in this file.** Each number has a source.
   Do not round up, combine numbers, or add a number that is not here.
2. **This is a personal project.** The README calls it a "mock customer
   engagement": the "customer" is the platform team of
   [oci-k8s-gitops-demo](https://github.com/Sandeep-RN/oci-k8s-gitops-demo),
   role-played by the author. Never describe it as work for a real customer
   or an employer, and never as production experience.
3. **Only milestone M1 is closed** (M2's issues are all closed, but the milestone
   is still open). Do not claim anything from M2 (eval scores
   in CI, SLOs, a dashboard, alerts), M3 (the live-state agent) or M4 under
   any bullet until that milestone closes. They are listed in "Not done". The
   retrieval figures in "Results" are offline runs, not a CI gate.
4. **Prefer the ready-made text** in "Ready to use" to writing new claims.
5. **Check the date above.** "What changes next" at the end says which lines
   to update when M2 to M4 close. If this file is more than a month old,
   read the [README](README.md) first.
6. **Ask the owner** for anything that is missing. Do not fill a gap by
   guessing.

## Summary

**One line.** An on-call assistant that answers questions about a real
platform's runbooks and decision records with cited answers, or says "I don't
know", running for free on that platform's own Kubernetes node.

**50 words.** A retrieval-augmented assistant (FastAPI, PostgreSQL with
pgvector, a local ONNX embedding model) that answers on-call questions from
the docs of a Kubernetes platform. Every answer cites its source
passage, or the assistant says "I don't know". It is delivered through the
platform's GitOps repo and runs inside a hard 1 GiB memory cap.

**150 words.** A personal project, set up as a mock customer engagement: the
"customer" is the platform team of my own Kubernetes project, and its
documents are real. An on-call engineer asks a question in plain language and
gets a short answer that cites the exact runbook or decision record, or "I
don't know". Retrieval uses a local embedding model on ONNX Runtime and
pgvector; one OpenAI-compatible call to gpt-oss-120b on Groq's free tier
writes the answer, and the app turns any answer without a valid citation into
a refusal. The assistant ships the way the platform's own service does: a
Trivy-gated multi-arch image (the node is arm64) pushed to GHCR, and a tag-bump
pull request that ArgoCD deploys. It shares one free node with a live site,
inside a 1 GiB cap, and has a daily token budget, saved answers
for when the free tier runs out, and a read-only database role.

## Status

Live at <https://ask.sandeeprn.in> since 2026-11-22
([demo #195](https://github.com/Sandeep-RN/oci-k8s-gitops-demo/issues/195)).
Milestone **M1 MVP closed on 2026-11-23** (12 issues closed, 0 open; its
target date was 2026-12-09). M2 "Evals and SLOs" is open (target 2026-12-23):
on 2026-11-29 it had 7 closed issues and 1 open,
[#14](https://github.com/Sandeep-RN/oncall-assistant/issues/14) (grow the eval
set). The closed ones include docs, corpus, security and one retrieval fix
([#74](https://github.com/Sandeep-RN/oncall-assistant/issues/74)). Closed issues
there do not mean an M2 result exists. On 2026-12-09 the eval set reached 100
questions (see "Results"), and #14 was closed the same day (2026-12-09). All of
M2's issues are closed; the milestone itself is still open.
[M3 Agent](https://github.com/Sandeep-RN/oncall-assistant/milestone/3) (target
2027-01-06, one issue so far: #98, the retrieval gap) and
[M4 Reliability and handover](https://github.com/Sandeep-RN/oncall-assistant/milestone/4)
(about 2027-01-20; its one issue so far,
[#59](https://github.com/Sandeep-RN/oncall-assistant/issues/59) Dependabot, is
closed and delivers none of the milestone's four items) are open milestones from
the [customer brief](docs/customer-brief.md).

The target dates here are the customer brief's. The due date that GitHub shows on
each [milestone](https://github.com/Sandeep-RN/oncall-assistant/milestones) is
one day earlier (12-08, 12-22, 01-05, 01-19; read 2026-11-26), probably a time
zone effect of how it was set. Quote the target date and say "target".

## Facts

| | |
|---|---|
| Name | oncall-assistant |
| Kind | Personal project, set up as a mock customer engagement (the author role-plays the customer). One person: design, decisions, build, operation |
| Period | From 2026-11-21 (first commit); M1 done 2026-11-23 |
| Repo (public) | <https://github.com/Sandeep-RN/oncall-assistant>; its manifests are in the platform's [gitops repo](https://github.com/Sandeep-RN/oci-k8s-gitops-demo-gitops) (`apps/oncall-assistant`) |
| Live URL | <https://ask.sandeeprn.in> (a one-file question page at `/`, `POST /ask`, `GET /saved`, `/healthz`; the framework's `/docs` is off, [#47](https://github.com/Sandeep-RN/oncall-assistant/issues/47)). Checked 2026-11-29: `/`, `/saved` and `/healthz` answered 200; `/docs`, `/redoc` and `/openapi.json` 404. On 2026-11-26 the served page was identical to `app/static/index.html` on `main`, and `/saved` returned the repo's five answers |
| On the page (since 2026-11-23) | Header links to the platform site <https://demo.sandeeprn.in> and to this repo; a "Built with" row of 8 text badges (FastAPI + Python, ONNX Runtime embeddings, Postgres + pgvector, Groq, k3s on OCI, Argo CD, Traefik, Sealed Secrets), each a link to an ADR, a source file or this brief; and a line naming the 1 GiB / 1 CPU cap with a link to ADR 0025 ([PR #67](https://github.com/Sandeep-RN/oncall-assistant/pull/67), [PR #69](https://github.com/Sandeep-RN/oncall-assistant/pull/69)). The platform's home page links back to the assistant (checked 2026-11-26) |
| What it answers from | The Markdown docs of the three platform repos. **Pinned corpus** (the eval and the saved answers, `corpus-lock.json`): 50 documents, 297 passages ([PR #51](https://github.com/Sandeep-RN/oncall-assistant/pull/51); rebuilt 2026-11-26, same counts). **The live index is not pinned:** a nightly run follows each repo's head ([ADR 0003](docs/adr/0003-saved-answers-on-capacity-limits-and-a-daily-budget.md), point 2). Built from the heads on 2026-11-26 (demo 3bafb88, app cdb2cba, gitops 7a6a99d) the corpus had 53 documents and 316 passages; this was computed off the cluster with the repo's corpus code, not read from the live index |
| Model | gpt-oss-120b. In the cluster through **Groq's free tier**; development and evals use a separate key (KodeKey) that never reaches the cluster ([ADR 0002](docs/adr/0002-cite-or-refuse-one-openai-compatible-call.md), [CLAUDE.md](CLAUDE.md)). CI calls no model today: the workflows use no provider key (checked 2026-11-26) |
| Embeddings | `BAAI/bge-small-en-v1.5`, fp32 ONNX, 384 dimensions, run locally; no embedding API ([ADR 0001](docs/adr/0001-local-onnx-embeddings-on-python-314.md)) |
| Hosting | A second tenant on the platform's single k3s node, inside a ResourceQuota of 1 GiB of memory limits and 1 CPU ([platform ADR 0025](https://github.com/Sandeep-RN/oci-k8s-gitops-demo/blob/main/docs/adr/0025-second-application-on-the-node-inside-a-hard-cap.md)). Checked on the live node on 2026-11-22 and 2026-11-29 ([demo #196](https://github.com/Sandeep-RN/oci-k8s-gitops-demo/issues/196#issuecomment-7259413198), closed) |
| Size of the work | On 2026-11-29: 32 merged pull requests in this repo, 1 of them from Dependabot (`gh pr list --state merged`), 4 app ADRs, 279 tests passing ([CI run on `main` at 77d674e](https://github.com/Sandeep-RN/oncall-assistant/actions/runs/46135801754), 2026-11-28) |
| Cost | No infrastructure cost: it runs on the platform's existing free node and Groq's free tier (README, customer brief "Costs nothing to run"). Stated 2026-11-23; no bill was checked since |
| Built with | An AI coding assistant, Claude Code. See "How it was built" |

**Tools, by layer** (use these exact names for skills and tags):

| Layer | Tools |
|---|---|
| Application | Python 3.14, FastAPI, Starlette, uvicorn, httpx, pytest, ruff |
| Retrieval | ONNX Runtime, Hugging Face `tokenizers`, NumPy, `BAAI/bge-small-en-v1.5`, PostgreSQL with pgvector, psycopg, psycopg-pool |
| LLM | gpt-oss-120b on Groq (free tier) through the OpenAI-compatible chat completions API, no SDK; KodeKey for development and evals |
| CI/CD | GitHub Actions, Docker Buildx (multi-arch: amd64 and arm64), Trivy, GHCR, gitleaks, pre-commit |
| Platform (gitops repo) | k3s, ArgoCD (own AppProject), Kustomize, Sealed Secrets, Traefik, cert-manager, Let's Encrypt, external-dns, ResourceQuota, LimitRange, PriorityClass, CronJob |
| Practice | ADRs, issue-first milestones, an eval set written before the answering code, test-first, a customer brief with success criteria |

## Results

Every row has a source.

| What was tested | Result | Source |
|---|---|---|
| Retrieval on the 100-question set, **pinned corpus** (demo 5ff5840, app 41911a5, gitops 4786429), official run 2026-12-09, no model called | 100 questions: 73 answerable, 27 unanswerable. 39 were drafted by Claude from the documents (the v0 set), 19 written blind by a subagent with no access to the documents, 42 by the owner in their own words. The normal report has 87 questions (62 answerable); 13 (11 answerable) are held out and scored on their own line. **Plain top 5:** 39 of 62 (63%) in the normal report, 10 of 11 (91%) held out, 49 of 73 (67%) whole set. **With the app's rule (top 5 plus up to 3 same-document sections):** 40 of 62 (65%), 10 of 11 (91%), 50 of 73 (68%). Below the 90% target. No code, corpus pin or ranking changed since the v0 rows: the figure fell because the questions changed. Nothing was tuned on these 100 questions. One held-out question is about 9 points | [PR #94](https://github.com/Sandeep-RN/oncall-assistant/pull/94), [#95](https://github.com/Sandeep-RN/oncall-assistant/pull/95), [#96](https://github.com/Sandeep-RN/oncall-assistant/pull/96), [#97](https://github.com/Sandeep-RN/oncall-assistant/pull/97), [README "Score history"](README.md#score-history) |
| Where the misses are, same run (the app's rule) | 22 of the 62 normal answerable questions miss. The right section first ranks 6th to 8th for 6 of them, 9th to 10th for 2 (A05 and A08, accepted as known misses by the owner on 2026-12-09, with written reasons), 11th to 20th for 6, and beyond 20th for 8. Held-out: 1 miss of 11 (not named here). Each label names one or two sections, so a miss may have another passage that also answers | [README "Known misses"](README.md#known-misses), [#14 diagnosis](https://github.com/Sandeep-RN/oncall-assistant/issues/14#issuecomment-7527602725) |
| What was tried to close the gap, whole set | 12 retrieval variants (the list fixed in advance) and plain top K; none adopted. Largest normal gain: hybrid keyword ranking, +6 (46 of 62), which lost 3 of 11 held-out questions. Plain top 10: 48 of 62 (77%) at 1.82 times the passages, and 14 misses remain. A re-ranker was not measured: a second model does not fit the 1 GiB cap ([platform ADR 0025](https://github.com/Sandeep-RN/oci-k8s-gitops-demo/blob/main/docs/adr/0025-second-application-on-the-node-inside-a-hard-cap.md)). Answer quality is not measured | [#14 full-set measurement](https://github.com/Sandeep-RN/oncall-assistant/issues/14#issuecomment-7529440067) |
| v0 set (39 questions, all drafted by Claude from the documents): plain top-5 retrieval, **pinned corpus** | 25 of 28 answerable questions (89%) had the right passage in the top 5; target 90%. Same score and same three misses after the corpus pin moved. Re-run 2026-11-26: 25 of 28, same misses (A01, A05, A08) | [PR #13](https://github.com/Sandeep-RN/oncall-assistant/pull/13), [PR #51](https://github.com/Sandeep-RN/oncall-assistant/pull/51), re-run below |
| What the model is given since 2026-11-28 (top 5, plus up to 3 more sections of a document that holds at least 4 of those 5), same v0 set | **Pinned corpus:** the right passage was among those given for 26 of 28 answerable questions, against 25 with the plain top 5; the gain is A01 (rank 7) and no question was lost. The rule fires on 7 of the 28. On the docs at each repo's head, off the cluster: 25 of 28 against 24. Average prompt about 5% longer. The rule was designed after seeing A01 | [PR #76](https://github.com/Sandeep-RN/oncall-assistant/pull/76), [ADR 0004](docs/adr/0004-same-document-expansion-of-retrieved-passages.md) |
| Plain top 5 on the docs at each repo's head, 2026-11-26 | 24 of 28 (86%): one more miss (A06, whose expected document is the platform's `PROJECT_BRIEF.md`; why it now misses was not looked into). One run, off the cluster. The live index follows the heads, so this is the nearer figure for what the live site read on that date; quote it only with the date and the same limits as the v0 figures | re-run below |
| Can a similarity score decide "I don't know"? | No: on the v0 set, best-passage scores were 0.62 to 0.85 for answerable questions and 0.62 to 0.78 for unanswerable ones; the ranges overlap (same ranges in both runs of 2026-11-26). On the 100-question set (2026-12-09, normal report, 25 unanswerable questions): unanswerable 0.59 to 0.78, answerable lowest 0.57; still overlapping | [ADR 0002](docs/adr/0002-cite-or-refuse-one-openai-compatible-call.md), [PR #13](https://github.com/Sandeep-RN/oncall-assistant/pull/13), re-run below |
| Live smoke check of cited answers | Both providers, 5 eval questions: 3 answered with the expected document cited, 2 refused (10 of 10). Five questions are a smoke check, not a result | [PR #16](https://github.com/Sandeep-RN/oncall-assistant/pull/16) |
| Cost of one answer | 2.0 to 2.5K prompt tokens and 25 to 240 completion tokens; generation 0.5 to 1.3 s, retrieval 0.1 to 0.2 s (5 questions, before the same-document rule). Groq's free tier allows 8K tokens a minute (read 2026-11-28): about 3 answers a minute, 2 when the rule adds passages | [ADR 0002](docs/adr/0002-cite-or-refuse-one-openai-compatible-call.md), [README](README.md) "Daily budget and demo tokens" |
| Indexing memory, container test on x86 | Before the batching fix: OOM-killed at a 384Mi limit, 435 MiB peak without a limit. After (fixed lengths plus a token budget): 247 MiB. Full index of 285 passages, laptop Docker | [ADR 0001](docs/adr/0001-local-onnx-embeddings-on-python-314.md), [#19](https://github.com/Sandeep-RN/oncall-assistant/issues/19) |
| Memory on the arm64 node, one run | First index run on the node (286 passages, 7 min 4 s): index Job working set 271 MiB of 384 MiB, app pod 247 MiB of 320 MiB (not the x86 test's 247 MiB, which is the index Job), Postgres 34 MiB of 256 MiB; no restarts, no OOM kills | [demo #196](https://github.com/Sandeep-RN/oci-k8s-gitops-demo/issues/196#issuecomment-7076495326) (comment of 2026-11-22) |
| Hard cap on the live node, single checks | A pod that would take memory limits over the 1 GiB quota was refused on a server-side dry run (128Mi refused with 960Mi in use; 64Mi passed). All four pods run at priority -100 and QoS Burstable | [demo #196](https://github.com/Sandeep-RN/oci-k8s-gitops-demo/issues/196#issuecomment-7076495326) (comment of 2026-11-22, items 1 to 3) |
| Memory over 7 days on the node (2026-11-22 07:30Z to 11-29 07:30Z) | Peak working set, 30 s samples: app 257.6 MiB of 320 MiB, index Job 306.4 MiB of 384 MiB, Postgres 46.3 MiB of 256 MiB; no restarts, no OOM kills. Whole node at peak: 4711 MiB of 11925 MiB | [demo #196](https://github.com/Sandeep-RN/oci-k8s-gitops-demo/issues/196#issuecomment-7259413198) |
| The live site beside the assistant, same 7 days | No SLO burn-rate or probe alert; 20,160 probe samples with no failure; no redirect 5xx. Nearly all traffic was the in-cluster probe | [demo #196](https://github.com/Sandeep-RN/oci-k8s-gitops-demo/issues/196#issuecomment-7259413198) |
| Edge errors during deploys, same 7 days | About 18 edge 503s, each within about a minute of an assistant pod roll (attributed by timing). No alert fired; the edge 5xx alert once stayed pending for about 9 of the 10 minutes it needs | [demo #196](https://github.com/Sandeep-RN/oci-k8s-gitops-demo/issues/196#issuecomment-7259413198) |
| Delivery path | The first CI run that tried to push failed on a read-only token; its re-run opened the tag-bump pull request in the gitops repo, which auto-merged ([gitops #79](https://github.com/Sandeep-RN/oci-k8s-gitops-demo-gitops/pull/79)). ArgoCD deploys each bump | [#32](https://github.com/Sandeep-RN/oncall-assistant/issues/32), gitops #79 |
| Demo token revoke | A token added or revoked by a merge works with no restart, 1 to 5 minutes after the merge (ArgoCD sync, then the mount refresh in 3 to 16 s); a revoked token then got a 401. Four merges | [ADR 0003](docs/adr/0003-saved-answers-on-capacity-limits-and-a-daily-budget.md), [demo #218](https://github.com/Sandeep-RN/oci-k8s-gitops-demo/issues/218) |
| Least-privilege database role | The app role can write one table only, and only inside an explicit read-write transaction; a CI step tries the permissions on a real Postgres (26 checks) | [demo #207](https://github.com/Sandeep-RN/oci-k8s-gitops-demo/issues/207), [#33](https://github.com/Sandeep-RN/oncall-assistant/issues/33) |
| Saved answers reviewed by a person | Of 5 model-drafted saved answers, 2 had a sentence their own valid citation did not support; both were trimmed by hand | [ADR 0003](docs/adr/0003-saved-answers-on-capacity-limits-and-a-daily-budget.md), [#40](https://github.com/Sandeep-RN/oncall-assistant/issues/40) |

"Re-run below" is a check of 2026-11-26 on a laptop (`python:3.14-slim`
container, x86): the repo's own corpus, embedding and scoring code, with the
exact cosine search done in memory instead of in pgvector (the app's search is
also an exact scan). It reproduced the pinned result of PR #51. No model was
called. It has no pull request or CI run behind it; to repeat it in the repo's
own way, index a corpus and run `python -m app.evals` (README, "Evals").

How to quote these honestly:

- **"Mock customer engagement" means a personal project.** The customer is
  role-played by the author. The documents and the platform are real.
- **The retrieval score may be quoted only with its limits**, and never as an
  answer quality score: it is the share of answerable questions whose right
  section was among the passages the model would be given, and says nothing
  about whether the answers are good. Quote the plain top 5 as the headline:
  "Top-5 retrieval found the right section for 63% of answerable questions
  (39 of 62) on a 100-question set, 42 of them written by the owner in their own
  words and 19 written blind, and for 10 of 11 on a small held-out part; below
  its 90% target". Never "63% accuracy", never "63% of answers are correct",
  and never drop "below its 90% target". The scores belong to the pinned
  corpus: never present them as the score of today's live index.
- **The held-out 10 of 11 is never quoted on its own.** It is 11 questions, so
  one question is about 9 points, and 4 of the 11 come from the v0 set, which
  was seen while A01 was fixed. Quote it only beside the normal-report figure,
  as above. Do not name a held-out question.
- **65% (40 of 62) is not a top-5 score** and does not meet the customer
  brief's "top 5" target. Quote it only as: "40 of 62 had the right passage
  among those given to the model (top 5 plus up to 3 from the same document)".
  The rule behind it was designed after seeing a miss on the v0 set. Never
  "65% accuracy" or "65% top-5".
- **To say why the figure fell, compare like with like** (whole sets, same
  retrieval): plain top 5, 25 of 28 (89%) on the v0 set and 49 of 73 (67%) on
  the 100 questions; with the rule, 26 of 28 (93%) and 50 of 73 (68%). Never put
  93% next to 65%: the first is a whole set, the second the normal report. Give
  the reason: the v0 questions were drafted by Claude from the documents and
  were flattering; no code changed. The v0 figures (89%, 93%) are history, never
  the system's score.
- **Document and passage counts are the pinned corpus's.** Say "pinned", or use
  the dated head counts. Never present 50 and 297 as the size of the live
  index.
- **Answer quality is not measured.** Whether each claim is supported by its
  citation is the M2 answer eval. The 10 of 10 is a five-question smoke check.
- **Keep the memory numbers apart.** There are two different "247 MiB"
  figures. (1) Index Job, x86 container test on a laptop (ADR 0001, #19):
  435 MiB before the batching fix (OOM-killed at 384Mi), 247 MiB after.
  (2) App pod, arm64 node, first index run (demo #196, 2026-11-22): 247 MiB
  working set; the index Job's was 271 MiB in that run. The 7-day peaks are
  higher (app 257.6, index Job 306.4). Always name the pod, the setup and the
  period next to the number. Do not write "cut memory from 435 to 271 MiB".
- **ADR 0025 may be called verified, for what demo #196 checked:** the priority
  class and QoS, a quota refusal on a server-side dry run, memory within each
  budget line, and the link shortener's SLO unaffected for 7 days. Never say it
  was load-tested or proven under node memory pressure: neither was tried, and
  nearly all traffic in those 7 days was the in-cluster probe.
- **Image size is not quoted.** Leave it out of the brief and everything
  written from it.
- **Trivy scans both platforms before the push**
  ([demo #293](https://github.com/Sandeep-RN/oci-k8s-gitops-demo/issues/293)).
  CI builds the amd64 and arm64 images locally and scans each one (HIGH and
  CRITICAL with a fix) before anything is pushed; on `main` a further step fails
  the job, so no tag bump, if the pushed platforms or layer digests differ from
  the scanned ones (`.github/workflows/ci.yml`). Quote it as how the pipeline
  works. Images built before this change had only their amd64 build scanned, so
  say the running arm64 image was scanned only if you can point to the passing
  `main` run that built it. The container smoke test still runs amd64 only.
- **The model is gpt-oss-120b on Groq's free tier** in the cluster. Do not
  name any other provider or model for the live site.
- **There is no SLO, dashboard or alert yet.** The 99% availability and 8 s
  latency targets in the customer brief are targets for M2, not results.

## Decisions and why

| Decision | Why | ADR |
|---|---|---|
| Local ONNX embeddings (bge-small), no PyTorch, Python 3.14 | No embedding API and no cost; PyTorch does not fit the memory budget; ONNX Runtime had no Python 3.15 wheels | [0001](docs/adr/0001-local-onnx-embeddings-on-python-314.md) |
| Refusal comes from the model citing or not, checked by the app; not from a score | Similarity ranges of answerable and unanswerable questions overlap; an answer with no valid citation becomes a refusal | [0002](docs/adr/0002-cite-or-refuse-one-openai-compatible-call.md) |
| One plain OpenAI-compatible call, explicit timeouts, no retries | A retry breaks the 8 s latency target and a 429 means wait | [0002](docs/adr/0002-cite-or-refuse-one-openai-compatible-call.md) |
| Capacity limits answer 200 with a labelled saved answer; faults stay 503 | If every failure fell back to a saved answer, the availability target could never burn | [0003](docs/adr/0003-saved-answers-on-capacity-limits-and-a-daily-budget.md) |
| Saved answers matched by exact text, never by similarity | A wrong saved answer shown with confidence is worse than none | [0003](docs/adr/0003-saved-answers-on-capacity-limits-and-a-daily-budget.md) |
| When at least 4 of the top 5 passages share a document, send up to 3 more of its sections | The section with the answer can rank just outside the top 5; sending 10 scored higher at about 1.9 times the prompt | [0004](docs/adr/0004-same-document-expansion-of-retrieved-passages.md) |
| A daily token budget in Postgres: one writable table, read-only default kept on | It must survive restarts; widening the role by one table keeps the lock on the index | [0003](docs/adr/0003-saved-answers-on-capacity-limits-and-a-daily-budget.md) |
| Demo tokens stored only as SHA-256 hashes, one file per token | Add or revoke by a merge, with no restart and no re-sealing of other tokens | [0003](docs/adr/0003-saved-answers-on-capacity-limits-and-a-daily-budget.md) |
| A second tenant on the node inside a hard cap, guardrails owned by the platform | There is no second free VM; the cap, not priority, protects the live site. Checked in demo #196 | [platform 0025](https://github.com/Sandeep-RN/oci-k8s-gitops-demo/blob/main/docs/adr/0025-second-application-on-the-node-inside-a-hard-cap.md) |

All app ADRs: [docs/adr/README.md](docs/adr/README.md).

## Problems found and fixed

Each one happened. The `post-idea` issue has the detail.

| Problem | Cause | Fix |
|---|---|---|
| The index Job was OOM-killed at 384Mi ([#19](https://github.com/Sandeep-RN/oncall-assistant/issues/19)) | Padding each batch to its longest text gave ONNX Runtime a new input shape almost every batch | Fixed input lengths plus a token budget: 247 MiB in the same x86 container test |
| No similarity threshold could decide "I don't know" ([#20](https://github.com/Sandeep-RN/oncall-assistant/issues/20)) | The score ranges overlap | The model cites or refuses; the app checks the citations |
| pgvector needs a superuser, and a superuser can run shell commands ([#21](https://github.com/Sandeep-RN/oncall-assistant/issues/21)) | pgvector is not a trusted extension | Three roles: admin creates the extension, the indexer is not a superuser, the app is read-only |
| The repo could not use Python 3.15 ([#22](https://github.com/Sandeep-RN/oncall-assistant/issues/22)) | ONNX Runtime had no 3.15 wheels | Python 3.14, moved on purpose later. Dependabot's [PR #61](https://github.com/Sandeep-RN/oncall-assistant/pull/61) to 3.15 is the signal: on 2026-11-26 it was open with a failing image build ([#65](https://github.com/Sandeep-RN/oncall-assistant/issues/65)) |
| Two correct answers became refusals ([#23](https://github.com/Sandeep-RN/oncall-assistant/issues/23)) | The model cited with fullwidth brackets, which the parser did not read | The parser accepts both styles; the two real replies are tests |
| The first real question got a 500 ([#24](https://github.com/Sandeep-RN/oncall-assistant/issues/24), [#18](https://github.com/Sandeep-RN/oncall-assistant/issues/18)) | A database error from the search was not caught | A clean 503 `index_unavailable` |
| A down database still made visitors wait before the 503 ([#31](https://github.com/Sandeep-RN/oncall-assistant/issues/31)) | The connection pool had no timeout | A 3 s pool timeout (`app/main.py`) |
| A log line passed its test and never appeared in the pod ([#29](https://github.com/Sandeep-RN/oncall-assistant/issues/29)) | The app never configured logging; `caplog` hid it | Logging set on the app's own logger, tested in a fresh interpreter |
| A telemetry warning printed before the opt-out could run ([#30](https://github.com/Sandeep-RN/oncall-assistant/issues/30)) | It fires at import | Measured with `strace`: no network calls; CI embeds with `--network none` |
| CI was green and had never been allowed to push ([#32](https://github.com/Sandeep-RN/oncall-assistant/issues/32)) | The token was read-only; checkout passed because the repo is public | Contents and Pull requests set to write; the re-run opened the bump |
| An answer named a file with invisible hyphens ([#39](https://github.com/Sandeep-RN/oncall-assistant/issues/39)) | The model wrote non-breaking hyphens | Lookalike characters are replaced; a test checks the shipped file |
| Answers with valid citations still made unsupported claims ([#40](https://github.com/Sandeep-RN/oncall-assistant/issues/40)) | A citation check proves a citation exists, not that it supports the claim | A person reads each saved answer beside its passages |
| The page's own example question got a cited but wrong answer ([#74](https://github.com/Sandeep-RN/oncall-assistant/issues/74)) | The section with the first step ranked 10th to 11th; the model got 5 | Same-document expansion (ADR 0004); checked live once on 2026-11-28 |
| A public API console nobody wrote ([#49](https://github.com/Sandeep-RN/oncall-assistant/issues/49)) | The framework's default `/docs`, outside the page's security policy | Off unless an environment variable is set to `1` |

Design decisions logged as post ideas, not bugs: the availability split
([#34](https://github.com/Sandeep-RN/oncall-assistant/issues/34)), exact-match
saved answers ([#35](https://github.com/Sandeep-RN/oncall-assistant/issues/35)),
one writable table ([#33](https://github.com/Sandeep-RN/oncall-assistant/issues/33)),
a real-browser check of the page's security policy (it passed,
[#37](https://github.com/Sandeep-RN/oncall-assistant/issues/37)), and two
gotchas from the revoke drill ([#52](https://github.com/Sandeep-RN/oncall-assistant/issues/52),
[#53](https://github.com/Sandeep-RN/oncall-assistant/issues/53)).

## Not done

Do not claim any of these.

- **M2 Evals and SLOs (still open):** retrieval score as a CI gate, the answer
  eval (are claims supported by their citations, refusal rate), the 99%
  availability and 8 s latency SLOs, a dashboard and alerts. The 100-question
  set exists (see "Results"), but
  [#14](https://github.com/Sandeep-RN/oncall-assistant/issues/14) closed on
  2026-12-09; new questions go into the fresh batch in #98. Closing the retrieval gap is
  [#98](https://github.com/Sandeep-RN/oncall-assistant/issues/98), open in M3.
- **M3 Agent:** read-only live-state tools (alerts, application health, pod
  events) behind the token, and the NetworkPolicy that limits egress.
- **M4 Reliability and handover:** logs, a handover runbook, a demo video, a
  write-up.
- **Load and memory-pressure testing** of the shared node.
- **Answer quality.** Not measured beyond a five-question smoke check.
- **High availability.** One replica on one node; each deploy is a short gap.
- **Backups of the index.** The database is a cache rebuilt from public docs,
  by design.

## How it was built

Built from 2026-11-21 with an AI coding assistant (Claude Code). The
assistant wrote much of the code, tests and CI, drafted 39 of the 100 eval
questions (and had a subagent with no access to the documents write 19 more),
and wrote first drafts of the docs and ADRs. The owner wrote the other 42
questions in their own words, made the decisions, accepted the questions Claude
wrote, read every saved answer beside its passages, ran or
supervised every live check, and reviewed and merged the pull requests. The
[CLAUDE.md](CLAUDE.md) file is the instructions given to the assistant.

When this project is described anywhere, say this plainly if asked. The skill
shown is deciding, measuring and verifying, not typing code.

## Ready to use

### Resume bullets

Pick three to five. Do not merge two bullets into one bigger claim.

- Built a retrieval-augmented on-call assistant (FastAPI, PostgreSQL with
  pgvector, local ONNX embeddings) that answers from a platform's runbooks and
  decision records with cited answers, or says "I don't know" when no valid
  citation backs the answer.
- Delivered it through the platform's GitOps repo like any other service: a
  Trivy gate before anything is pushed, a multi-arch (amd64 and arm64) image on
  GHCR, and a tag-bump pull request that ArgoCD deploys.
- Fixed an out-of-memory kill in the embedding job by changing the batching to
  a few fixed input shapes with a token budget: in an x86 container test,
  peak memory fell from 435 MiB (OOM-killed at a 384Mi limit) to 247 MiB.
- Kept a free-tier LLM demo honest under load: a daily token budget in
  Postgres, labelled saved answers when capacity runs out, and real faults
  still returned as errors, kept apart from capacity limits.
- Gave the app a least-privilege database role: read-only by default, with one
  writable table for the token budget, checked in CI against a real Postgres.

### Portfolio card

```yaml
title: "On-call Assistant: Cited Answers over Runbooks (RAG)"
description: "A personal project: an assistant that answers on-call questions from a real platform's runbooks and decision records with cited answers or 'I don't know', running on that platform's free Kubernetes node inside a hard 1 GiB cap, delivered by GitOps."
tags: ["RAG", "Python", "FastAPI", "pgvector", "ONNX Runtime", "LLM", "Kubernetes", "ArgoCD", "GitHub Actions"]
status: "in progress"   # M1 done 2026-11-23; M2 to M4 open
date: "2026-11"
github: "https://github.com/Sandeep-RN/oncall-assistant"
live: "https://ask.sandeeprn.in"
```

### Short texts

**Two sentences.** I built an on-call assistant that answers questions about
my Kubernetes platform's runbooks and decision records, citing the exact
section or saying "I don't know". It runs for free on that platform's own
node, stays inside a hard memory cap, and ships through the same
GitOps pipeline as the platform's service.

**Profile line.** On-call RAG assistant: cited answers or "I don't know" over
real runbooks, on a free k3s node via ArgoCD. Live at ask.sandeeprn.in.

**Project description (about 100 words).** A personal project, set up as a
mock customer engagement with my own platform team as the customer. The
assistant answers on-call questions from the public docs of my Kubernetes
platform. A local embedding model on ONNX Runtime and pgvector find the closest
passages, gpt-oss-120b on Groq's free tier writes a short answer, and the
app turns any answer without a valid citation into "I don't know". It ships
through a Trivy gate, GHCR and a tag-bump pull request to ArgoCD, and shares one
free node with a live site, inside a 1 GiB cap. The answer eval
and SLOs are the next milestone.

### Diagram in plain ASCII

```
  Visitor --HTTPS--> Traefik (rate limit) --> app (FastAPI, ONNX embeddings)
                                                 |            |
                                     top 5 (+ up to 3)     one call
                                                 v            v
                                  Postgres + pgvector     Groq free tier
                                  (index, token ledger)   (gpt-oss-120b)
                                                 ^
                       nightly index CronJob ----+---- public docs of the
                                                       three platform repos

  merge --> GitHub Actions (test, build + Trivy on amd64 and arm64) --> GHCR
                 |
                 +--> tag-bump PR in the gitops repo --> ArgoCD --> the node
```

## Links

- Live: <https://ask.sandeeprn.in>
- The platform it runs on and answers about: <https://demo.sandeeprn.in> (linked both ways)
- Start here: [README](README.md), then the [customer brief](docs/customer-brief.md)
- Decisions: [docs/adr/README.md](docs/adr/README.md) and platform
  [ADR 0025](https://github.com/Sandeep-RN/oci-k8s-gitops-demo/blob/main/docs/adr/0025-second-application-on-the-node-inside-a-hard-cap.md)
- Milestones: <https://github.com/Sandeep-RN/oncall-assistant/milestones>
- Write-ups of the problems, as issues: [label `post-idea`](https://github.com/Sandeep-RN/oncall-assistant/issues?q=label%3Apost-idea)
- The platform's own brief: [oci-k8s-gitops-demo PROJECT_BRIEF.md](https://github.com/Sandeep-RN/oci-k8s-gitops-demo/blob/main/PROJECT_BRIEF.md)

## What changes next

Update this file, then everything written from it, when these close:

| When | Change |
|---|---|
| M2 Evals and SLOs closes (target 2026-12-23; GitHub shows 12-22) | "Results": the answer eval; the 7-day availability and latency figures as measured (the 100-question retrieval score is already in "Results" since 2026-12-09: re-measure it only after a change to the corpus pin, the splitter, the query or the ranking). A bullet for the CI eval gate, SLOs and alerts may be added. Remove M2 from "Not done" |
| [M3 Agent](https://github.com/Sandeep-RN/oncall-assistant/milestone/3) closes (target 2027-01-06) | "Facts" and a bullet for the read-only live-state tools and the egress NetworkPolicy. Remove M3 from "Not done" |
| [M4 Reliability and handover](https://github.com/Sandeep-RN/oncall-assistant/milestone/4) closes (about 2027-01-20) | Links to the demo video and the write-up; the portfolio card's `status` becomes `"done"` |
