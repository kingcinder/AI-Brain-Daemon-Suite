#!/bin/bash
# birth-run.sh — the Womb's parturition dispatch (plan Task 6, spec
# §7c). FAIL CLOSED, always:
#   exit 3 = REFUSED (no/invalid Atlas-gate birth signature, stored
#     readiness not at_term, corpus hash no longer matches the frozen
#     hash, or the corpus is the spike's fallback corpus —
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
WORKSPACE="${WORKSPACE:-$HOME/.atlas-brain/workspace}"
export WORKSPACE WOMB_SCRIPT_DIR="$SCRIPT_DIR"
exec python3 - "$@" <<'PYEOF'
import importlib.util, json, os, re, subprocess, sys
from datetime import datetime, timezone

WS = os.environ["WORKSPACE"]
MEM = os.path.join(WS, "memory")
STATE = os.path.join(MEM, "womb-state.json")
LEDGER = os.path.join(MEM, "womb-ledger.jsonl")
SCRIPT_DIR = os.environ["WOMB_SCRIPT_DIR"]
CODYPX = os.environ.get("WOMB_CODYPX_EXEC") or os.path.expanduser("~/workspace/bin/codypc-exec")
TIMEOUT = int(os.environ.get("WOMB_PROBE_TIMEOUT", "30"))
FALLBACK_TIER = "harness_transcript_unadjudicated"


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ledger(event, **fields):
    rec = {"ts": now(), "event": event}
    rec.update(fields)
    os.makedirs(MEM, exist_ok=True)
    with open(LEDGER, "a") as f:
        f.write(json.dumps(rec) + "\n")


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
    if sig.get("signed_by") != "atlas-gate":
        refuse(gid, "birth_signature_invalid",
               f"signed_by {sig.get('signed_by')!r} != 'atlas-gate'")
    if not sig.get("at") or not sig.get("readiness_round"):
        refuse(gid, "birth_signature_invalid",
               "signature record missing 'at' or 'readiness_round'")

    readiness = g.get("readiness") or {}
    if readiness.get("at_term") is not True:
        refuse(gid, "readiness_not_at_term",
               f"stored readiness at_term is {readiness.get('at_term')!r}, not true")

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
            preflight_fail(gid, "foundation_parent_ckpt",
                           "growth.parent_ckpt missing or not a file — "
                           "the parent checkpoint must be present for "
                           "expansion")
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
        ledger("growth_preservation_verified", gestation_id=gid,
               max_logit_diff=pres.get("max_logit_diff"),
               n_probes=pres.get("n_probes"))
        g["growth_expansion"] = {
            "child_ckpt": child_ckpt,
            "lineage": child_ckpt + ".lineage.json",
            "preservation": pres}

    # ---- Pre-flight (exit 2), §7c.2 order, REAL_PC last.
    def pf(check, ok, detail):
        ledger("birth_preflight", gestation_id=gid, check=check, ok=bool(ok))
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
            r = subprocess.run([CODYPX, "--route", "1", cmd],
                               capture_output=True, text=True,
                               timeout=timeout or TIMEOUT)
            return r.returncode, (r.stdout or "") + (r.stderr or "")
        except Exception as e:
            return 1, f"probe error: {e}"

    rc, out = run_remote("echo WOMB_ROUTE_OK")
    pf("codypc_route", rc == 0 and "WOMB_ROUTE_OK" in out,
       f"codypc-exec route 1 probe failed (rc={rc}) — routes down or transport failure")

    # Evidence gathering (best effort; absent markers fail their check
    # closed — no evidence, no pass).
    ps_cmd = (
        "powershell -NoProfile -NonInteractive -Command \""
        "Write-Output ('HOSTNAME=' + $env:COMPUTERNAME); "
        "$cpu=(Get-CimInstance Win32_Processor | Select-Object -First 1).Name; "
        "Write-Output ('CPU_NAME=' + $cpu); "
        "if (Test-Path 'C:\\Users\\cody\\Documents\\nvr-emulator') "
        "{Write-Output 'ANCHOR=OK'} else {Write-Output 'ANCHOR=MISSING'}; "
        "$d=Get-PSDrive -Name D -ErrorAction SilentlyContinue; "
        "if ($d) {Write-Output ('DATA_FREE_GB=' + [math]::Round($d.Free/1GB,1))}; "
        "$svc=@(Get-Process -ErrorAction SilentlyContinue | "
        "Where-Object {$_.ProcessName -match 'ollama|llama-server'}); "
        "Write-Output ('SERVING_PROCS=' + $svc.Count)\""
    )
    _, ev_out = run_remote(ps_cmd)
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
    pf("data_volume", free_gb is not None and need_gb is not None and free_gb >= float(need_gb),
       f"Data volume headroom unverified or insufficient "
       f"(free={ev.get('DATA_FREE_GB')!r} GB, contract envelope disk_gb={need_gb!r})")

    if g.get("class") == "foundation":
        want = ((contract.get("growth") or {}).get("parent_checkpoint_hash"))
        pf("base_model_integrity", bool(want) and ev.get("PARENT_HASH") == want,
           "foundation parent checkpoint hash not verified on codypc")
    else:
        try:
            shards = int(ev.get("BASE_SHARDS", ""))
            nbytes = int(ev.get("BASE_BYTES", ""))
        except ValueError:
            shards, nbytes = -1, -1
        pf("base_model_integrity",
           shards == 4 and 12_000_000_000 <= nbytes <= 18_000_000_000
           and ev.get("BASE_HASH_OK") == "YES",
           "Qwen2.5-7B-Instruct integrity not verified on codypc "
           "(need 4 shards, ~15 GB, hash-verified)")

    pf("gpu_exclusive",
       ev.get("GPU_JOBS") == "0" and ev.get("SERVING_PROCS") == "0",
       "another GPU job or an LLM serving process is present on codypc "
       "(moratorium check included)")

    # REAL_PC, re-probed as the FINAL pre-flight act (Review Focus #2).
    _, id_out = run_remote(ps_cmd)
    idv = {}
    for line in id_out.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            idv[k.strip()] = v.strip()
    pf("real_pc_identity",
       idv.get("HOSTNAME", "").lower() == "a1"
       and "Ryzen 7 3700X" in idv.get("CPU_NAME", "")
       and idv.get("ANCHOR") == "OK",
       f"REAL_PC identity not proven on the final probe "
       f"(hostname={idv.get('HOSTNAME')!r}, cpu={idv.get('CPU_NAME')!r}, "
       f"anchor={idv.get('ANCHOR')!r})")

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
              "checkpoint_volume": "codypc Data volume",
              "process": "plain process, no wrapper restarts it"}
    record = {"gestation_id": gid, "status": "dispatched",
              "dispatched_at": now(), "corpus_hash": frozen,
              "gate_signature": sig, "readiness": readiness,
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
           method=method["kind"])
    print(f"birth-run: DISPATCHED {gid} (gated job filed; gestation -> birthing)")
    return 0


sys.exit(main())
PYEOF
