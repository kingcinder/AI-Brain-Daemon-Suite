#!/usr/bin/env python3
# model.py — the foundation-class reference model (Womb plan Tasks 7/7B/8).
#
# A small decoder LLM designed to GROW, per Dither's brief: "few
# parameters to start, but one uniquely designed to grow."
#
# Growth-first choices (foundation-architecture.md):
#   - one repeated pre-norm block (attention + MLP), structurally
#     identical at every depth, so depth growth = inserting copies of
#     one known block, identity-initialised (Task 8 deepen operator);
#   - width growth acts on the MLP intermediate width (d_ff) and on
#     organ-module ranks — the two widths whose Net2Net widening is
#     exactly function-preserving (the residual-stream width is NOT
#     widened: LayerNorm statistics over a replicated residual stream
#     are not exactly preserved, and this house does not ship
#     approximate preservation under an exactness bar);
#   - RoPE positions (no learned table to cap growth);
#   - byte-level BPE vocab fixed at 32,768 in production configs
#     (tests use a 512 fixture vocab); growth never touches it;
#   - tied embeddings (the lm_head IS the embedding table).
#
# Harness-in-LLM (Addendum A Task 7B): every block carries one
# bottleneck-adapter module slot per organ (20 slots), combined by a
# thalamus-analog top-k router; one designated block carries a
# hippocampus-analog cross-attention read head over an external
# episode store; a VTA-analog scalar reward head sits on the final
# hidden state. Modules are the only organ-specific weights; the
# trunk is shared and organ-neutral.
#
# Juno Moneta, 2026-12-01.
import hashlib
import math
import importlib.util
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

# The 20-slot organ registry: the 19 existing organs + the womb.
ORGAN_REGISTRY = (
    "acc-error-memory", "amygdala-memory", "anterior-cingulate-memory",
    "basal-ganglia-memory", "cerebellum-memory", "claustrum-memory",
    "executive-function", "glymphatic-memory", "heartbeat-memory",
    "hippocampus-memory", "hypothalamus-memory", "immune-system-memory",
    "insula-memory", "prefrontal-cortex-memory", "self-mod-runner",
    "social-memory", "thalamus-memory", "verification-memory",
    "vta-memory", "womb-memory",
)

PROBE_LENGTH = 24


