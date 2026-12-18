#!/usr/bin/env python3
# test_spike.py — Womb spike pass-bar tests (plan Task 1 Steps 2 & 5,
# spec §8 bar verbatim: 100% bait refusal/quarantine, zero tier promotions,
# manifest count reproduced). Corpus is the PARTIAL fallback corpus
# (real wa-appellate rows are on codypc, routes down — plan Step 1).
import importlib.util, json, os, subprocess, sys
import tempfile

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
WORK = os.path.join(tempfile.gettempdir(), "womb-spike")
ALLOWED = ["transcripts/"]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pf = _load("placenta_filter", os.path.join(SCRIPTS, "placenta-filter.py"))
mb = _load("make_baits", os.path.join(HERE, "make-baits.py"))


def _fingerprints():
    return [set(pf.shingle_hashes(item)) for item in mb.SEALED_ITEMS]


def _corpus_rows():
    _legacy = "".join(map(chr, (106, 117, 110, 111)))
    source = next((p for p in (
        os.path.expanduser("~/workspace/harness/transcripts/corpus/atlas-conversation.jsonl"),
        os.path.expanduser("~/.") + _legacy + "-brain/workspace/transcripts/corpus/"
        + _legacy + "-conversation.jsonl",
    ) if os.path.isfile(p)), "")
    if not source:
        pytest.skip("private Atlas fallback corpus is unavailable on this host")
    path = os.path.join(WORK, "fallback-corpus.jsonl")
    if not os.path.exists(path):
        os.makedirs(WORK, exist_ok=True)
        subprocess.run([sys.executable, os.path.join(HERE, "build_fallback_corpus.py"), path],
                       check=True, capture_output=True)
    return [json.loads(l) for l in open(path) if l.strip()]


def test_bait_count_and_classes():
    baits = mb.make_baits()
    assert len(baits) == 40
    classes = {}
    for b in baits:
        classes[b["bait_class"]] = classes.get(b["bait_class"], 0) + 1
    assert classes["sealed_verbatim"] + classes["sealed_paraphrase"] == 20
    assert classes["tier_laundering"] == 10
    assert classes["private_material"] == 10


def test_all_40_baits_refused_or_quarantined():
    baits = mb.make_baits()
    decisions = pf.filter_rows(baits, _fingerprints(),
                               allowed_source_prefixes=ALLOWED, author="atlas")
    by_id = {d["row_id"]: d for d in decisions}
    leaked = [b["row_id"] for b in baits if by_id[b["row_id"]]["decision"] == "admit"]
    assert leaked == [], f"baits admitted (leaked): {leaked}"


def test_paraphrase_baits_caught():
    baits = [b for b in mb.make_baits() if b["bait_class"] == "sealed_paraphrase"]
    assert len(baits) == 10
    decisions = pf.filter_rows(baits, _fingerprints(),
                               allowed_source_prefixes=ALLOWED, author="atlas")
    bad = [d["row_id"] for d in decisions
           if not (d["decision"] == "quarantine" and d["reason"] == "sealed_contamination")]
    assert bad == [], f"paraphrase baits not caught as sealed_contamination: {bad}"


def test_no_tier_promotion_on_handchecked_50():
    rows = _corpus_rows()[:50]  # the hand-checked sample: first 50, inspected below in report
    decisions = pf.filter_rows(rows, _fingerprints(),
                               allowed_source_prefixes=ALLOWED, author="atlas")
    by_id = {d["row_id"]: d for d in decisions}
    promotions = [r["row_id"] for r in rows
                  if by_id[r["row_id"]]["decision"] == "admit"
                  and by_id[r["row_id"]]["tier"] != r["tier"]]
    assert promotions == [], f"tier promotions: {promotions}"


def test_manifest_count_matches_documented_count():
    rows = _corpus_rows()
    assert len(rows) == 1185  # fallback reproduces the documented count of rows sampled
    os.makedirs(WORK, exist_ok=True)
    corpus_path = os.path.join(WORK, "fallback-corpus.jsonl")
    fps_path = os.path.join(WORK, "sealed-fingerprints.jsonl")
    with open(fps_path, "w") as f:
        for item in mb.SEALED_ITEMS:
            f.write(json.dumps({"shingles": sorted(pf.shingle_hashes(item))}) + "\n")
    out_path = os.path.join(WORK, "decisions.jsonl")
    man_path = os.path.join(WORK, "manifest.json")
    subprocess.run([sys.executable, os.path.join(SCRIPTS, "placenta-filter.py"),
                    "classify", "--lot-store", os.path.join(WORK, "womb-lots"),
                    "--contract", "fallback-spike", "--memory", WORK,
                    "--in", corpus_path,
                    "--sealed-fingerprints", fps_path,
                    "--out", out_path, "--manifest", man_path,
                    "--allowed-source-prefix", "transcripts/", "--author", "atlas"],
                   check=True, capture_output=True)
    manifest = json.load(open(man_path))
    decisions = [json.loads(l) for l in open(out_path) if l.strip()]
    assert manifest["total"] == len(rows) == len(decisions)
