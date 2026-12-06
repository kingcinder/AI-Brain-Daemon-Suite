#!/usr/bin/env python3
# train-foundation.py — the foundation training runner (Womb plan
# Task 8 Step 6; amended by Addendum A §5 Task 8 amendments).
#
# One runner for seed pretraining and growth continued-pretraining
# (--init-from is the expanded child for growth). It is only ever
# invoked by Task 9's gated dispatch, never by hand outside a
# contract. Plain process: no restart wrapper, no daemon (spec
# constraint 8). Checkpoints are hash-verified LANDED during the
# run (constraint 9): each checkpoint file is re-read and its
# sha256 compared before training continues.
#
# Addendum A amendments enforced here:
#   (a) training mixes come from consolidate.build_mix — a mix
#       manifest below the 20% replay floor is REFUSED (exit 3);
#   (b) reward weighting: per-row "weight" field (from VTA reward
#       annotations), default 1.0, never negative (a negative
#       weight row is refused, exit 3);
#   (c) anchor floor: when a growth policy supplies
#       anchor_fraction_min (default 0.30), a mix manifest below it
#       is REFUSED (exit 3) — the lineage never trains on a diet of
#       mostly itself.
#
# --selftest trains the tiny fixture config for 20 steps on CPU and
# exits 0; it is the only mode the test suite exercises.
#
# Juno Moneta, 2026-12-01.
import argparse
import hashlib
import importlib.util
import json
import os
import sys

import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import womb_bars
import womb_alphabet

HERE = os.path.dirname(os.path.abspath(__file__))
FOUNDATION = os.path.join(HERE, "..", "foundation")
_DIET = womb_bars.load_registry()["bars"]["diet"]
REPLAY_FLOOR = _DIET["replay_min"]
DEFAULT_ANCHOR_FLOOR = _DIET["anchor_min"]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


fm = _load("foundation_model", os.path.join(FOUNDATION, "model.py"))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_mix_manifest(manifest, anchor_fraction_min=DEFAULT_ANCHOR_FLOOR):
    """check_mix_manifest(manifest, anchor_fraction_min) -> list[str]

    Refusals (empty = acceptable). The replay floor always applies
    when the manifest declares a replay fraction; the anchor floor
    applies when the manifest declares an anchor fraction."""
    errors = []
    replay = manifest.get("replay_fraction")
    if replay is not None and replay < REPLAY_FLOOR:
        errors.append(
            f"mix replay_fraction {replay} is below the "
            f"{REPLAY_FLOOR} floor (Addendum A Task 7A replay "
            "discipline) — refusing the mix")
    anchor = manifest.get("anchor_fraction")
    if anchor is not None and anchor < anchor_fraction_min:
        errors.append(
            f"mix anchor_fraction {anchor} is below the "
            f"{anchor_fraction_min} non-self anchor floor (Addendum A "
            "Task 8 amendment (c)) — refusing the mix")
    return errors


def _rows_to_batch(rows, vocab, length=32, *, encode=None):
    batch, weights = [], []
    for row in rows:
        w = row.get("weight", 1.0)
        if w is None:
            w = 1.0
        if w < 0:
            raise ValueError(f"row {row.get('row_id')}: negative reward "
                             "weight is refused (amendment (b))")
        text = row.get("text", "")
        ids = encode(text, length) if encode else fm.encode_text(text, vocab, length=length)
        batch.append(ids)
        weights.append(float(w))
    return (torch.tensor(batch, dtype=torch.long),
            torch.tensor(weights, dtype=torch.float32))


def language_loss(model, batch, weights, *, pad_id=None):
    logits = model(batch[:, :-1])
    targets = batch[:, 1:]
    per = torch.nn.functional.cross_entropy(
        logits.reshape(-1, logits.shape[-1]),
        targets.reshape(-1), reduction="none")
    per = per.view(batch.shape[0], -1)
    if pad_id is None:
        per = per.mean(dim=1)
    else:
        known = targets.ne(pad_id)
        per = (per * known).sum(dim=1) / known.sum(dim=1).clamp(min=1)
    return (per * weights).sum() / weights.sum()


