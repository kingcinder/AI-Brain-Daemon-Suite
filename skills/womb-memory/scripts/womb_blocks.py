"""Bounded manual training blocks and explicit checkpoint resume."""
import argparse
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import time
import warnings

import torch

import womb_bars
import womb_identity
import womb_stability
import womb_environment
import womb_ledger
import womb_mode

RUN_ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,95}")
TRAINER = womb_stability._trainer()


def _encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(value):
    return hashlib.sha256(_encode(value)).hexdigest()


def _publish(path, writer):
    pending = path.with_suffix(path.suffix + ".partial")
    with pending.open("xb") as stream:
        writer(stream)
        stream.flush()
        os.fsync(stream.fileno())
    measured = TRAINER.sha256_file(pending)
    if TRAINER.sha256_file(pending) != measured:
        raise OSError("checkpoint_readback_hash_mismatch")
    pending.replace(path)
    return measured


def _json(path, data):
    return _publish(path, lambda stream: stream.write(_encode(data) + b"\n"))


def _stack_fingerprint(mode):
    if mode == "rocm":
        fingerprint = womb_stability.rocm_stack()[1]
    elif mode == "directml":
        fingerprint = womb_stability.directml_stack()[1]
    else:
        return None
    if not isinstance(fingerprint, str) or not re.fullmatch(r"[0-9a-f]{64}", fingerprint):
        raise ValueError("training_stack_fingerprint_invalid")
    return fingerprint


def _bind_stack_identity(identity, mode, fingerprint):
    if mode not in ("rocm", "directml"):
        return dict(identity)
    if not isinstance(fingerprint, str) or not re.fullmatch(r"[0-9a-f]{64}", fingerprint):
        raise ValueError("training_stack_fingerprint_invalid")
    return {**identity, "stack_fingerprint_sha": fingerprint}


def _require_stack_match(expected, observed):
    if expected != observed:
        raise ValueError("training_stack_fingerprint_changed")


class LowRankProjection(torch.nn.Module):
    def __init__(self, base, rank, scale):
        super().__init__()
        self.weight = base.weight
        self.bias = base.bias
        self.factor_a = torch.nn.Parameter(torch.empty(rank, base.in_features))
        self.factor_b = torch.nn.Parameter(torch.zeros(base.out_features, rank))
        torch.nn.init.kaiming_uniform_(self.factor_a, a=math.sqrt(5))
        self.scale = scale

    def forward(self, inputs):
        linear = torch.nn.functional.linear
        return linear(inputs, self.weight, self.bias) + self.scale * linear(
            linear(inputs, self.factor_a), self.factor_b)


def build_model(config, factors):
    model = TRAINER.fm.FoundationLM.from_config(config)
    if factors is None:
        return model
    if not isinstance(factors, dict) or set(factors) != {"projection", "rank", "scale"}:
        raise ValueError("low_rank_config_invalid")
    projection, rank, scale = (factors[k] for k in ("projection", "rank", "scale"))
    if (not isinstance(projection, str)
            or not re.fullmatch(r"blocks\.\d+\.(qkv|attn_out|mlp_up|mlp_down)", projection)):
        raise ValueError("low_rank_projection_refused")
    parent_path, _, name = projection.rpartition(".")
    owner = model.get_submodule(parent_path)
    base = getattr(owner, name)
    if (type(rank) is not int or not 0 < rank <= min(base.in_features, base.out_features)
            or type(scale) not in (int, float) or not math.isfinite(scale) or scale <= 0):
        raise ValueError("low_rank_rank_or_scale_invalid")
    model.requires_grad_(False)
    setattr(owner, name, LowRankProjection(base, rank, scale))
    return model


