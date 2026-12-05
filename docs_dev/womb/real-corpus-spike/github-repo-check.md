# GitHub repo check — kingcinder/LLM-Finetuning-DATA

Date: 2026-12-02 · Agent: github-repo-check subagent · Prompted by Dither: "what about here?"

## Access

- Path used: GitHub connector (`/opt/hatch/bin/github`, official MCP server), account
  **kingcinder** (default, OAuth connected). Repo reads succeeded on the first try.
- Repo facts (search_repositories): **public**, created 2026-10-23T15:18:38Z, last update
  2026-10-26T01:31:31Z, default branch `main`, not a fork, not archived.
- Branches: **only `main`** (HEAD `4fae872b2b5c41729541bf1a65da34ffe3a338d5`).
  Releases: **none**. Tags: **none**.
- History: 80 commits, 2026-10-23 → 2026-10-26, all Courtroom Genie relay traffic
  ("Relay preflighted … request" / "Relay recovered … output"). No commit message mentions
  registry, .db, SFT, export, audit, or sqlite. Nothing was ever committed and later removed
  that the history hints at — the repo was a relay channel from birth.
- Whole-repo size: ~9.4 MB. No Git LFS pointers, no `.gitattributes`, no large files anywhere.

## Full inventory (default branch, walked directory by directory)

Root contains exactly one entry: `relays/`. `relays/` contains exactly one entry:
`courtroom-genie/`. `relays/courtroom-genie/` contains **79 files, 9,380,516 bytes total**,
in three shapes:

| Shape | Count | What it is |
|---|---|---|
| `*-response.json` | 36 | ChatGPT verdict batches (see verification below) |
| `*-combined.md` | 33 | The relay *requests*: frozen labeling policy + 50 passage records each |
| `*.txt` (part-NN-of-07) | 10 | Two requests (followup parts 07, 08) split into 7 chunks each for the chat composer limit |

File series present:
- `chatgpt-stratified-150-part01..03` — response.json only (50 verdicts each)
- `stratified-150-followup-part07, part08` — response.json + split .txt requests
- `chatgpt-stratified-150-followup-part09..16` — combined.md + response.json (50 each)
- `chatgpt-stratified-150-followup-tail20` — combined.md + response.json (20)
- `chatgpt-stratified-continuation-part01..22` — combined.md + response.json (50 each)
- `chatgpt-stratified-continuation-part23, part24` — combined.md (request) only, **no response**

Absent by name and by content search: any `*.db` / `*.sqlite`, any `*.jsonl`, any
`dataset_builds/` tree, any export manifest, any `labels_audit*`, any README.
(Code search via the connector returned 0 hits for `wa-appellate`, `genie-registry`,
`labels_audit`, and the tier string — with `incomplete_results: true`, so the directory
walk above, not the search index, is the authority. The walk is exhaustive: 79/79 files.)

## Candidate verification — the response.json verdicts

All 36 response files were downloaded (raw URLs work; repo is public) and parsed:

- **1,770 verdicts total, 1,770 unique passage_ids, 1,770 unique source_ids** (`op:<id>`).
- Every verdict carries: `passage_id`, `source_id`, `label`, `speaker`, `direction`,
  `confidence`, `evidence` (exact substring), `rationale`, `rejected_alternatives`,
  `ambiguities`.
- Label distribution (all within the 8-role vocabulary of wa-appellate-rhetorical-role-v1):
  HOLDING 695 · PROCEDURAL_HISTORY 364 · FACTS 223 · BACKGROUND 166 · ORDER 107 ·
  ANALYSIS 103 · STANDARD_OF_REVIEW 100 · OTHER 12.
- **Tier string `ai_adjudicated_candidate_not_human_gold` appears in 0 of 36 files** —
  and in 0 sampled combined.md / .txt files. No tier field exists in the verdict schema.
- The requests themselves state what these are, verbatim from a combined.md header:
  *"Candidate annotation only; not human-adjudicated gold/silver and not an accuracy
  evaluation."* Parent sample named in the headers: `train-risk-review-1000-v1`,
  train split only. Each combined.md also records its batch's INPUT SHA-256.

## Verdicts per target

| Sought | Found? | Evidence |
|---|---|---|
| Healthy `genie-registry.db` | **No** | No .db/.sqlite anywhere; repo is 9.4 MB total vs a 29 GB registry |
| SFT export with actual rows | **No** | No .jsonl, no SFT-format file; exports were never committed |
| `labels_audit.jsonl` with content | **No** | No such file in any directory, branch, or release (only branch is main; no releases/tags) |
| The 1,185 resolved rows | **No** | The resolved set is a registry-side adjudication product; nothing in the repo carries its tier, its count, or its format |
| Related corpus material | **Yes — upstream feedstock** | 1,770 ChatGPT candidate verdicts + the full passage texts and frozen policy in the combined requests |

## Bottom line

The resolved set is **not** in this repo. What is here is arguably the next best thing for
the regeneration path: the complete ChatGPT candidate-labeling relay archive — 1,770
unique passage verdicts with rationales and rejected alternatives, plus the passage texts
themselves in the request files, each batch hash-pinned by its INPUT SHA-256. That is
1,770 of the "proposals" a regeneration would adjudicate from, preserved off-machine,
public, and intact — more verdicts than the 1,185-row resolved target, in candidate tier,
exactly as their own headers declare.

## Download plan (if the parent wants the feedstock pulled)

Total payload is ~9.4 MB — no clone-size concern. A shallow clone of `main` or a tarball
of `relays/courtroom-genie/` gets everything in one step; the 36 response.json files alone
(~1.1 MB) carry all 1,770 verdicts. Nothing was downloaded into the workspace by this
check beyond analysis samples in /tmp; pulling the archive into the corpus workspace is
the parent's call.