def training_step(model, optimizer, batch, weights, *, observe=None, pad_id=None):
    optimizer.zero_grad(set_to_none=True)
    if observe:
        observe("forward_loss")
    loss = language_loss(model, batch, weights, pad_id=pad_id)
    value = loss.item()
    if not 0 <= value < float("inf"):
        raise ValueError("training_loss_nonfinite")
    if observe:
        observe("backward")
    loss.backward()
    if observe:
        observe("optimizer_step")
    optimizer.step()
    return value


def train(config, rows, out_dir, steps=20, init_from=None,
          checkpoint_every=10, lr=1e-3, encode=None, pad_id=None):
    if config.get("vocab_size") == 32768 and encode is None:
        raise ValueError("production_tokenizer_required")
    os.makedirs(out_dir, exist_ok=True)
    model = fm.FoundationLM.from_config(config)
    if init_from:
        ckpt = torch.load(init_from, map_location="cpu",
                          weights_only=False)
        model.load_state_dict(ckpt["state_dict"])
    opt = torch.optim.AdamW(model.parameters(), lr=lr)
    ids, weights = _rows_to_batch(rows, config["vocab_size"], encode=encode)
    n = ids.shape[0]
    model.train()
    losses = []
    for step in range(steps):
        idx = torch.arange(step * 4 % n, min(step * 4 % n + 4, n))
        if len(idx) == 0:
            idx = torch.arange(min(4, n))
        batch = ids[idx]
        losses.append(training_step(model, opt, batch, weights[idx], pad_id=pad_id))
        if (step + 1) % checkpoint_every == 0 or step == steps - 1:
            path = os.path.join(out_dir, f"ckpt-step{step + 1}.pt")
            torch.save({"config": config,
                        "state_dict": model.state_dict()}, path)
            digest = sha256_file(path)
            with open(path + ".sha256", "w") as f:
                f.write(digest + "\n")
            if sha256_file(path) != digest:
                raise RuntimeError(
                    f"checkpoint {path} failed landed-hash verification")
    return {"steps": steps, "final_loss": losses[-1] if losses else None,
            "out_dir": out_dir}


def _selftest():
    cfg = fm.tiny_config()
    rows = [{"row_id": f"self-{i}", "text": f"fixture training row {i} "
             "the seed learns from small honest data", "weight": 1.0}
            for i in range(16)]
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        result = train(cfg, rows, td, steps=20, checkpoint_every=10)
    print(json.dumps({"selftest": "ok", **result}))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="train-foundation.py")
    ap.add_argument("--config")
    ap.add_argument("--corpus", help="corpus dir with rows.jsonl, "
                                     "or a rows.jsonl file")
    ap.add_argument("--out")
    ap.add_argument("--init-from")
    ap.add_argument("--steps", type=int, default=20)
    ap.add_argument("--mix-manifest",
                    help="build_mix manifest JSON; floors enforced")
    ap.add_argument("--tokenizer",
                    help="hash-pinned production byte-level BPE JSON")
    ap.add_argument("--anchor-fraction-min", type=float,
                    default=DEFAULT_ANCHOR_FLOOR)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if not (a.config and a.corpus and a.out):
        ap.error("--config, --corpus and --out are required "
                 "(or use --selftest)")
    if not a.tokenizer:
        ap.error("--tokenizer is required for production training")
    if a.mix_manifest:
        manifest = json.load(open(a.mix_manifest))
        errors = check_mix_manifest(manifest, a.anchor_fraction_min)
        if errors:
            for e in errors:
                print(f"train-foundation: REFUSED: {e}", file=sys.stderr)
            return 3
    config = json.load(open(a.config))
    try:
        encode, pad_id = womb_alphabet.verified_encoding(a.tokenizer, config)
    except (OSError, ValueError, KeyError, TypeError, ImportError) as e:
        print(f"train-foundation: REFUSED: {e}", file=sys.stderr)
        return 3
    rows_path = a.corpus if a.corpus.endswith(".jsonl") else \
        os.path.join(a.corpus, "rows.jsonl")
    rows = [json.loads(ln) for ln in open(rows_path) if ln.strip()]
    try:
        result = train(config, rows, a.out, steps=a.steps,
                       init_from=a.init_from, encode=encode, pad_id=pad_id)
    except ValueError as e:
        print(f"train-foundation: REFUSED: {e}", file=sys.stderr)
        return 3
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