def _restore(restore_dir, identity):
    report = Path(restore_dir) / "run.json"
    previous = json.loads(report.read_bytes())
    if previous["identity"] != identity:
        raise ValueError("resume_identity_mismatch")
    if (identity.get("backend") in ("rocm", "directml")
            and previous.get("stack_fingerprint_sha") != identity.get("stack_fingerprint_sha")):
        raise ValueError("resume_stack_fingerprint_mismatch")
    receipts = sorted(report.parent.glob("block-*.json"))
    if not receipts:
        raise ValueError("resume_has_no_verified_block")
    receipt = json.loads(receipts[-1].read_bytes())
    if (identity.get("backend") in ("rocm", "directml")
            and receipt.get("stack_fingerprint_sha") != identity.get("stack_fingerprint_sha")):
        raise ValueError("resume_stack_fingerprint_mismatch")
    checkpoint = receipts[-1].with_suffix(".pt")
    if TRAINER.sha256_file(checkpoint) != receipt["checkpoint_hash"]:
        raise ValueError("resume_checkpoint_hash_mismatch")
    saved = torch.load(checkpoint, map_location="cpu", weights_only=True)
    mandatory = {"state_dict", "optimizer_state", "rng_state", "step", "cursor", "identity",
                 "config", "parent_hash", "mix_manifest_hash", "config_hash"}
    if identity.get("backend") in ("rocm", "directml"):
        mandatory.add("stack_fingerprint_sha")
    if (not mandatory <= saved.keys() or saved["identity"] != identity
            or saved["config_hash"] != digest({"model": saved["config"], "factors": identity["factors"]})
            or saved["config_hash"] != identity["config_hash"]
            or saved["step"] != receipt["step"] or saved["cursor"] != receipt["cursor"]
            or saved["parent_hash"] != identity["parent_hash"]
            or saved["mix_manifest_hash"] != identity["mix_manifest_hash"]
            or (identity.get("backend") in ("rocm", "directml")
                and saved.get("stack_fingerprint_sha") != identity.get("stack_fingerprint_sha"))):
        raise ValueError("resume_checkpoint_incomplete")
    return saved


def _mix(plan, fixture, registry, root):
    manifest = plan["mix"]
    fractions = registry["bars"]["diet"]
    categories = manifest["categories"]
    if set(categories) != {"new", "replay", "anchor"}:
        raise ValueError("mix_categories_invalid")
    rows = []
    for label in ("new", "replay", "anchor"):
        entries = categories[label]
        if not isinstance(entries, list):
            raise ValueError("mix_category_not_a_row_list")
        rows.extend(entries)
    keys = [(row.get("lot_hash"), row.get("row_id")) for row in rows]
    if not rows or len(keys) != len(set(keys)):
        raise ValueError("mix_empty_or_duplicate_rows")
    if not fixture:
        from womb_lots import LotIntake, recalls
        memory = Path(plan["memory"])
        if memory.resolve() != root.parent.resolve():
            raise ValueError("mix_memory_root_mismatch")
        intake = LotIntake(memory / "womb-lots", plan["child"], recalls(memory))
        for row in rows:
            refusal = intake.refusal(row)
            if refusal or row.get("training_eligible") is not True:
                raise ValueError(f"mix_row_refused:{row.get('row_id')}:{refusal or 'training_ineligible'}")
        supplied = [row.get("provenance_kind") for row in categories["anchor"]]
        if any(kind != "non_self_anchor" for kind in supplied):
            raise ValueError("mix_anchor_provenance_invalid")
    anchor_floor = fractions["first_growth_anchor_min"] if plan.get("rung") == "F1" else fractions["anchor_min"]
    if len(categories["anchor"]) / len(rows) < anchor_floor:
        raise ValueError("womb_anchor_floor")
    if len(categories["replay"]) / len(rows) < fractions["replay_min"]:
        first = (manifest.get("replay_exempt") == "no_prior_corpus"
                 and manifest.get("prior_rows_available") == 0
                 and not categories["replay"] and plan.get("cycle") == 1)
        if not first:
            raise ValueError("womb_replay_floor")
        if not fixture:
            prior = Path(plan["memory"]) / "womb-corpus" / plan["child"] / "training-versions"
            if not prior.is_dir() or any(prior.iterdir()):
                raise ValueError("mix_first_cycle_evidence_missing_or_conflicting")
    return manifest, rows