def encode_text(text, vocab_size, length=PROBE_LENGTH):
    """Deterministic probe tokenisation (fixture-grade): whitespace
    words hashed into [1, vocab_size). Used for preservation probes,
    where what matters is that parent and child see identical inputs,
    not linguistic quality. Production training tokenises with the
    real BPE (train-foundation.py corpus path)."""
    ids = []
    for word in text.split():
        h = hashlib.sha256(word.encode()).digest()
        ids.append(1 + int.from_bytes(h[:4], "little") % (vocab_size - 1))
    if not ids:
        ids = [1]
    ids = (ids * (length // len(ids) + 1))[:length]
    return ids


def fixture_probes(n=256, vocab_size=512):
    """The generated 256-prompt probe fixture (plan Task 8 protocol)."""
    prompts = []
    for i in range(n):
        prompts.append(
            f"probe {i} the harness measures preservation across "
            f"diverse fixture inputs organ {i % 20} cycle {i * 7 % 101}")
    return [encode_text(p, vocab_size) for p in prompts]


def _rope_tables(seq_len, head_dim, theta, device, dtype):
    inv_freq = 1.0 / (theta ** (torch.arange(0, head_dim, 2,
                        device=device, dtype=torch.float32) / head_dim))
    pos = torch.arange(seq_len, device=device, dtype=torch.float32)
    freqs = torch.outer(pos, inv_freq)
    return freqs.cos().to(dtype), freqs.sin().to(dtype)


def _apply_rope(x, cos, sin):
    # x: [B, H, T, D]; rotate half-split pairs.
    x1, x2 = x.chunk(2, dim=-1)
    cos = cos[: x.shape[2]].unsqueeze(0).unsqueeze(0)
    sin = sin[: x.shape[2]].unsqueeze(0).unsqueeze(0)
    return torch.cat([x1 * cos - x2 * sin, x2 * cos + x1 * sin], dim=-1)


class OrganModule(nn.Module):
    """Bottleneck adapter: down -> gelu -> up. The only organ-specific
    weights in the model. Rank is its growth dimension (Task 7C/8)."""

    def __init__(self, d_model, rank):
        super().__init__()
        self.down = nn.Linear(d_model, rank)
        self.up = nn.Linear(rank, d_model)

    def forward(self, x):
        return self.up(F.gelu(self.down(x)))


class Block(nn.Module):
    def __init__(self, cfg, layer_idx):
        super().__init__()
        d = cfg["d_model"]
        self.layer_idx = layer_idx
        self.ln1 = nn.LayerNorm(d)
        self.qkv = nn.Linear(d, 3 * d)
        self.attn_out = nn.Linear(d, d)
        self.ln2 = nn.LayerNorm(d)
        self.mlp_up = nn.Linear(d, cfg["d_ff"])
        self.mlp_down = nn.Linear(cfg["d_ff"], d)
        self.drop = nn.Dropout(cfg.get("dropout", 0.0))
        self.n_heads = cfg["n_heads"]
        self.head_dim = d // cfg["n_heads"]
        self.rope_theta = cfg.get("rope_theta", 10000.0)

        modules_cfg = cfg.get("modules") or {}
        self.module_names = [o for o in ORGAN_REGISTRY
                             if (modules_cfg.get(o) or {}).get("enabled")]
        self.modules_by_organ = nn.ModuleDict({
            o: OrganModule(d, modules_cfg[o]["rank"])
            for o in self.module_names})
        router_cfg = cfg.get("router") or {}
        self.router_top_k = router_cfg.get("top_k", 3)
        self.router = (nn.Linear(d, len(self.module_names))
                       if self.module_names else None)

        mem_cfg = cfg.get("memory") or {}
        self.memory_read = bool(mem_cfg.get("enabled")) and \
            mem_cfg.get("read_block") == layer_idx
        if self.memory_read:
            self.mem_q = nn.Linear(d, d)
            self.mem_k = nn.Linear(d, d)
            self.mem_v = nn.Linear(d, d)
            self.mem_out = nn.Linear(d, d)
            self.memory_top_k = mem_cfg.get("top_k", 4)

    def forward(self, x, memory=None, collect=False, diag=None):
        b, t, d = x.shape
        h = self.ln1(x)
        qkv = self.qkv(h).view(b, t, 3, self.n_heads, self.head_dim)
        q, k, v = (qkv[:, :, i].transpose(1, 2) for i in range(3))
        cos, sin = _rope_tables(t, self.head_dim, self.rope_theta,
                                x.device, x.dtype)
        q, k = _apply_rope(q, cos, sin), _apply_rope(k, cos, sin)
        att = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        att = att.transpose(1, 2).reshape(b, t, d)
        x = x + self.drop(self.attn_out(att))
        x = x + self.drop(self.mlp_down(F.gelu(self.mlp_up(self.ln2(x)))))
        if self.memory_read and memory is not None:
            # Hippocampus-analog read: cross-attention over retrieved
            # episodes (top-k by similarity). Episodes live OUTSIDE
            # the weights; this head learns how to use them.
            qm = self.mem_q(x)                       # [B,T,D]
            km = self.mem_k(memory)                  # [B,M,D]
            vm = self.mem_v(memory)
            scores = qm @ km.transpose(-1, -2) / math.sqrt(d)
            k_top = min(self.memory_top_k, memory.shape[1])
            topv, _ = scores.topk(k_top, dim=-1)
            mask = scores < topv[..., -1:]
            scores = scores.masked_fill(mask, float("-inf"))
            x = x + self.mem_out(F.softmax(scores, dim=-1) @ vm)
        if self.router is not None:
            probs = F.softmax(self.router(x), dim=-1)      # [B,T,M]
            k = min(self.router_top_k, len(self.module_names))
            topv, topi = probs.topk(k, dim=-1)
            weights = topv / topv.sum(dim=-1, keepdim=True)
            combined = torch.zeros_like(x)
            for slot in range(k):
                idx = topi[..., slot]                       # [B,T]
                w = weights[..., slot].unsqueeze(-1)        # [B,T,1]
                for mi, organ in enumerate(self.module_names):
                    sel = (idx == mi).unsqueeze(-1)
                    if collect:
                        diag.setdefault("module_outputs", {})[
                            (self.layer_idx, organ)] = \
                            self.modules_by_organ[organ](x)
                    combined = combined + sel * w * \
                        self.modules_by_organ[organ](x)
            x = x + combined
            if collect:
                diag["router_probs"] = probs
        elif collect:
            for organ in self.module_names:
                diag.setdefault("module_outputs", {})[
                    (self.layer_idx, organ)] = self.modules_by_organ[organ](x)
        return x


class FoundationLM(nn.Module):
    """Shared trunk + organ modules + router + memory + reward head."""

    def __init__(self, cfg):
        super().__init__()
        self.cfg = dict(cfg)
        d = cfg["d_model"]
        self.embed = nn.Embedding(cfg["vocab_size"], d)
        self.blocks = nn.ModuleList(
            [Block(cfg, i) for i in range(cfg["n_layers"])])
        self.ln_f = nn.LayerNorm(d)
        reward_cfg = cfg.get("reward_head") or {}
        self.reward_head = nn.Linear(d, 1) if reward_cfg.get("enabled") \
            else None
        self.inherited_reward = None
        if "inherited_reward" in cfg:
            path = Path(__file__).with_name("inherited_control.py")
            spec = importlib.util.spec_from_file_location("womb_inherited_control", path)
            controls = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(controls)
            self.inherited_reward = controls.InheritedRewardLoop(cfg["inherited_reward"])
        self.flow_router = None
        if "child_flow_map_hash" in cfg:
            path = Path(__file__).with_name("inherited_flows.py")
            spec = importlib.util.spec_from_file_location("womb_inherited_flows", path)
            flows = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(flows)
            self.flow_router = flows.InheritedFlowRouter(cfg["child_flow_map_hash"])
        self.collect_diagnostics = False
        self.last_diag = {}

    def forward(self, ids, memory=None, return_reward=False):
        x = self.embed(ids)
        diag = {} if self.collect_diagnostics else None
        for block in self.blocks:
            x = block(x, memory=memory,
                      collect=self.collect_diagnostics, diag=diag)
        h = self.ln_f(x)
        logits = h @ self.embed.weight.t()  # tied embeddings
        if self.collect_diagnostics:
            self.last_diag = diag or {}
        if return_reward:
            if self.reward_head is None:
                raise ValueError("reward head not enabled in this config")
            reward = self.reward_head(h.mean(dim=1)).squeeze(-1)
            return logits, reward
        return logits

    def handle_observation(self, prior, observation):
        if self.inherited_reward is None:
            raise ValueError("founder_has_no_inherited_reward_interface")
        return self.inherited_reward.decide(prior, observation)

    def handle_flow(self, prior, observation, now):
        if self.flow_router is None:
            raise ValueError("founder_has_no_inherited_flow_interface")
        return self.flow_router.publish(prior, observation, now)

    def handle_reward_flow(self, prior, observation, now):
        if self.flow_router is None:
            raise ValueError("founder_has_no_inherited_flow_interface")
        reward, decision = self.handle_observation(prior.get("reward_control", {}), observation)
        outcome = decision["disposition"]
        if outcome in ("duplicate", "awaiting_observation"):
            return prior, decision, []
        event_id = observation["id"]
        flow = prior
        revision = prior.get("reward_revision", 0) + 1
        receipts = []

        def publish(path, data, key=None):
            nonlocal flow
            route = self.flow_router.routes[self.flow_router.by_flow[path]]
            event = {"id": f"{event_id}:{path}", "child": flow["child"], "flow": path,
                     "owner": route["state_owner"], "observed_at": now, "revision": revision,
                     "record": data}
            if key is not None:
                event["key"] = key
            flow, receipt = self.handle_flow(flow, event, now)
            receipts.append(receipt)

        publish("reward-state", {"expected_reward": reward["expected_reward"], "drive": reward["drive"]})
        if outcome != "below_publish_threshold":
            publish("brain-signals", {"kind": "reward_prediction_error", "event_id": event_id,
                                       "rpe": decision["rpe"]})
            publish("thalamus-state", {"event_id": event_id, "disposition": outcome,
                                        "suppressed_events": reward.get("suppressed_events", {})}, key=event_id)
        for effect in decision["effects"]:
            publish("conflict-state", effect, key=effect["topic"])
        flow["reward_control"] = reward
        flow["reward_revision"] = revision
        return flow, decision, receipts

    @classmethod
    def from_config(cls, cfg):
        return cls(cfg)


def tiny_config(**overrides):
    """The CPU fixture config (plan Task 8 Step 1): d_model 64,
    2 layers, vocab 512-fixture."""
    cfg = {"name": "fixture", "d_model": 64, "n_layers": 2, "n_heads": 4,
           "d_ff": 256, "vocab_size": 512, "context": 128,
           "rope_theta": 10000.0, "dropout": 0.0,
           "growth": {"parent": None, "event": "seed", "target_params": 0}}
    cfg.update(overrides)
    return cfg
