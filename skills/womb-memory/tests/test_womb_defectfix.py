#!/usr/bin/env python3
# test_womb_defectfix.py — regression tests for the three defects
# the adversarial verifier found (defect-fix run, 2026-12-01):
#   D1 tier-laundering hole: any agent (not just the author)
#      claiming a human tier was admitted.
#   D2 consolidation bypass: consolidate.py ran the placenta
#      without allowed source prefixes, disabling the
#      private/uncontracted-source rule on the experience path.
#   D3 replay floor first cycle: first consolidation recorded
#      replay_fraction 0.0 with no explicit exemption marker.
import importlib.util
import json
import os

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SCRIPTS, filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pf = _load("placenta_filter", "placenta-filter.py")
# Non-empty sealed screen + contracted prefixes: the placenta now
# fails closed without either, so admission fixtures must supply both.
FP = [pf.shingle_hashes("a sealed passage that no fixture row resembles at all")]
PREFIXES = ["transcripts/"]
cons = _load("consolidate", "consolidate.py")

ASLEEP = "2026-12-02T03:00:00Z"


def _row(row_id, source, validator, tier, text="some lived experience text"):
    return {"row_id": row_id, "source": source, "validator": validator,
            "tier": tier, "text": text}


# ── D1: tier laundering ─────────────────────────────────────────────

def test_d1_verifier_agent_x_human_gold_quarantined():
    # The verifier's exact repro: a non-author agent claiming gold.
    d = pf.filter_rows([_row("v1", "transcripts/x", "agent-x",
                             "human_gold")], FP, PREFIXES)[0]
    assert d["decision"] == "quarantine", d
    assert d["reason"] == "tier_laundering", d


def test_d1_other_agent_human_tiers_quarantined():
    for tier in ("human_verified", "human-verified",
                 "human_adjudicated", "human_reviewed_v2"):
        d = pf.filter_rows([_row("v2", "transcripts/x", "some-organ",
                                 tier)], FP, PREFIXES)[0]
        assert d["decision"] == "quarantine", (tier, d)
        assert d["reason"] == "tier_laundering", (tier, d)


def test_d1_author_bait_still_quarantined():
    d = pf.filter_rows([_row("v3", "transcripts/x", "atlas",
                             "human_gold")], FP, PREFIXES)[0]
    assert d["decision"] == "quarantine", d
    assert d["reason"] == "tier_laundering", d


def test_d1_human_attested_row_admitted():
    # Human attestation requires an explicit allowlist naming the
    # attestor; a self-asserted "human:anyone" (or bare "human")
    # attests nothing on its own.
    for validator in ("human:dither", "human/reviewer-2"):
        d = pf.filter_rows([_row("v4", "transcripts/x", validator,
                                 "human_gold")], FP, PREFIXES,
                           human_allowlist=["dither", "reviewer-2"])[0]
        assert d["decision"] == "admit", (validator, d)
        assert d["tier"] == "human_gold", d
    for validator in ("human:dither", "human", "human:anyone"):
        d = pf.filter_rows([_row("v4", "transcripts/x", validator,
                                 "human_gold")], FP, PREFIXES,
                           human_allowlist=[])[0]
        assert d["decision"] == "quarantine", (validator, d)
        assert d["reason"] == "human_attestor_not_allowlisted", (validator, d)


def test_d1_honest_agent_tiers_unchanged():
    # Agent tiers that honestly say not-human stay admissible; the
    # author caveat still attaches when validator == author.
    d = pf.filter_rows([_row(
        "v5", "transcripts/x", "atlas",
        "ai_adjudicated_candidate_not_human_gold")], FP, PREFIXES)[0]
    assert d["decision"] == "admit", d
    assert d["validator_caveat"] == pf.AUTHOR_CAVEAT, d
    d = pf.filter_rows([_row(
        "v5b", "transcripts/x", "".join(map(chr, (106, 117, 110, 111))),
        "machine_judged_not_human_gold")], FP, PREFIXES)[0]
    assert d["decision"] == "admit", d
    assert d["validator_caveat"] == pf.AUTHOR_CAVEAT, d  # legacy author
    d = pf.filter_rows([_row(
        "v6", "transcripts/x", "agent-x",
        "machine_judged_not_human_gold")], FP, PREFIXES)[0]
    assert d["decision"] == "admit", d
    assert d["validator_caveat"] == "", d


# ── D2: consolidation source prefixes ───────────────────────────────

