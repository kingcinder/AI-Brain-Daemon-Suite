#!/bin/bash
# birth-run.sh — the Womb's parturition dispatch (plan Task 6, spec
# §7c). FAIL CLOSED, always:
#   exit 3 = REFUSED (no/invalid Atlas-gate birth signature, gestation
#     not in at_term state, stored readiness not at_term / stale /
#     unbound, FRESH seven-trigger re-evaluation (incl. placenta
#     re-screen of the corpus) not at_term or diverging from the
#     stored record — midwife dissent and unresolved quarantine
#     included — corpus hash no longer matches the frozen hash, or
#     the corpus is the spike's fallback corpus —
#     reason spike_real_corpus_pending — while the real-corpus spike
#     re-run is outstanding). Nothing is dispatched; every refusal is
#     ledgered as birth_refused.
#   exit 2 = PRE-FLIGHT FAILURE (any §7c.2 check fails, REAL_PC
#     identity re-probed as the final act before dispatch). Loud
#     stderr, ledgered, no training process started.
#   exit 0 = DISPATCHED (the gated job record is filed, the gestation
#     transitions at_term -> birthing). This script NEVER trains
#     inline and NEVER fakes a run: a GPU stability probe is a
#     liveness check, not a stability check (llm_finetuning_ops), so
#     the gpu_stability check passes only on real stability evidence
#     (WOMB_GPU_STABILITY_CMD run on codypc, exit 0). While routes are
#     down, exit 2 is the correct, expected outcome.
#   exit 5 = PRESERVATION FAILURE (foundation branch, plan Task 9):
#     the expanded child failed verify-preservation — the growth is
#     stillborn at the gate, no dispatch is filed, and no training
#     is ever invoked. The preservation gate sits between expansion
#     and every later step and cannot be skipped by flag.
# Usage: birth-run.sh <gestation-id>
# Env: WORKSPACE, WOMB_CODYPX_EXEC (default ~/workspace/bin/codypc-exec),
#      WOMB_PROBE_TIMEOUT (seconds, default 30), WOMB_GPU_STABILITY_CMD,
#      WOMB_PYTHON (python with torch for expand/verify; default
#      python3), WOMB_PROBES (probe prompts file, >= 256 lines).
set -u
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PY_SCRIPT_DIR="$SCRIPT_DIR"
if command -v cygpath >/dev/null 2>&1; then
    PY_SCRIPT_DIR="$(cygpath -w "$SCRIPT_DIR")"
fi
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE WOMB_SCRIPT_DIR="$PY_SCRIPT_DIR"
exec "${WOMB_PYTHON:-python3}" - "$@" <<'PYEOF'
import importlib.util, json, os, re, shutil, subprocess, sys
from datetime import datetime, timezone

WS = os.environ["WORKSPACE"]
MEM = os.path.join(WS, "memory")
STATE = os.path.join(MEM, "womb-state.json")
LEDGER = os.path.join(MEM, "womb-ledger.jsonl")
SCRIPT_DIR = os.environ["WOMB_SCRIPT_DIR"]
sys.path.insert(0, SCRIPT_DIR)
import womb_bars
import womb_identity
import womb_ledger
CODYPX = os.environ.get("WOMB_CODYPX_EXEC") or os.path.expanduser("~/workspace/bin/codypc-exec")
TIMEOUT = int(os.environ.get("WOMB_PROBE_TIMEOUT", "30"))
FALLBACK_TIER = "harness_transcript_unadjudicated"


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ledger(event, **fields):
    rec = {"ts": now(), "action": event, "event": event}
    rec.update(fields)
    os.makedirs(MEM, exist_ok=True)
    womb_ledger.append(LEDGER, [rec])


def corpus_hash(corpus_dir):
    # Same scheme as readiness-check.py / gestation.py freeze: sha256
    # over each present hash file's name + bytes, fixed order.
    import hashlib
    h = hashlib.sha256()
    for name in ("corpus.jsonl", "manifest.json"):
        p = os.path.join(corpus_dir, name)
        if os.path.exists(p):
            h.update(name.encode()); h.update(b"\0")
            with open(p, "rb") as f:
                h.update(f.read())
    return h.hexdigest()


