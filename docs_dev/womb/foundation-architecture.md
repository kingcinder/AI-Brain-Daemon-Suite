# Foundation Class — Growth-First Architecture

> Womb plan Task 7 (design record) + Addendum A Task 7B Step 3 (the
> harness-in-the-architecture amendment). The config schema that
> encodes these decisions is `skills/womb-memory/foundation/config-schema.json`;
> the validator is `foundation/validate_config.py`. Changing a
> decision here requires amending the plan, not just the code.

Dither's brief (2026-12-01, binding): *"one with few parameters to
start, but one uniquely designed to grow"* — and (Addendum A) growth
is automatic under a signed policy, experiences integrate through
the placenta, and the harness is realised **within the structure of
the LLM itself**.

## Decisions

### Block structure — one repeated pre-norm block

A single pre-norm decoder block (attention + MLP), weight-untied
across layers but structurally identical everywhere. No heterogeneous
layer types anywhere in the stack.
**Growth consequence:** depth growth is appending/inserting copies
of one known block; there is exactly one block shape to verify,
widen, and test.

### Width growth — d_ff and module ranks, Net2Net-exact

Width growth widens the MLP intermediate width (`d_ff`) and the
organ-module ranks: replicate units per a recorded replication map,
divide outgoing weights by replication count, so the widened net
computes the identical function at the expansion point.
The residual-stream width (`d_model`) is deliberately **not** a
growth dimension in this design: LayerNorm statistics over a
replicated residual stream are not exactly preserved, and
preservation here is an exactness bar (`max_logit_diff < 1e-4`,
Task 8), not a vibe. A function-preserving `d_model` widening
operator is designed-for future work, named honestly as not built.
**Growth consequence:** `widen` events change `d_ff` (and module
ranks via `grow_modules`); `d_model` changes only at a seed.

### Depth growth — identity-initialised insertion

New blocks are inserted with zero-initialised output projections
(attention out-projection and MLP down-projection), so each inserted
block computes the identity map and the deeper net is functionally
identical to its parent before training resumes (progressive
stacking family).
**Growth consequence:** `deepen` events may insert blocks at any
recorded position; preservation is verified numerically before a
single training step is allowed (Task 9 gate).

### Vocabulary — fixed at 32,768, forever

Byte-level BPE trained once, at the final target size of 32,768,
before the seed is trained. The seed uses the full embedding table
from birth (untrained rows are inert, not a cap).
**Growth consequence:** no growth event ever touches the tokenizer
or the vocabulary; the validator rejects any non-fixture config
whose `vocab_size` is not 32,768.

### Positions — RoPE

Rotary position embeddings, no learned absolute position table;
context length is a config value (NTK-aware scaling is the
contract-set mechanism for context growth), never an architectural
ceiling.
**Growth consequence:** context can grow by contract amendment
alone; a config naming learned/absolute positions is invalid.

### Why function-preserving growth is the core mechanism

The child starts life *as* the parent, so every growth claim is
measurable: preservation is verified numerically at the expansion
point (Task 8, `max_logit_diff < 1e-4`, fp32, eval mode, ≥256
probes, with a train-mode negative control proving the protocol's
eval step is load-bearing), and improvement is measured against the
parent's own sealed score (Task 9). Nothing about growth is
asserted; all of it is measured or it did not happen.

## The honest scale ladder

Targets are contract-set numbers, re-derived at execution time from
the live GPU, never faked. Token targets follow the ~20
tokens/param compute-optimal reference, discounted honestly for a
corpus the placenta must actually be able to supply.

The envelope verdicts in this table are pre-ROCm design estimates, not
measured ROCm permissions. In particular, fp16, gradient checkpointing,
and F1–F3 fit remain unproven on the new stack. Reconfiguration Tasks 4–6
must test the methods and record bounded capacity evidence; B2 must qualify
production dispatch before any rung uses a ROCm capacity claim.

| Step | Class size | Shape sketch (d_model × layers) | Corpus tokens (cumulative target) | Pre-ROCm envelope estimate |
|---|---|---|---|---|
| F0 seed | ~12M | 256 × 6 (d_ff 896) | ~100M | Design fit estimate only; ROCm dtype and method unproven |
| F1 | ~30M | 512 × 8 | ~300M | Design fit estimate only; ROCm batch and checkpointing unproven |
| F2 | ~65M | 768 × 12 | ~800M | Design fit estimate only; ROCm routine ceiling unproven |
| F3 | ~125M | 768 × 24 (depth growth) | ~2B | Edge estimate only; ROCm fit and stability unproven |
| F4 | ~350M | 1024 × 24 | ~7B | **Designed-for only — requires hardware Dither does not yet have.** Never scheduled, never faked. |
| F5 | ~1B | 2048 × 24 | ~20B | **Designed-for only — requires hardware Dither does not yet have.** |