def _preflight(plan, registry, output, model, mode, warnings_context,
               expected_stack_fingerprint=None):
    fixture = mode in ("fixture", "degraded")
    if fixture:
        if mode == "degraded":
            memory = Path(plan["memory"])
            if memory.resolve() != output.parent.resolve():
                raise ValueError("degraded_memory_root_mismatch")
            ledger, _ = womb_ledger.read(memory / "womb-ledger.jsonl")
            if womb_mode.current(ledger)["mode"] != "cpu_degraded":
                raise ValueError("cpu_degraded_mode_not_signed")
        if model.cfg["d_model"] > 64 or model.cfg["n_layers"] > 2 or model.cfg["vocab_size"] > 512:
            raise ValueError("fixture_model_scale_exceeded")
        return torch.device("cpu"), min(45, plan.get("block_seconds", 45)), 0
    if model.cfg["d_model"] != 256 or model.cfg["vocab_size"] != 32768:
        raise ValueError("foundation_shape_refused")
    if plan.get("rung") not in ("F0", "F1", "F2", "F3"):
        raise ValueError("rung_requires_hardware_not_owned")
    memory = Path(plan["memory"])
    ledger, _ = womb_ledger.read(memory / "womb-ledger.jsonl")
    if womb_mode.current(ledger)["mode"] == "cpu_degraded":
        raise ValueError("directml_refused_in_cpu_degraded_mode")
    admission_path = memory / "womb-gate" / f"{plan['child']}.training-signed.json"
    admission = json.loads(admission_path.read_bytes())
    womb_bars.require_identity(registry, admission.get("bar_registry"), "training signature")
    if (not womb_identity.is_gate_signer(admission.get("signed_by")) or not admission.get("at")
            or admission.get("plan_hash") != digest(plan)):
        raise ValueError("training_signature_invalid")
    if type(plan.get("disk_bytes")) is not int or plan["disk_bytes"] <= 0:
        raise ValueError("data_volume_reservation_invalid")
    if (output.drive.casefold() != plan.get("data_volume", "").casefold()
            or shutil.disk_usage(output).free < plan["disk_bytes"]):
        raise ValueError("data_volume_or_free_space_failed")
    state = json.loads((memory / "womb-state.json").read_bytes())
    environment = womb_environment.sample(memory, state)
    if not environment["dispatch_allowed"]:
        raise ValueError(f"training_environment_refused:{environment['findings']}")
    if plan.get("founder"):
        founder = plan["founder"]
        member = next((value for value in state["gestations"] if value["id"] == plan["child"]), {})
        if (plan.get("parent") or member.get("founder_checkpoint_hash") != founder.get("sha256")
                or TRAINER.sha256_file(founder["path"]) != founder.get("sha256")):
            raise ValueError("training_founder_checkpoint_unpinned")
    if plan.get("parent"):
        head = state["lineages"][plan["lineage"]]
        if (TRAINER.sha256_file(plan["parent"]["path"]) != plan["parent"]["sha256"]
                or head["head"] != plan["parent"]["member"]
                or head["head_hash"] != plan["parent"]["sha256"]):
            raise ValueError("training_parent_is_not_lineage_head")
    stack = womb_stability.directml_stack if mode == "directml" else womb_stability.rocm_stack
    device, fingerprint, _ = stack()
    if expected_stack_fingerprint is not None:
        _require_stack_match(expected_stack_fingerprint, fingerprint)
    held = womb_stability.standing(womb_stability.read_attempts(memory / "womb-stability"), fingerprint)
    minimum = {"F0": "S1", "F1": "S3", "F2": "S3", "F3": "S4"}[plan["rung"]]
    if plan.get("depth_insertion"):
        minimum = "S4"
    if held is None or womb_stability.GATES.index(held) < womb_stability.GATES.index(minimum):
        raise ValueError(f"training_stability_unqualified:{minimum}")
    warnings_context.enter_context(warnings.catch_warnings())
    warnings.filterwarnings("error", message=r".*(?:fall back|fallback).*CPU.*")
    x = torch.tensor([[1.0, 2.0], [3.0, 4.0]]).to(device)
    if (x @ x).cpu().tolist() != [[7.0, 10.0], [15.0, 22.0]]:
        raise ValueError("rocm_matmul_mismatch")
    cap = registry["bars"]["stability"][held]["block_cap_seconds"]
    pause = 60 if held in ("S1", "S2") else 0
    return device, min(cap, plan.get("block_seconds", cap)), pause


def require_preservation(registry, record, parent_hash, expanded_hash):
    proof = registry["bars"]["preservation"]
    womb_bars.require_identity(registry, record.get("bar_registry"), "expansion record")
    delta, count = record.get("max_logit_diff"), record.get("n_probes")
    if (type(delta) not in (float, int) or not 0 <= delta < proof["max_logit_diff"]
            or type(count) is not int or count < proof["minimum_probes"]
            or record.get("dtype") != proof["dtype"] or record.get("eval_mode") is not True
            or record.get("negative_control") is not True or record.get("preserved") is not True
            or record.get("parent_hash") != parent_hash or record.get("expanded_hash") != expanded_hash):
        raise ValueError("womb_preservation_verified: post-expansion training refused")