def parent_evidence(g):
    """parent_evidence(g) -> dict — the LOCAL parent-evidence probe.

    For a foundation gestation the parent is the current lineage
    head model artifact, named by the growth contract's parent_ckpt
    path and living on THIS side (the VM / foundation store) — not
    on codypc, so no remote probe can measure it. PARENT_HASH is the
    SHA-256 of that actual file, computed here at pre-flight time.
    It is a measurement, never a copy of the contract's claimed hash
    and never a constant: a missing artifact measures as
    PARENT_ARTIFACT=MISSING and a swapped/corrupted one measures as
    a hash that will not match the contract's parent_ckpt_hash."""
    import hashlib
    growth = ((g.get("contract") or {}).get("growth") or {})
    p = growth.get("parent_ckpt")
    if not p:
        return {"PARENT_ARTIFACT": "UNSPECIFIED", "PARENT_PATH": ""}
    if not os.path.isfile(p):
        return {"PARENT_ARTIFACT": "MISSING", "PARENT_PATH": p}
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return {"PARENT_ARTIFACT": "PRESENT", "PARENT_PATH": p,
            "PARENT_HASH": h.hexdigest()}


def refuse(gid, reason, detail):
    ledger("birth_refused", gestation_id=gid, reason=reason, detail=detail)
    print(f"birth-run: REFUSED {reason}: {detail}", file=sys.stderr)
    sys.exit(3)


def preflight_fail(gid, check, detail):
    ledger("birth_preflight_failed", gestation_id=gid, check=check, detail=detail)
    print(f"birth-run: PRE-FLIGHT FAILURE {check}: {detail}", file=sys.stderr)
    sys.exit(2)