F4/F5 entries carry `requires_hardware_not_owned: true` in the
validator's ladder table, and growth contracts naming them are
refused at contract validation while the ceiling stands (Task 9).

**Recorded correction to the plan's F0 sketch:** the plan sketched
F0 as 384 × 6, but with the fixed 32,768 vocabulary the embedding
table alone is 32768 × 384 ≈ 12.6M — the sketch's own arithmetic
does not close at ~12M. The seed shape is therefore 256 × 6 with
d_ff 896, whose recomputed count is 12,733,696 (within 10% of
12M, verified by `test_womb_foundation_config.py`). Documented
counts only: the ladder says what the validator can prove.

## The harness in the architecture (Addendum A Task 7B)

The model is **a shared trunk + organ modules + three analog
systems**. "Fully realized" is a measurable gradient (per-organ
suite scores on every birth/growth certificate), never a bit.

### Organ modules

Every block carries one module slot per organ (19 organs + womb =
20 slots, the registry in `foundation/model.py`). A module is a
bottleneck adapter (down-projection → nonlinearity →
up-projection) with its own parameters, named for its organ
(`module.amygdala`, …). Modules are the only organ-specific
weights; the trunk is shared and organ-neutral. Config:
`modules: {<organ>: {"rank": int, "enabled": bool}}`.
**Growth consequence:** rank is the module's growth dimension —
rank widening is zero-initialised and function-preserving
(Task 8 `grow_modules` operator family).
**Eval consequence:** each organ-analog's competence is measured
by its per-organ held-out suite (verification-organ custody,
sealed discipline).

### Thalamus-analog router

A small gating network per block produces a distribution over the
20 modules and activates the top-k (k=3) per token, outputs
combined weighted by router probabilities. It is trained on the
harness's real thalamus routing labels (Task 7A experience rows)
plus a load-balancing auxiliary loss — it learns the harness's
actual gating behaviour, not a designer's guess.
**Growth consequence:** G3 module-load metrics (Task 7C) read the
router's activation shares; a marked organ's module receives rank
growth in the allocation.
**Eval consequence:** routing accuracy is the thalamus per-organ
suite. Router collapse is a named, monitored failure (Addendum A
§6), not a surprise.

### Hippocampus-analog external memory

Episodes live **outside the weights** in a key/value episode store
(the consolidated experience corpus versions are its offline
source; the live store is an embedding index over consolidated
episodes). One designated block (`memory.read_block`) carries a
cross-attention read head over retrieved episodes (top-4 by
embedding similarity). Config: `memory: {"enabled", "read_block",
"top_k": 4}`.
**Growth consequence:** memory capacity grows by adding episodes,
not parameters; the read head's interface is size-invariant.
**Eval consequence:** episode recall via the memory interface is
the hippocampus per-organ suite. An episode can be removed without
surgery on the model — the property weights alone do not have.

### VTA-analog reward signal

A scalar reward head on the final hidden state, trained on VTA
reward annotations (Task 7A). Its role is in *training*:
continued-pretraining and fine-tune losses are reward-weighted,
and its predictions are a reported metric on every eval. It is a
training signal shaper, **not** a served RL loop and not a value
oracle — no birth or growth passes or fails on the reward head's
say-so (Addendum A §6: reward hacking is research-open; gates
remain the sealed + per-organ suites, which the head does not
grade).
**Growth consequence:** reward annotations accumulate with
experience and shape every growth run's mix weights.
**Eval consequence:** reward-head prediction quality is reported
on certificates as a metric, never as a criterion.

### The realization metric

A model is "harness-realized" to exactly the degree its per-organ
suite scores say, reported per organ on every birth/growth
certificate (`per_organ_scores`). At F0 those scores will be low:
a 12M model with 20 tiny adapters has the harness's *shape*, not
its competence. The claim of this design is the architecture and
the measurement — never that the seed model is the harness in any
deep sense on day one.