def _optimizer(model):
    return torch.optim.SGD((parameter for parameter in model.parameters() if parameter.requires_grad),
                           lr=0.01, momentum=0.9, foreach=False)


def _load_parent(model, parent, base_dir, factors):
    if parent is None:
        return {}
    path = Path(parent["path"]).resolve()
    if path.is_relative_to(base_dir.resolve()) or TRAINER.sha256_file(path) != parent["sha256"]:
        raise ValueError("training_parent_hash_or_location_invalid")
    saved = torch.load(path, map_location="cpu", weights_only=True)
    result = model.load_state_dict(saved["state_dict"], strict=False)
    missing = {f"{factors['projection']}.factor_{key}" for key in ("a", "b")} if factors else set()
    if result.unexpected_keys or set(result.missing_keys) not in (set(), missing):
        raise ValueError("parent_tensor_layout_mismatch")
    frozen = (saved.get("founder") or {}).get("frozen_tensors", saved.get("frozen_tensors", []))
    for name, tensor in model.named_parameters():
        if name in frozen:
            tensor.requires_grad_(False)
    return {key: saved[key] for key in ("event_state", "initial_episode_state", "flow_state") if key in saved} | {
        "frozen_tensors": sorted(frozen)
    }


def _process_identity(pid):
    if sys.platform == "linux":
        try:
            fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
            return None if fields[0] == "Z" else fields[19]
        except FileNotFoundError:
            return None
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.GetProcessTimes.argtypes = (wintypes.HANDLE, *(ctypes.POINTER(wintypes.FILETIME),) * 4)
        kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        kernel.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
        kernel.WaitForSingleObject.restype = wintypes.DWORD
        query_limited_information = 0x1000
        synchronize = 0x00100000
        handle = kernel.OpenProcess(query_limited_information | synchronize, False, pid)
        if not handle:
            if ctypes.get_last_error() == 87:
                return None
            raise OSError("process_identity_unavailable")
        try:
            wait_result = kernel.WaitForSingleObject(handle, 0)
            if wait_result == 0:
                return None
            if wait_result != 0x102:
                raise OSError("process_liveness_unavailable")
            created, exited, kernel_time, user_time = [wintypes.FILETIME() for _ in range(4)]
            if not kernel.GetProcessTimes(handle, *(ctypes.byref(f) for f in
                                                     (created, exited, kernel_time, user_time))):
                raise OSError("process_identity_unavailable")
            if exited.dwHighDateTime or exited.dwLowDateTime:
                return None
            return str((created.dwHighDateTime << 32) | created.dwLowDateTime)
        finally:
            kernel.CloseHandle(handle)
    os.kill(pid, 0)
    return str(pid)


def dead_runs(root):
    for run in sorted(Path(root).glob("*/run.json")):
        value = json.loads(run.read_bytes())
        if value.get("host") != socket.gethostname() or (run.parent / "complete.json").exists():
            continue
        if _process_identity(value["pid"]) == value["process_start"]:
            continue
        receipts = sorted(run.parent.glob("block-*.json"))
        last = json.loads(receipts[-1].read_bytes()) if receipts else None
        if last and TRAINER.sha256_file(receipts[-1].with_suffix(".pt")) != last["checkpoint_hash"]:
            raise ValueError("training_progress_checkpoint_corrupted")
        yield {"run_id": value["run_id"], "child": value["identity"]["child"],
               "stack_fingerprint_sha": value.get("stack_fingerprint_sha"),
               "last_verified_block": last}