def main():
    if len(sys.argv) < 2:
        print("birth-run: usage: birth-run.sh <gestation-id>", file=sys.stderr)
        return 3
    gid = sys.argv[1]
    try:
        state = json.load(open(STATE))
    except Exception as e:
        print(f"birth-run: PRE-FLIGHT FAILURE state_unreadable: {e}", file=sys.stderr)
        return 2
    g = next((x for x in state.get("gestations", []) if x.get("id") == gid), None)
    if g is None:
        refuse(gid, "gestation_not_found", f"no gestation {gid} in womb-state.json")

    # ---- Refusal path (exit 3): signature, readiness, frozen hash,
    # ---- fallback-corpus provenance. Order matters: cheapest, most
    # ---- fundamental refusals first; every one is ledgered.
    sig_path = os.path.join(MEM, "womb-gate", f"{gid}.birth-signed.json")
    if not os.path.exists(sig_path):
        refuse(gid, "birth_signature_missing",
               f"no gate signature record at memory/womb-gate/{gid}.birth-signed.json")
    try:
        sig = json.load(open(sig_path))
    except Exception as e:
        refuse(gid, "birth_signature_invalid", f"signature record unreadable: {e}")
    if sig.get("gestation_id") != gid:
        refuse(gid, "birth_signature_invalid",
               f"signature gestation_id {sig.get('gestation_id')!r} != {gid!r}")
    if not womb_identity.is_gate_signer(sig.get("signed_by")):
        refuse(gid, "birth_signature_invalid",
               f"signed_by {sig.get('signed_by')!r} is not the gate signer")
    if not sig.get("at") or not sig.get("readiness_round"):
        refuse(gid, "birth_signature_invalid",
               "signature record missing 'at' or 'readiness_round'")

    readiness = g.get("readiness") or {}
    if readiness.get("at_term") is not True:
        refuse(gid, "readiness_not_at_term",
               f"stored readiness at_term is {readiness.get('at_term')!r}, not true")
    if g.get("state") != "at_term":
        refuse(gid, "gestation_not_at_term_state",
               f"gestation state is {g.get('state')!r}, not 'at_term' — "
               "the sweep transitions gestating -> at_term only on a "
               "fresh all-seven evaluation; birth does not skip it")

    try:
        registry = womb_bars.load_registry()
        for reader, artifact in (("birth signature", sig),
                                 ("sweep", state.get("lastRound") or {})):
            if "bar_registry" in artifact:
                womb_bars.require_identity(registry, artifact["bar_registry"], reader)
        # Stored readiness must BE bound to the registry, not merely
        # compatible when it happens to mention one.
        womb_bars.require_identity(registry, readiness.get("bar_registry"),
                                   "stored readiness")
    except womb_bars.BarRegistryError as exc:
        preflight_fail(gid, "bar_registry", str(exc))
    bar_identity = womb_bars.identity(registry)

    # ---- Fresh re-evaluation: stored readiness is never trusted.
    # The seven triggers are recomputed NOW (corpus re-hashed, corpus
    # rows re-screened through the placenta under the current sealed
    # fingerprints / source prefixes / human-attestor allowlist,
    # barrier probe age, midwife verdict, gate signature), and any
    # divergence from the stored record refuses the birth.
    spec = importlib.util.spec_from_file_location(
        "readiness_check", os.path.join(SCRIPT_DIR, "readiness-check.py"))
    rc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rc)
    fresh = rc.evaluate_gestation(g, state, MEM,
                                  round_id=readiness.get("round_id"))
    divergence = []
    if fresh["at_term"] is not True:
        failed = [k for k, v in fresh["triggers"].items() if not v]
        divergence.append("fresh triggers failing: " + ",".join(failed))
    stored_triggers = readiness.get("triggers") or {}
    if stored_triggers != fresh["triggers"]:
        divergence.append(
            f"stored triggers {stored_triggers!r} != fresh "
            f"{fresh['triggers']!r}")
    if readiness.get("corpus_hash") != fresh["corpus_hash"]:
        divergence.append(
            f"stored readiness corpus_hash "
            f"{readiness.get('corpus_hash')!r} != recomputed "
            f"{fresh['corpus_hash']!r}")
    stored_allow = ((readiness.get("placenta_rescreen") or {})
                    .get("human_allowlist") or {})
    fresh_allow = fresh["placenta_rescreen"]["human_allowlist"]
    if stored_allow.get("sha256") != fresh_allow["sha256"]:
        divergence.append(
            f"human-attestor allowlist changed since readiness was "
            f"stored ({stored_allow.get('sha256')!r} -> "
            f"{fresh_allow['sha256']!r})")
    if not fresh["placenta_rescreen"]["all_admit"]:
        divergence.append(
            "placenta re-screen not all-admit: "
            + ",".join(f"{d['row_id']}:{d['reason']}"
                       for d in fresh["placenta_rescreen"]["non_admit"][:10]))
    midwife = g.get("midwife") or {}
    if midwife.get("verdict") == "dissent":
        divergence.append("midwife dissent on record blocks term")
    # Freshness: the stored evaluation must be recent (same bound as
    # the barrier probe it consumed), never an old at_term carried
    # forward indefinitely.
    try:
        evaluated = datetime.fromisoformat(
            str(readiness.get("evaluated_at")).replace("Z", "+00:00"))
        if evaluated.tzinfo is None:
            evaluated = evaluated.replace(tzinfo=timezone.utc)
        age = (datetime.now(timezone.utc) - evaluated).total_seconds()
    except (ValueError, TypeError):
        age = None
    max_age = registry["bars"]["barrier"]["maximum_age_hours"] * 3600
    if age is None or age < -300 or age > max_age:
        divergence.append(
            f"stored readiness evaluated_at "
            f"{readiness.get('evaluated_at')!r} is stale/unparseable "
            f"(age {age!r}s, bound {max_age}s) — re-run the sweep")
    # Signature bindings: when the gate bound a corpus hash, round,
    # or allowlist, they must be the ones being birthed.
    if sig.get("corpus_hash") is not None \
            and sig["corpus_hash"] != fresh["corpus_hash"]:
        divergence.append("birth signature corpus_hash != recomputed corpus hash")
    if readiness.get("round_id") is not None \
            and sig.get("readiness_round") != readiness["round_id"]:
        divergence.append(
            f"birth signature readiness_round "
            f"{sig.get('readiness_round')!r} != stored readiness round "
            f"{readiness['round_id']!r}")
    sig_allow = sig.get("human_allowlist_hash") or (
        (sig.get("human_allowlist") or {}).get("sha256")
        if isinstance(sig.get("human_allowlist"), dict) else None)
    if sig_allow is not None and sig_allow != fresh_allow["sha256"]:
        divergence.append("birth signature allowlist hash != current allowlist")
    if divergence:
        refuse(gid, "readiness_diverged",
               "fresh re-evaluation diverges from stored readiness: "
               + "; ".join(divergence))
    ledger("birth_readiness_reverified", gestation_id=gid,
           corpus_hash=fresh["corpus_hash"], triggers=fresh["triggers"],
           human_allowlist=fresh_allow,
           readiness_round=readiness.get("round_id"))

    cdir = os.path.join(MEM, "womb-corpus", gid)
    frozen = (g.get("corpus") or {}).get("hash")
    if not frozen or not os.path.isdir(cdir) or corpus_hash(cdir) != frozen:
        refuse(gid, "corpus_hash_mismatch",
               "recomputed corpus hash does not match the frozen hash "
               "(the corpus that would be trained on is not the corpus that was frozen)")

    # Fallback-corpus provenance: the spike passed PARTIAL over the
    # fallback corpus; until it re-runs over the real wa-appellate
    # rows, no fallback-corpus gestation may birth (plan Task 1/6).
    manifest = {}
    try:
        manifest = json.load(open(os.path.join(cdir, "manifest.json")))
    except Exception:
        pass
    tiers = set((manifest.get("tier_mix") or {}).keys())
    if manifest.get("provenance") == "fallback" or FALLBACK_TIER in tiers:
        refuse(gid, "spike_real_corpus_pending",
               "corpus provenance is the spike fallback corpus "
               f"(tier {FALLBACK_TIER}); the real-corpus spike re-run "
               "is outstanding and births from this corpus are refused")
    rows = []
    corpus_file = os.path.join(cdir, "corpus.jsonl")
    if os.path.exists(corpus_file):
        with open(corpus_file) as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        rows.append(json.loads(line))
                    except Exception:
                        pass
    if any(r.get("tier") == FALLBACK_TIER for r in rows):
        refuse(gid, "spike_real_corpus_pending",
               "corpus rows carry the fallback tier "
               f"{FALLBACK_TIER}; the real-corpus spike re-run is "
               "outstanding and births from this corpus are refused")

    # ---- Foundation branch (plan Task 9): expansion + the
    # ---- preservation gate run BEFORE pre-flight and dispatch.
    # ---- Steps (1)-(2) of the growth culmination sequence; steps
    # ---- (3)-(5) are the shared pre-flight below, the gated
    # ---- dispatch, and certify.py's sealed-eval judgement.
    if g.get("class") == "foundation":
        growth = (g.get("contract") or {}).get("growth") or {}
        py = os.environ.get("WOMB_PYTHON", "python3")
        parent_ckpt = growth.get("parent_ckpt")
        if not parent_ckpt or not os.path.exists(parent_ckpt):
            # No parent artifact: expansion is impossible — but the
            # named verdict belongs to the evidence path. Skip the
            # branch and let pre-flight's local parent-evidence probe
            # measure the absence, so base_model_integrity fails with
            # parent_artifact_missing instead of a vaguer check
            # naming the failure first.
            ledger("foundation_expansion_skipped", gestation_id=gid,
                   reason="parent_artifact_missing",
                   parent_ckpt=parent_ckpt)
            parent_ckpt = None
        if parent_ckpt is not None:
            probes_path = os.environ.get("WOMB_PROBES") or growth.get("probes")
            if not probes_path or not os.path.exists(probes_path):
                preflight_fail(gid, "foundation_probes",
                               "no probe set (WOMB_PROBES / growth.probes) — "
                               "preservation cannot be verified, failing closed")
            exp_dir = os.path.join(MEM, "womb-births", f"{gid}-expansion")
            os.makedirs(exp_dir, exist_ok=True)
            parent_cfg_p = os.path.join(exp_dir, "parent-config.json")
            child_cfg_p = os.path.join(exp_dir, "child-config.json")
            with open(parent_cfg_p, "w") as f:
                json.dump(growth.get("parent_config") or {}, f)
            with open(child_cfg_p, "w") as f:
                json.dump(growth.get("child_config") or {}, f)
            child_ckpt = os.path.join(exp_dir, "child.ckpt")
            r = subprocess.run(
                [py, os.path.join(SCRIPT_DIR, "expand.py"),
                 "--parent", parent_ckpt, "--parent-config", parent_cfg_p,
                 "--child-config", child_cfg_p, "--out", child_ckpt],
                capture_output=True, text=True, timeout=900)
            if r.returncode != 0:
                preflight_fail(gid, "foundation_expansion",
                               f"expand.py exited {r.returncode}: "
                               f"{(r.stderr or r.stdout)[-400:]}")
            r = subprocess.run(
                [py, os.path.join(SCRIPT_DIR, "verify-preservation.py"),
                 "--parent", parent_ckpt, "--child", child_ckpt,
                 "--probes", probes_path],
                capture_output=True, text=True, timeout=900)
            if r.returncode != 0:
                ledger("growth_preservation_failed", gestation_id=gid,
                       detail=(r.stdout or r.stderr)[-400:])
                print(f"birth-run: PRESERVATION FAILED for {gid}: "
                      f"{(r.stdout or '').strip()} — growth stillbirth at "
                      "the gate; no dispatch filed, training not invoked",
                      file=sys.stderr)
                sys.exit(5)
            try:
                pres = json.loads(r.stdout.strip().splitlines()[-1])
            except Exception:
                pres = {}
            try:
                womb_bars.require_identity(registry, pres.get("bar_registry"), "preservation verifier")
                if pres.get("bar") != registry["bars"]["preservation"]["max_logit_diff"]:
                    raise womb_bars.BarRegistryError("bar_registry_reader_mismatch: preservation threshold")
            except womb_bars.BarRegistryError as exc:
                preflight_fail(gid, "bar_registry", str(exc))
            ledger("growth_preservation_verified", gestation_id=gid, bar_registry=bar_identity,
                   max_logit_diff=pres.get("max_logit_diff"),
                   n_probes=pres.get("n_probes"))
            g["growth_expansion"] = {
                "child_ckpt": child_ckpt,
                "lineage": child_ckpt + ".lineage.json",
                "preservation": pres}

    # ---- Pre-flight (exit 2), §7c.2 order, REAL_PC last.
    def pf(check, ok, detail):
        ledger("birth_preflight", gestation_id=gid, check=check,
               ok=bool(ok), detail=detail)
        if not ok:
            preflight_fail(gid, check, detail)

    # moratorium, this side: a serving process here is still a breach
    # of the standing rule's spirit and aborts the birth loudly.
    try:
        ps = subprocess.run(["ps", "aux"], capture_output=True, text=True, timeout=10).stdout
    except Exception:
        ps = ""
    serving_local = [ln for ln in ps.splitlines()
                     if re.search(r"\bollama\b|llama-server", ln) and "birth-run" not in ln]
    pf("moratorium", not serving_local,
       f"LLM serving process present on this side: {serving_local[:1]}")

    def run_remote(cmd, timeout=None):
        try:
            argv = [CODYPX, "--route", "1", cmd]
            # The test transport is a Bash script. Windows Python cannot
            # execute a shebang script directly, so route it through Git Bash.
            if os.name == "nt" and not os.path.splitext(CODYPX)[1]:
                bash = shutil.which("bash.exe") or shutil.which("bash") or "bash"
                argv = [bash, *argv]
            r = subprocess.run(argv, capture_output=True, text=True,
                               timeout=timeout or TIMEOUT)
            return r.returncode, (r.stdout or "") + (r.stderr or "")
        except Exception as e:
            return 1, f"probe error: {e}"

    rc, out = run_remote("echo WOMB_ROUTE_OK")
    pf("codypc_route", rc == 0 and "WOMB_ROUTE_OK" in out,
       f"codypc-exec route 1 probe failed (rc={rc}) — routes down or transport failure")

    # Evidence gathering (best effort; absent markers fail their check
    # closed — no evidence, no pass). Every marker below is MEASURED
    # on codypc by the probe; nothing is defaulted into existence.
    #
    # Machine facts (Ghost Spectre Windows install, probed fresh
    # 2026-12-01 by the real-corpus stream + the pre-flight repair
    # stream; see docs_dev/womb/real-corpus-spike/real-spike-results.md):
    #   COMPUTERNAME is DESKTOP-D5EBT8P (the Linux-era hostname 'a1'
    #   and the C:\Users\cody\Documents\nvr-emulator anchor are GONE —
    #   the guard anchors rotted, the machine did not change).
    #   Identity evidence set: hostname DESKTOP-D5EBT8P + CPU
    #   'AMD Ryzen 7 3700X' + user 'cody' + GPU pair Quadro K600 /
    #   RX 5700 XT + the WA LAW genie tree in Documents.
    #   There is NO D: drive on this install (letters C,E,G,H,I,J,K).
    #   The genie/Data space (WA LAW tree, training workspace) lives
    #   on C: (159.9 GB free at probe time) — data_volume measures C:
    #   and names it. The base model lives on I: (see BASE below).
    #   Base model: the 4 HF safetensors shards of Qwen2.5-7B-Instruct
    #   sit BARE in I:\Downloads (no config.json beside them):
    #   4976698672 + 4999802720 + 4915916176 + 1168138808
    #   = 16060556376 bytes total. BASE_HASH_OK is YES only when every
    #   shard's live SHA-256 equals the pins embedded in the probe
    #   (pins measured on codypc 2026-12-01, repair stream).
    ID_CMD = (
        "powershell -NoProfile -NonInteractive -Command \""
        "Write-Output ('HOSTNAME=' + $env:COMPUTERNAME); "
        "Write-Output ('USER_NAME=' + $env:USERNAME); "
        "$cpu=(Get-CimInstance Win32_Processor | Select-Object -First 1).Name; "
        "Write-Output ('CPU_NAME=' + $cpu); "
        "$gpus=(Get-CimInstance Win32_VideoController | "
        "ForEach-Object {$_.Name}) -join ';'; "
        "Write-Output ('GPU_5700XT=' + $(if ($gpus -match '5700 XT') "
        "{'OK'} else {'MISSING'})); "
        "Write-Output ('GPU_K600=' + $(if ($gpus -match 'K600') "
        "{'OK'} else {'MISSING'})); "
        "if (Test-Path 'C:\\Users\\cody\\Documents\\WA LAW ALL FILES\\genie') "
        "{Write-Output 'GENIE_TREE=OK'} else {Write-Output 'GENIE_TREE=MISSING'}\""
    )
    EV_CMD = (
        "powershell -NoProfile -NonInteractive -Command \""
        "Write-Output ('HOSTNAME=' + $env:COMPUTERNAME); "
        "Write-Output ('USER_NAME=' + $env:USERNAME); "
        "$cpu=(Get-CimInstance Win32_Processor | Select-Object -First 1).Name; "
        "Write-Output ('CPU_NAME=' + $cpu); "
        "$gpus=(Get-CimInstance Win32_VideoController | "
        "ForEach-Object {$_.Name}) -join ';'; "
        "Write-Output ('GPU_5700XT=' + $(if ($gpus -match '5700 XT') "
        "{'OK'} else {'MISSING'})); "
        "Write-Output ('GPU_K600=' + $(if ($gpus -match 'K600') "
        "{'OK'} else {'MISSING'})); "
        "if (Test-Path 'C:\\Users\\cody\\Documents\\WA LAW ALL FILES\\genie') "
        "{Write-Output 'GENIE_TREE=OK'} else {Write-Output 'GENIE_TREE=MISSING'}; "
        "Write-Output 'DATA_VOLUME=C'; "
        "$d=Get-PSDrive -Name C -ErrorAction SilentlyContinue; "
        "if ($d) {Write-Output ('DATA_FREE_GB=' + [math]::Round($d.Free/1GB,1))}; "
        "$svc=@(Get-Process -ErrorAction SilentlyContinue | "
        "Where-Object {$_.ProcessName -match 'ollama|llama-server'}); "
        "Write-Output ('SERVING_PROCS=' + $svc.Count); "
        "$gj=@(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | "
        "Where-Object {$_.Name -match 'ollama|llama-server|llama-cli' -or "
        "($_.Name -match '^python' -and $_.CommandLine -match "
        "'unsloth|torchrun|train-foundation|gpu_stress')}); "
        "Write-Output ('GPU_JOBS=' + $gj.Count); "
        "$bd='I:\\Downloads'; Write-Output ('BASE_PATH=' + $bd); "
        "$sh=@(Get-ChildItem ($bd + '\\model-?????-of-00004.safetensors') "
        "-File -ErrorAction SilentlyContinue | Sort-Object Name); "
        "Write-Output ('BASE_SHARDS=' + $sh.Count); "
        "$tb=0; foreach ($s in $sh) {$tb += $s.Length}; "
        "Write-Output ('BASE_BYTES=' + $tb)\""
    )
    # The hash probe is SEPARATE and LAZY: hashing 16 GB on codypc is
    # minutes of disk time (measured 2026-12-01 under load), so it
    # runs only when pre-flight actually reaches base_model_integrity
    # — a run failing any cheaper check never pays for it. YES only
    # when all 4 shards exist and every live SHA-256 equals its pin.
    HASH_CMD = (
        "powershell -NoProfile -NonInteractive -Command \""
        "$bd='I:\\Downloads'; "
        "$sh=@(Get-ChildItem ($bd + '\\model-?????-of-00004.safetensors') "
        "-File -ErrorAction SilentlyContinue | Sort-Object Name); "
        "$pins=@{'model-00001-of-00004.safetensors'='D5C75BC7EA16C12EAEC7EF67AF3D651B60D70F45FEFC744D705E15D8313D12F8';"
        "'model-00002-of-00004.safetensors'='3D435BE99F5C461AB14A44B677C6598D555E1C7F3BA89EE08F8B783ABF579695';"
        "'model-00003-of-00004.safetensors'='4F0CA72802935151404F56B66C4444301139B6FC421C7FCF07D09E662844C53A';"
        "'model-00004-of-00004.safetensors'='31D37E1B820B2521151AE6551AB18B1CF4FFD239D9AE0A17D718CFCD11EC32F2'}; "
        "$ok='YES'; if ($sh.Count -ne 4) {$ok='NO'} else "
        "{foreach ($s in $sh) {if ((Get-FileHash $s.FullName "
        "-Algorithm SHA256).Hash -ne $pins[$s.Name]) {$ok='NO'}}}; "
        "Write-Output ('BASE_HASH_OK=' + $ok)\""
    )
    EVIDENCE_TIMEOUT = int(os.environ.get("WOMB_EVIDENCE_TIMEOUT", "1200"))
    _, ev_out = run_remote(EV_CMD)
    ev = {}
    for line in ev_out.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            ev[k.strip()] = v.strip()

    # GPU stability: a probe is liveness, NOT stability. Passes only
    # when a real stability verification command (contract-set, run on
    # codypc) exits 0.
    stab_cmd = os.environ.get("WOMB_GPU_STABILITY_CMD")
    if stab_cmd:
        rc, _ = run_remote(stab_cmd)
        pf("gpu_stability", rc == 0,
           f"GPU stability verification command exited {rc}")
    else:
        pf("gpu_stability", ev.get("GPU_STABILITY") == "OK",
           "no GPU stability evidence — a liveness probe is not a "
           "stability check (llm_finetuning_ops); set "
           "WOMB_GPU_STABILITY_CMD to a real stability verification")

    contract = g.get("contract") or {}
    need_gb = (contract.get("envelope") or {}).get("disk_gb")
    try:
        free_gb = float(ev.get("DATA_FREE_GB", ""))
    except ValueError:
        free_gb = None
    # The volume measured is the one holding the genie/Data space on
    # this install (C:); the check names it in ledger + stderr alike.
    # There is no D: drive on this install — the old Get-PSDrive D
    # probe measured a volume that does not exist.
    data_vol = ev.get("DATA_VOLUME") or "unmeasured"
    pf("data_volume", free_gb is not None and need_gb is not None and free_gb >= float(need_gb),
       f"data volume {data_vol}: measured free={ev.get('DATA_FREE_GB')!r} GB "
       f"vs contract envelope disk_gb={need_gb!r} "
       f"(volume measured: {data_vol})")

    if g.get("class") == "foundation":
        # Foundation parent integrity is measured LOCALLY, here, only
        # when pre-flight reaches this check (lazy, like the 16 GB
        # base hash probe): the parent artifact lives on this side,
        # so PARENT_HASH comes from parent_evidence() hashing the
        # actual file the growth contract names — never from the
        # contract's own claim and never from a remote marker.
        growth = contract.get("growth") or {}
        want = growth.get("parent_ckpt_hash")
        child_cfg = growth.get("child_config") or {}
        is_seed = (growth.get("target_step") == "F0"
                   and (child_cfg.get("growth") or {}).get("event") == "seed")
        pev = parent_evidence(g)
        ev.update(pev)
        ledger("parent_evidence", gestation_id=gid,
               artifact=pev.get("PARENT_ARTIFACT"),
               path=pev.get("PARENT_PATH"),
               measured_hash=pev.get("PARENT_HASH"),
               contract_hash=want)
        if is_seed and not want and pev["PARENT_ARTIFACT"] == "UNSPECIFIED":
            pf("base_model_integrity", True,
               "seed gestation (F0, event=seed): lineage origin, no "
               "parent artifact exists to verify")
        elif pev["PARENT_ARTIFACT"] != "PRESENT":
            pf("base_model_integrity", False,
               f"parent_artifact_missing: growth.parent_ckpt="
               f"{pev.get('PARENT_PATH')!r} is not a file on this "
               "side — the lineage head artifact the contract names "
               "is absent, so there is no parent evidence to verify")
        elif not want:
            pf("base_model_integrity", False,
               "parent_hash_unbound: contract growth.parent_ckpt_hash "
               "is missing — the contract never bound a parent hash, "
               f"so measured PARENT_HASH={pev.get('PARENT_HASH')!r} "
               "has nothing to match against")
        elif pev["PARENT_HASH"] != want:
            pf("base_model_integrity", False,
               f"parent_hash_mismatch: measured PARENT_HASH="
               f"{pev['PARENT_HASH']} != contract "
               f"growth.parent_ckpt_hash={want} — the parent artifact "
               f"at {pev.get('PARENT_PATH')!r} was swapped or "
               "corrupted after the contract bound its hash")
        else:
            pf("base_model_integrity", True,
               f"foundation parent verified locally: PARENT_HASH="
               f"{pev['PARENT_HASH']} == contract parent_ckpt_hash "
               f"(artifact {pev.get('PARENT_PATH')!r}, hashed at "
               "pre-flight time)")
    else:
        # Lazy hash evidence: only now, with every cheaper check
        # behind us, pay for hashing 16 GB on codypc.
        _, hash_out = run_remote(HASH_CMD, timeout=EVIDENCE_TIMEOUT)
        for line in hash_out.splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                if k.strip() == "BASE_HASH_OK":
                    ev["BASE_HASH_OK"] = v.strip()
        try:
            shards = int(ev.get("BASE_SHARDS", ""))
            nbytes = int(ev.get("BASE_BYTES", ""))
        except ValueError:
            shards, nbytes = -1, -1
        pf("base_model_integrity",
           shards == 4 and 12_000_000_000 <= nbytes <= 18_000_000_000
           and ev.get("BASE_HASH_OK") == "YES",
           "Qwen2.5-7B-Instruct integrity (measured at "
           f"{ev.get('BASE_PATH')!r}: shards={ev.get('BASE_SHARDS')!r}, "
           f"bytes={ev.get('BASE_BYTES')!r}, hash_ok={ev.get('BASE_HASH_OK')!r}; "
           "need 4 shards, ~15 GB, every shard SHA-256 matching the "
           "pinned reference — absent evidence fails this check)")

    pf("gpu_exclusive",
       ev.get("GPU_JOBS") == "0" and ev.get("SERVING_PROCS") == "0",
       "another GPU job or an LLM serving process is present on codypc "
       f"(measured GPU_JOBS={ev.get('GPU_JOBS')!r}, "
       f"SERVING_PROCS={ev.get('SERVING_PROCS')!r}; moratorium check included)")

    # REAL_PC, re-probed as the FINAL pre-flight act (Review Focus #2),
    # with the light identity command (no hashing). Identity evidence
    # set for the Ghost Spectre Windows install (2026-12-01): hostname
    # DESKTOP-D5EBT8P, Ryzen 7 3700X, user cody, the Quadro K600 /
    # RX 5700 XT pair, and the WA LAW genie tree. A machine lacking
    # any element fails — including this house's own Linux-era ghost
    # (hostname 'a1' no longer proves anything).
    _, id_out = run_remote(ID_CMD)
    idv = {}
    for line in id_out.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            idv[k.strip()] = v.strip()
    pf("real_pc_identity",
       idv.get("HOSTNAME", "").lower() == "desktop-d5ebt8p"
       and "Ryzen 7 3700X" in idv.get("CPU_NAME", "")
       and idv.get("USER_NAME") == "cody"
       and idv.get("GPU_5700XT") == "OK"
       and idv.get("GPU_K600") == "OK"
       and idv.get("GENIE_TREE") == "OK",
       f"REAL_PC identity, final probe measured: "
       f"hostname={idv.get('HOSTNAME')!r}, cpu={idv.get('CPU_NAME')!r}, "
       f"user={idv.get('USER_NAME')!r}, gpu_5700xt={idv.get('GPU_5700XT')!r}, "
       f"gpu_k600={idv.get('GPU_K600')!r}, genie_tree={idv.get('GENIE_TREE')!r} "
       "(need DESKTOP-D5EBT8P + Ryzen 7 3700X + cody + K600/5700 XT "
       "pair + WA LAW genie tree)")

    # ---- Dispatch (exit 0): file the gated job record; never train.
    spec = importlib.util.spec_from_file_location(
        "gestation", os.path.join(SCRIPT_DIR, "gestation.py"))
    gm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gm)
    gm.transition(g, "birthing",
                  "birth dispatched via birth-run.sh (gated job filed, "
                  "signed readiness record attached)", now())
    births = os.path.join(MEM, "womb-births")
    os.makedirs(births, exist_ok=True)
    method = {"tool": "Unsloth Studio",
              "kind": "full_fine_tune" if (contract.get("hyperparameters") or {}).get("full_fine_tune")
                      else "adapter_lora",
              "hyperparameters": contract.get("hyperparameters") or {},
              "checkpoint_volume": f"codypc volume {ev.get('DATA_VOLUME', 'C')}: "
                                   "(genie/Data space, measured by data_volume)",
              "process": "plain process, no wrapper restarts it"}
    record = {"gestation_id": gid, "status": "dispatched",
              "dispatched_at": now(), "corpus_hash": frozen, "bar_registry": bar_identity,
              "gate_signature": sig, "readiness": fresh,
              "stored_readiness": readiness,
              "human_allowlist": fresh["placenta_rescreen"]["human_allowlist"],
              "method": method, "artifact": None}
    if g.get("growth_expansion"):
        record["growth_expansion"] = g["growth_expansion"]
        record["birth_kind"] = "growth"
    with open(os.path.join(births, f"{gid}.birth-record.json"), "w") as f:
        json.dump(record, f, indent=1)
    with open(os.path.join(births, f"{gid}.dispatch.json"), "w") as f:
        json.dump({"job": "womb_birth", **record}, f, indent=1)
    state["lastUpdated"] = now()
    tmp = STATE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=1)
    os.replace(tmp, STATE)
    ledger("birth_dispatched", gestation_id=gid, corpus_hash=frozen,
           human_allowlist_hash=fresh["placenta_rescreen"]["human_allowlist"]["sha256"],
           method=method["kind"])
    print(f"birth-run: DISPATCHED {gid} (gated job filed; gestation -> birthing)")
    return 0


sys.exit(main())
PYEOF
