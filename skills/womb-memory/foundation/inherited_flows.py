"""Protected child-local flow routing, state updates, and delivery receipts."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

import torch
from torch import nn

MAP_PATH = Path(__file__).with_name("child-flow-map.json")
MODES = ("append", "merge", "replace")
RESULTS = ("appended", "merged", "replaced")


def _digest(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def load_map():
    contents = json.loads(MAP_PATH.read_bytes())
    return contents, _digest(contents)


def _overlay(previous, updates):
    result = deepcopy(previous)
    for key, value in updates.items():
        if isinstance(result.get(key), dict) and isinstance(value, dict):
            result[key] = _overlay(result[key], value)
        else:
            result[key] = deepcopy(value)
    return result


def _id(value, reason):
    if not isinstance(value, str) or not value or len(value) > 256:
        raise ValueError(reason)
    return value


def _time(value):
    if type(value) is not int or not 0 <= value <= 2 ** 62:
        raise ValueError("child_flow_time_invalid")
    return value


class InheritedFlowRouter(nn.Module):
    """Route typed observations to child-local state and stable effect IDs."""

    def __init__(self, map_hash):
        super().__init__()
        contents, observed = load_map()
        if map_hash != observed:
            raise ValueError("child_flow_map_hash_mismatch")
        self.map_hash = observed
        self.routes = tuple(contents["routes"])
        self.by_flow = {route["id"]: ix for ix, route in enumerate(self.routes)}
        self.endpoints = tuple(sorted({role for route in self.routes
                                       for role in [route["state_owner"], *route["recipients"]]}))
        roles = {name: index for index, name in enumerate(self.endpoints)}
        self.stores = tuple(sorted({route["store"] for route in self.routes}))
        tensor = [[MODES.index(route["semantics"]), roles[route["state_owner"]],
                   self.stores.index(route["store"]), route["sla_seconds"], int(route["queue"])]
                  for route in self.routes]
        self.register_buffer("routes_tensor", torch.tensor(tensor, dtype=torch.int64))
        targets = torch.zeros(len(self.routes), len(self.endpoints), dtype=torch.bool)
        for index, route in enumerate(self.routes):
            targets[index, [roles[recipient] for recipient in route["recipients"]]] = True
        self.register_buffer("receivers_tensor", targets)

    def _load_from_state_dict(self, state_dict, prefix, *args, **kwargs):
        for key in ("routes_tensor", "receivers_tensor"):
            value = state_dict.get(prefix + key)
            expected = getattr(self, key)
            if value is None or value.dtype != expected.dtype or not torch.equal(
                expected.cpu(), value.cpu()
            ):
                raise ValueError(f"child_flow_protected_buffer_changed:{key}")
        super()._load_from_state_dict(state_dict, prefix, *args, **kwargs)

    def new_state(self, child):
        return {"child": _id(child, "child_flow_child_missing"), "flow_map_hash": self.map_hash,
                "registered": {}, "stores": {}, "outbox": {}, "pending": {}}

    def _check_state(self, current):
        if current["flow_map_hash"] != self.map_hash:
            raise ValueError("child_flow_state_map_hash_mismatch")
        _id(current.get("child"), "child_flow_child_missing")

    def _route(self, path):
        try:
            index = self.by_flow[path]
        except (KeyError, TypeError):
            raise ValueError("child_flow_not_registered") from None
        mode, owner, store, sla, queue = self.routes_tensor[index].tolist()
        recipients = [self.endpoints[item] for item in self.receivers_tensor[index].nonzero().flatten().tolist()]
        return mode, self.endpoints[owner], self.stores[store], sla, bool(queue), recipients

    @torch.no_grad()
    def publish(self, current, event, now):
        self._check_state(current)
        now = _time(now)
        if event.get("child") != current["child"]:
            raise ValueError("child_flow_recipient_child_mismatch")
        flow_id = event.get("flow")
        mode, owner, store, sla, queue, recipients = self._route(flow_id)
        if event.get("owner") != owner:
            raise ValueError("child_flow_source_owner_mismatch")
        event_id = _id(event.get("id"), "child_flow_event_id_missing")
        occurred = _time(event.get("observed_at"))
        earliest = _time(event.get("deliver_after", occurred))
        if earliest < occurred or now < occurred:
            raise ValueError("child_flow_time_out_of_order")
        record = event.get("record")
        if not isinstance(record, dict):
            raise ValueError("child_flow_record_requires_object")
        subject = event_id if mode == 0 else event.get("key", "snapshot")
        _id(subject, "child_flow_record_key_missing")
        if mode == 2 and subject != "snapshot":
            raise ValueError("child_flow_snapshot_cannot_be_keyed")
        version = occurred if mode == 0 else _time(event.get("revision"))
        key = _digest([store, event_id])
        fingerprint = _digest([event_id, owner, store, subject, version, occurred, earliest, record])
        old = current["registered"].get(key)
        if old:
            if old["fingerprint"] != fingerprint:
                raise ValueError("child_flow_event_conflict")
            return current, {"action": "duplicate", "flow": old["flow"], "effects": []}
        next_state = deepcopy(current)
        next_state["registered"][key] = {"fingerprint": fingerprint, "flow": flow_id}
        next_state["pending"][key] = {
            "event_id": event_id, "mode": mode, "owner": owner, "store": store, "sla": sla, "queue": queue,
            "recipients": recipients, "event": deepcopy(event), "subject": subject, "version": version,
            "occurred": occurred, "earliest": earliest
        }
        if not bool(self.routes_tensor.new_tensor(now) >= earliest):
            return next_state, {"action": "deferred", "flow": flow_id, "effects": []}
        return next_state, self._release(next_state, key, now)

    def _release(self, state, key, now):
        entry = state["pending"].pop(key)
        mode, subject = entry["mode"], entry["subject"]
        records = state["stores"].setdefault(entry["store"], {})
        previous = records.get(subject)
        version = entry["version"]
        flow = entry["event"]["flow"]
        if previous and not bool(self.routes_tensor.new_tensor(version) > previous["revision"]):
            return {"action": "stale", "flow": flow, "effects": []}
        data = entry["event"]["record"]
        if mode == 1 and previous:
            data = _overlay(previous["record"], data)
        records[subject] = {"revision": version, "record": data}
        effects = []
        for recipient in entry["recipients"]:
            effect_id = _digest([state["child"], key, recipient])
            effect = {"id": effect_id, "recipient": recipient, "child": state["child"], "flow": flow,
                      "event_id": entry["event_id"], "record_key": subject,
                      "record_hash": _digest(data), "delivery": "one_time" if entry["queue"] else "state_update"}
            state["outbox"][effect_id] = {"effect": effect, "ack": None}
            effects.append(effect)
        late = bool(self.routes_tensor.new_tensor(now - entry["occurred"]) > entry["sla"])
        return {"action": RESULTS[mode], "flow": flow, "state_owner": entry["owner"],
                "record_key": subject, "late": late, "effects": effects}

    @torch.no_grad()
    def release_ready(self, current, now):
        self._check_state(current)
        now = _time(now)
        ready = sorted((entry["earliest"], key) for key, entry in current["pending"].items()
                       if bool(self.routes_tensor.new_tensor(now) >= entry["earliest"]))
        if not ready:
            return current, []
        next_state = deepcopy(current)
        return next_state, [self._release(next_state, key, now) for _, key in ready]

    def pending_effects(self, current, recipient):
        self._check_state(current)
        return [deepcopy(value["effect"]) for value in current["outbox"].values()
                if value["ack"] is None and value["effect"]["recipient"] == recipient]

    def acknowledge(self, current, effect_id, recipient, receipt):
        self._check_state(current)
        value = current["outbox"].get(effect_id)
        _id(receipt, "child_flow_ack_receipt_missing")
        if value is None or value["effect"]["recipient"] != recipient:
            raise ValueError("child_flow_ack_recipient_mismatch")
        prior = value["ack"]
        if prior is not None:
            if prior != receipt:
                raise ValueError("child_flow_ack_conflict")
            return current
        state = deepcopy(current)
        state["outbox"][effect_id]["ack"] = receipt
        return state