def run_blocks(plan, root, *, mode="fixture", resume=None, before_commit=None,
               expected_stack_fingerprint=None):
    registry = womb_bars.load_registry()
    root = Path(root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    run_id, child = plan["run_id"], plan["child"]
    if not all(isinstance(value, str) and RUN_ID.fullmatch(value) for value in (run_id, child)):
        raise ValueError("training_run_or_child_id_invalid")
    if mode not in ("fixture", "rocm", "directml", "degraded"):
        raise ValueError("training_mode_invalid")
    stack_fingerprint = _stack_fingerprint(mode)
    if expected_stack_fingerprint is not None:
        _require_stack_match(expected_stack_fingerprint, stack_fingerprint)
    config = plan["config"]
    factors = plan.get("factors")
    steps, block_steps = plan["steps"], plan["block_steps"]
    if not all(type(value) is int and value > 0 for value in (steps, block_steps)):
        raise ValueError("training_step_limits_invalid")
    torch.manual_seed(plan["seed"])
    model = build_model(config, factors)
    manifest, rows = _mix(plan, mode not in ("rocm", "directml"), registry, root)
    config_hash = digest({"model": config, "factors": factors})
    identity = _bind_stack_identity(
        {"child": child, "config_hash": config_hash, "mix_manifest_hash": digest(manifest),
         "parent_hash": (plan.get("parent") or {}).get("sha256"), "factors": factors,
         "bar_registry": womb_bars.identity(registry), "backend": mode},
        mode, stack_fingerprint)
    if plan.get("founder"):
        identity["founder_hash"] = plan["founder"]["sha256"]
    expansion = plan.get("expansion")
    if expansion:
        path = Path(expansion["path"])
        expanded_hash = TRAINER.sha256_file(path)
        if path.resolve().is_relative_to(root) or not identity["parent_hash"]:
            raise ValueError("womb_preservation_verified: expanded or parent artifact missing")
        require_preservation(registry, expansion.get("preservation") or {},
                             identity["parent_hash"], expanded_hash)
        identity["expanded_hash"] = expanded_hash
    elif plan["config"].get("growth", {}).get("event") in ("widen", "deepen", "widen+deepen", "module-rank"):
        raise ValueError("womb_preservation_verified: growth config lacks expansion evidence")
    if resume:
        if not Path(resume).resolve().is_relative_to(root):
            raise ValueError("resume_path_must_be_in_run_store")
        saved = _restore(resume, identity)
        model.load_state_dict(saved["state_dict"])
        inherited_state = {key: saved[key] for key in ("event_state", "initial_episode_state", "flow_state", "frozen_tensors")
                           if key in saved}
        for name, tensor in model.named_parameters():
            if name in inherited_state.get("frozen_tensors", []):
                tensor.requires_grad_(False)
        step, offset = saved["step"], saved["cursor"]["offset"]
    else:
        initial = plan.get("parent") or plan.get("founder")
        if expansion:
            initial = {"path": expansion["path"], "sha256": expanded_hash}
        inherited_state = _load_parent(model, initial, root, factors)
        saved, step, offset = None, 0, 0
    if step >= steps:
        raise ValueError("resume_requires_additional_steps")
    encoding, pad_id = None, None
    if mode in ("rocm", "directml"):
        from womb_alphabet import verified_encoding

        encoding, pad_id = verified_encoding(plan["tokenizer"], config)
    ids, weights = TRAINER._rows_to_batch(rows, config["vocab_size"], encode=encoding)
    if not torch.isfinite(weights).all() or (weights <= 0).any():
        raise ValueError("training_weights_invalid")
    probe_text = plan["probes"]
    if not isinstance(probe_text, list) or not probe_text or not all(isinstance(s, str) for s in probe_text):
        raise ValueError("training_probes_required")
    probe_ids, probe_weights = TRAINER._rows_to_batch([{"text": text} for text in probe_text],
                                                     config["vocab_size"], encode=encoding)
    output = root / run_id
    with ExitStack() as scope:
        if mode in ("rocm", "directml"):
            scope.enter_context(womb_ledger.exclusive(womb_stability.gpu_lock_path()))
        device, cap, pause = _preflight(plan, registry, root, model, mode, scope,
                                        expected_stack_fingerprint=stack_fingerprint)
        if not math.isfinite(cap) or cap <= 0:
            raise ValueError("training_block_cap_invalid")
        model.to(device)
        optimizer = _optimizer(model)
        if mode in ("rocm", "directml"):
            before = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}
            TRAINER.training_step(model, optimizer, ids[:4].to(device), weights[:4].to(device), pad_id=pad_id)
            model.load_state_dict(before)
            optimizer = _optimizer(model)
        if saved:
            optimizer.load_state_dict(saved["optimizer_state"])
            torch.set_rng_state(saved["rng_state"])
        output.mkdir()
        _json(output / "run.json", {"run_id": run_id, "identity": identity,
                                   "stack_fingerprint_sha": stack_fingerprint,
                                   "host": socket.gethostname(), "pid": os.getpid(),
                                   "process_start": _process_identity(os.getpid())})
        probe_ids, probe_weights = probe_ids.to(device), probe_weights.to(device)
        while step < steps:
            deadline = time.monotonic() + cap
            losses = []
            model.train()
            for _ in range(min(block_steps, steps - step)):
                if time.monotonic() >= deadline:
                    break
                indices = [(offset + index) % len(rows) for index in range(min(4, len(rows)))]
                losses.append(TRAINER.training_step(model, optimizer,
                                                   ids[indices].to(device), weights[indices].to(device),
                                                   pad_id=pad_id))
                offset += len(indices)
                step += 1
            if not losses:
                raise TimeoutError("block_no_steps_before_deadline")
            model.eval()
            with torch.no_grad():
                probe_loss = TRAINER.language_loss(model, probe_ids, probe_weights, pad_id=pad_id).item()
            if not 0 <= probe_loss < float("inf"):
                raise ValueError("block_probe_loss_invalid")
            if before_commit:
                before_commit(step)
            cursor = {"corpus_version": manifest["corpus_version"], "offset": offset}
            checkpoint = output / f"block-{step:012d}.pt"
            data = {**inherited_state, "state_dict": {key: tensor.detach().cpu() for key, tensor in model.state_dict().items()},
                    "optimizer_state": optimizer.state_dict(), "rng_state": torch.get_rng_state(),
                    "config": config, "cursor": cursor, "step": step, "identity": identity,
                    "stack_fingerprint_sha": stack_fingerprint,
                    "config_hash": config_hash, "parent_hash": identity["parent_hash"],
                    "mix_manifest_hash": identity["mix_manifest_hash"]}
            checkpoint_hash = _publish(checkpoint, lambda stream: torch.save(data, stream))
            if time.monotonic() > deadline:
                raise TimeoutError("block_checkpoint_exceeded_stability_cap")
            receipt = {"run_id": run_id, "child": child, "cursor": cursor, "step": step,
                       "stack_fingerprint_sha": stack_fingerprint,
                       "loss": losses[-1], "probe_loss": probe_loss, "checkpoint_hash": checkpoint_hash,
                       "at": datetime.now(timezone.utc).isoformat()}
            _json(checkpoint.with_suffix(".json"), receipt)
            for obsolete in sorted(output.glob("block-*.json"))[:-3]:
                obsolete.with_suffix(".pt").unlink(missing_ok=True)
            if pause and step < steps:
                time.sleep(pause)
        _json(output / "complete.json", receipt)
        return receipt