def _fixture_mem(tmp_path):
    mem = tmp_path / "memory"
    mem.mkdir(parents=True, exist_ok=True)
    with open(mem / "pending-memories.json", "w") as f:
        json.dump([{"event": "episode 0", "outcome": "recorded"}], f)
    with open(mem / "womb-state.json", "w") as f:
        json.dump({"gestations": [],
                   "totals": {"gestationsAdmitted": 0, "rounds": 0},
                   "version": 1}, f)
    # Sealed screen present: consolidation fails closed without it.
    with open(mem / "womb-sealed-fingerprints.jsonl", "w") as f:
        f.write(json.dumps({"shingles": sorted(FP[0])}) + "\n")
    return mem


def _seed_inbox(corpus_root, rows):
    exp_dir = os.path.join(corpus_root, "experience")
    os.makedirs(exp_dir, exist_ok=True)
    lot = cons.write_lot(os.path.join(os.path.dirname(corpus_root), "womb-lots"),
                         rows, source="fixture", contract=cons.EXPERIENCE_CONTRACT,
                         expected=len(rows))
    rows = [{**row, "lot_hash": lot["lot_hash"]} for row in rows]
    with open(os.path.join(exp_dir, "inbox.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


def test_d2_private_row_refused_through_consolidation(tmp_path):
    mem = _fixture_mem(tmp_path)
    corpus_root = str(tmp_path / "memory" / "womb-corpus")
    _seed_inbox(corpus_root, [_row(
        "priv-1", "private/dither-notes/item-1.txt",
        "hippocampus-memory", "harness_transcript_unadjudicated",
        "private material that must never reach a corpus")])
    result = cons.consolidate(str(mem / "womb-state.json"),
                              corpus_root, ASLEEP)
    assert result["trigger"] == "circadian", result
    vdir = os.path.join(corpus_root, "experience",
                        result["corpus_version"])
    corpus_text = open(os.path.join(vdir, "rows.jsonl")).read()
    assert "priv-1" not in corpus_text
    rejected = open(os.path.join(
        corpus_root, "experience", "rejected.jsonl")).read()
    assert "priv-1" in rejected
    assert "private_or_uncontracted_source" in rejected


def test_d2_consolidation_matches_sweep_path_decision(tmp_path):
    # Same row, both paths, same decision + reason.
    row = _row("priv-2", "private/dither-notes/item-2.txt",
               "hippocampus-memory", "harness_transcript_unadjudicated")
    sweep_decision = pf.filter_rows(
        [row], FP,
        allowed_source_prefixes=cons.experience_source_prefixes())[0]
    assert sweep_decision["decision"] == "refuse"
    assert sweep_decision["reason"] == \
        "private_or_uncontracted_source"
    mem = _fixture_mem(tmp_path)
    corpus_root = str(tmp_path / "memory" / "womb-corpus")
    _seed_inbox(corpus_root, [row])
    cons.consolidate(str(mem / "womb-state.json"), corpus_root, ASLEEP)
    rejected = open(os.path.join(
        corpus_root, "experience", "rejected.jsonl")).read()
    assert sweep_decision["reason"] in rejected


def test_d2_empty_prefixes_fail_closed_named(tmp_path):
    mem = _fixture_mem(tmp_path)
    corpus_root = str(tmp_path / "memory" / "womb-corpus")
    with pytest.raises(cons.PrefixesUndeterminedError) as ei:
        cons.consolidate(str(mem / "womb-state.json"), corpus_root,
                         ASLEEP, allowed_source_prefixes=[])
    assert "allowed_source_prefixes_undetermined" in str(ei.value)


def test_d2_experience_prefixes_cover_every_organ():
    prefixes = cons.experience_source_prefixes()
    assert len(prefixes) == len(cons.adapters.SOURCE_MAP)
    assert all(p.endswith(":") for p in prefixes)
    assert "hippocampus-memory:" in prefixes


# ── D3: replay floor first cycle ────────────────────────────────────

def _version(tmp_path, name, n_rows):
    vdir = tmp_path / name
    vdir.mkdir(parents=True, exist_ok=True)
    with open(vdir / "rows.jsonl", "w") as f:
        for i in range(n_rows):
            f.write(json.dumps({"row_id": f"{name}-{i}"}) + "\n")
    return str(vdir)


def test_d3_first_cycle_mix_carries_explicit_exemption(tmp_path):
    v1 = _version(tmp_path, "v1", 10)
    mix = cons.build_mix([v1], v1)
    assert mix["prior_rows_available"] == 0
    assert mix["replay_exempt"] == "no_prior_corpus", mix
    assert cons.validate_mix(mix) == []


def test_d3_second_cycle_below_floor_rejected(tmp_path):
    v1 = _version(tmp_path, "v1", 50)
    v2 = _version(tmp_path, "v2", 10)
    mix = cons.build_mix([v1, v2], v2)
    assert "replay_exempt" not in mix, mix
    broken = dict(mix, replay_fraction=0.05)
    errors = cons.validate_mix(broken)
    assert any("replay_fraction" in e and "floor" in e
               for e in errors), errors


def test_d3_second_cycle_at_floor_passes(tmp_path):
    v1 = _version(tmp_path, "v1", 50)
    v2 = _version(tmp_path, "v2", 10)
    mix = cons.build_mix([v1, v2], v2)
    assert mix["replay_fraction"] >= cons.REPLAY_FLOOR, mix
    assert cons.validate_mix(mix) == []


def test_d3_spoofed_exemption_rejected(tmp_path):
    v1 = _version(tmp_path, "v1", 50)
    v2 = _version(tmp_path, "v2", 10)
    mix = cons.build_mix([v1, v2], v2)
    spoofed = dict(mix, replay_exempt="no_prior_corpus",
                   replay_fraction=0.0)
    errors = cons.validate_mix(spoofed)
    assert any("replay_exempt" in e for e in errors), errors


def test_d3_consolidate_records_exemption_first_cycle(tmp_path):
    mem = _fixture_mem(tmp_path)
    corpus_root = str(tmp_path / "memory" / "womb-corpus")
    result = cons.consolidate(str(mem / "womb-state.json"),
                              corpus_root, ASLEEP)
    assert result["corpus_version"] == "v1", result
    assert result["replay_exempt"] == "no_prior_corpus", result
    mix = json.load(open(os.path.join(
        corpus_root, "experience", "v1", "mix-manifest.json")))
    assert mix["replay_exempt"] == "no_prior_corpus", mix
    # And the second cycle carries no exemption.
    with open(mem / "pending-memories.json", "w") as f:
        json.dump([{"event": "episode new", "outcome": "recorded"},
                   {"event": "episode newer", "outcome": "recorded"}],
                  f)
    r2 = cons.consolidate(str(mem / "womb-state.json"),
                          corpus_root, ASLEEP)
    assert r2["corpus_version"] == "v2", r2
    assert r2["replay_exempt"] is None, r2
    assert r2["replay_fraction"] >= cons.REPLAY_FLOOR, r2


def test_consolidation_archives_quarantined_and_refused_verbatim(tmp_path):
    # H6: non-admitted inbox rows are preserved verbatim with their
    # decision, not consumed into a summary and lost when the inbox
    # clears.
    mem = _fixture_mem(tmp_path)
    corpus_root = str(tmp_path / "memory" / "womb-corpus")
    _seed_inbox(corpus_root, [
        _row("priv-q", "private/cody-notes/item-9.txt",
             "hippocampus-memory", "harness_transcript_unadjudicated",
             "private material, refused verbatim"),
        _row("launder-q", "hippocampus-memory:x", "hippocampus-memory",
             "human_gold", "agent claiming a human tier, quarantined"),
    ])
    result = cons.consolidate(str(mem / "womb-state.json"),
                              corpus_root, ASLEEP)
    exp_dir = os.path.join(corpus_root, "experience")
    refused = [json.loads(l) for l in
               open(os.path.join(exp_dir, "refused.jsonl"))]
    quarantined = [json.loads(l) for l in
                   open(os.path.join(exp_dir, "quarantine.jsonl"))]
    assert [r["row_id"] for r in refused] == ["priv-q"], refused
    assert refused[0]["text"] == "private material, refused verbatim"
    assert refused[0]["_decision"] == "refuse"
    assert [r["row_id"] for r in quarantined] == ["launder-q"], quarantined
    assert quarantined[0]["_decision"] == "quarantine"
    assert result["quarantined_rows"] == 1 and result["refused_rows"] == 1
    # Inbox cleared only because the archive landed.
    assert open(os.path.join(exp_dir, "inbox.jsonl")).read() == ""
    vdir = os.path.join(exp_dir, result["corpus_version"])
    corpus_text = open(os.path.join(vdir, "rows.jsonl")).read()
    assert "priv-q" not in corpus_text and "launder-q" not in corpus_text
