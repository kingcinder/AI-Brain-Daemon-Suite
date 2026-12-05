"""Protected tensor decisions for the inherited VTA–thalamus–ACC prototype."""
from copy import deepcopy
import hashlib
import json
import math

import torch
from torch import nn

ACTIONS = ("suppress", "attenuate", "pass", "amplify")
CONTROL_NAMES = ("learning_rate", "reward_default", "publish_error", "tonic_gain", "phasic_gain",
                 "attenuate_at", "pass_at", "amplify_at")


class InheritedRewardLoop(nn.Module):
    def __init__(self, values):
        super().__init__()
        if set(values) != set(CONTROL_NAMES) or not all(
                type(v) in (int, float) and math.isfinite(v) and 0 <= v <= 1 for v in values.values()):
            raise ValueError("invalid_inherited_reward_controls")
        if not values["attenuate_at"] < values["pass_at"] < values["amplify_at"]:
            raise ValueError("inherited_disposition_thresholds_out_of_order")
        self.register_buffer("coefficients", torch.tensor([values[key] for key in CONTROL_NAMES],
                                                          dtype=torch.float64))

    def _tensor(self, value):
        return self.coefficients.new_tensor(value)

    @staticmethod
    def _rounded(value, digits=4):
        multiplier = 10 ** digits
        return torch.round(value * multiplier) / multiplier

    @torch.no_grad()
    def decide(self, prior, observation):
        if observation.get("kind") != "reward_observed":
            raise ValueError("inherited_event_kind_unsupported")
        event_id, domain = observation.get("id"), observation.get("domain")
        if not all(isinstance(value, str) and value.strip() for value in (event_id, domain)):
            raise ValueError("inherited_event_identity_required")
        payload = json.dumps(observation, sort_keys=True, separators=(",", ":"), allow_nan=False)
        digest = hashlib.sha256(payload.encode()).hexdigest()
        event_index = prior.get("events", {})
        if event_id in event_index:
            if event_index[event_id] != digest:
                raise ValueError("inherited_event_id_conflict")
            return prior, {"disposition": "duplicate", "effects": []}
        observed = observation.get("intensity")
        if observed is None:
            return prior, {"disposition": "awaiting_observation", "effects": []}
        context = observation.get("context") or {}
        required = ("goal_relevance", "load", "noradrenaline", "dopamine",
                    "sleep_pressure", "acetylcholine", "cortisol", "feedback_gain")
        if not all(type(value) in (int, float) and math.isfinite(value) and 0 <= value <= 1
                   for value in [observed] + [context.get(key) for key in required]):
            raise ValueError("inherited_reward_context_out_of_range")
        hour, focus = context.get("hour_utc"), context.get("in_focus")
        if type(hour) is not int or not 0 <= hour < 24 or type(focus) is not bool:
            raise ValueError("inherited_reward_context_invalid")
        alpha, default, cutoff, tonic, phasic, attenuate, passes, amplify = self.coefficients
        intensity = self._tensor(observed)
        expected = self._tensor(prior.get("expected_reward", {}).get(domain, default.item()))
        error = self._rounded(intensity - expected)
        after = self._rounded(expected + alpha * error)
        boost = self._rounded(self._rounded(intensity * tonic) + self._rounded(error.clamp(min=0) * phasic))
        drive = self._rounded((self._tensor(prior.get("drive", 0)) + boost).clamp(max=1), 2)
        magnitude = error.abs().clamp(max=1)

        state = deepcopy(prior)
        state.setdefault("events", {})[event_id] = digest
        state.setdefault("expected_reward", {})[domain] = after.item()
        state["drive"] = drive.item()
        receipt = {"disposition": "below_publish_threshold", "rpe": error.item(),
                   "expected_after": after.item(), "effects": []}
        if bool(magnitude < cutoff):
            return state, receipt

        count = len(state.get("suppressed_events") or {})
        novelty = self._tensor(0.1 if count > 5 else 0.3 if count > 2 else 0.5 if count else 0.7)
        goal, load, na, da, sleep, ach, cortisol, feedback = (
            self._tensor(context[key]) for key in required)
        circadian = self._tensor(1.5 if 8 <= hour < 20 else 1.0 if 6 <= hour < 22 else 0.5)
        urgency = magnitude * 0.6 * (0.7 + 0.6 * na)
        score = (goal * 0.35 * (0.8 + 0.4 * da) + novelty * 0.15
                 + urgency * 0.25 + (1 - load) * 0.25) * circadian * (1 - 0.3 * sleep)
        if not focus:
            score = score * (1 - 0.3 * ((ach - 0.6) / 0.4).clamp(min=0)) * (1 - 0.25 * cortisol)
        score = torch.trunc(score * (1 + 0.5 * feedback) * 1_000_000) / 1_000_000
        action = ACTIONS[int((score >= torch.stack((attenuate, passes, amplify))).sum().item())]
        receipt.update(disposition=action, gate_score=score.item())
        if action == "suppress":
            state.setdefault("suppressed_events", {})[event_id] = {"domain": domain, "intensity": magnitude.item()}
        else:
            topic = f"rpe_{domain}"
            gain = {"attenuate": 0.5, "pass": 1.0, "amplify": 1.5}[action]
            state.setdefault("attention_flags", {}).setdefault(topic, event_id)
            receipt["effects"].append({"recipient": "anterior-cingulate-memory",
                                       "type": "attention_flag", "topic": topic,
                                       "intensity": min(1.0, gain * magnitude.item()),
                                       "event_id": event_id})
        return state, receipt