def factor_op_coverage(device, *, observe=None):
    config = TRAINER.fm.tiny_config(d_model=16, n_layers=1, n_heads=2, d_ff=32, vocab_size=128)
    factors = {"projection": "blocks.0.qkv", "rank": 2, "scale": 0.5}
    torch.manual_seed(1604)
    base = build_model(config, None).to(device).eval()
    torch.manual_seed(1604)
    candidate = build_model(config, factors).to(device).eval()
    rows = [{"text": "Small lesson with a nonzero training gradient"}]
    batch, weights = (tensor.to(device) for tensor in TRAINER._rows_to_batch(rows, config["vocab_size"]))
    with torch.no_grad():
        if not torch.equal(base(batch).cpu(), candidate(batch).cpu()):
            raise ValueError("factor_initial_residual_nonzero")
    frozen = {name: value.detach().cpu() for name, value in base.state_dict().items()}
    optimizer = _optimizer(candidate)
    loss = TRAINER.training_step(candidate, optimizer, batch, weights, observe=observe)
    if observe:
        observe("check_updated_and_frozen_tensors")
    updated = candidate.state_dict()
    actual = updated["blocks.0.qkv.factor_b"].detach().cpu()
    if not torch.isfinite(actual).all() or not actual.count_nonzero():
        raise ValueError("factor_b_no_finite_update")
    if not all(torch.equal(before, updated[name].detach().cpu()) for name, before in frozen.items()):
        raise ValueError("factor_frozen_tensor_changed")
    restored = build_model(config, factors)
    restored.load_state_dict({name: tensor.detach().cpu() for name, tensor in updated.items()})
    restored.to(device).eval()
    with torch.no_grad():
        if not torch.equal(restored(batch).cpu(), candidate(batch).cpu()):
            raise ValueError("factor_restore_output_mismatch")
    return {"loss": loss, "initial_output_equal": True, "factor_b_nonzero": int(actual.count_nonzero()),
            "frozen_tensors_equal": len(frozen), "restored_output_equal": True}


def detach_gpu(plan, output, resume=None, stack="rocm"):
    if sys.platform != "win32":
        raise ValueError("detached_gpu_requires_windows")
    plan, output = Path(plan).resolve(), Path(output).resolve()
    payload = json.loads(plan.read_bytes())
    run_id = payload.get("run_id")
    if not isinstance(run_id, str) or not RUN_ID.fullmatch(run_id):
        raise ValueError("training_run_id_invalid")
    stack_fingerprint = _stack_fingerprint(stack)
    output.mkdir(parents=True, exist_ok=True)
    instruction = [sys.executable, str(Path(__file__).resolve()), "--mode", stack,
                   "--plan", str(plan), "--out", str(output),
                   "--expected-stack-fingerprint", stack_fingerprint]
    if resume:
        instruction.extend(("--resume", str(Path(resume).resolve())))
    # Win32_Process.Create receives a single Windows command line, without
    # a command shell. Single quotes in the arguments are escaped for the
    # surrounding PowerShell literal only.
    command = subprocess.list2cmdline(instruction).replace("'", "''")
    script = (
        "$ErrorActionPreference='Stop'; "
        f"$result=Invoke-CimMethod -ClassName Win32_Process -MethodName Create "
        f"-Arguments @{{CommandLine='{command}'}}; "
        "$result | Select-Object ReturnValue,ProcessId | ConvertTo-Json -Compress"
    )
    record = output / f"{run_id}.detached.json"
    with womb_ledger.exclusive(output / "detached.lock"):
        if record.exists() or (output / run_id).exists():
            raise ValueError("training_run_already_dispatched")
        result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden",
                                 "-Command", script], check=True, text=True, capture_output=True,
                                timeout=30, creationflags=subprocess.CREATE_NO_WINDOW)
        evidence = json.loads(result.stdout)
        if evidence.get("ReturnValue") != 0 or type(evidence.get("ProcessId")) is not int:
            raise ValueError(f"detached_launch_refused:{evidence.get('ReturnValue')}")
        receipt = {"pid": evidence["ProcessId"], "run_id": run_id,
                   "stack_fingerprint_sha": stack_fingerprint,
                   "plan_hash": digest(payload), "host": socket.gethostname(),
                   "at": datetime.now(timezone.utc).isoformat()}
        _json(record, receipt)
        return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--mode", required=True, choices=("fixture", "rocm", "directml", "degraded"))
    parser.add_argument("--resume", type=Path)
    parser.add_argument("--expected-stack-fingerprint")
    parser.add_argument("--op-coverage", action="store_true")
    parser.add_argument("--detach", action="store_true")
    args = parser.parse_args()
    if args.op_coverage:
        if args.mode == "degraded":
            parser.error("use --mode fixture for standalone CPU op-coverage")
        try:
            if args.mode in ("rocm", "directml"):
                with womb_ledger.exclusive(womb_stability.gpu_lock_path()), warnings.catch_warnings():
                    stack = womb_stability.rocm_stack if args.mode == "rocm" else womb_stability.directml_stack
                    device, fingerprint, context = stack()
                    warnings.filterwarnings("error", message=r".*(?:fall back|fallback).*CPU.*")
                    result = factor_op_coverage(device) | {"fingerprint": fingerprint, "context": context}
            else:
                result = factor_op_coverage(torch.device("cpu"))
        except (ValueError, OSError, RuntimeError, UserWarning) as exc:
            parser.exit(2, f"womb-blocks op-coverage: {exc}\n")
        print(json.dumps({"mode": args.mode, **result}))
        return 0
    if not args.plan or not args.out:
        parser.error("--plan and --out are required for a training run")
    try:
        if args.detach:
            if args.mode not in ("rocm", "directml"):
                raise ValueError("detached_training_requires_gpu_stack")
            result = detach_gpu(args.plan, args.out, args.resume, stack=args.mode)
        else:
            result = run_blocks(json.loads(args.plan.read_bytes()), args.out, mode=args.mode,
                                resume=args.resume,
                                expected_stack_fingerprint=args.expected_stack_fingerprint)
    except (ValueError, OSError, RuntimeError, KeyError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"womb-blocks: {exc}\n")
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

