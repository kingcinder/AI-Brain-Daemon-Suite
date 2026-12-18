"""Stage fraternal founders and record child-addressed placental exchange."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile

import gestation
import womb_admission
import womb_contact
import womb_founder
import womb_identity
import womb_ledger
from womb_lots import LotIntake, recalls


def _read(path):
    return json.loads(Path(path).read_bytes())


def _write_once(path, writer):
    fd, pending = tempfile.mkstemp(prefix=f".{path.stem}.", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as output:
            writer(output)
            output.flush()
            os.fsync(output.fileno())
        if path.exists():
            if womb_founder._file_hash(path) != womb_founder._file_hash(pending):
                raise ValueError(f"founding_staging_artifact_conflict:{path.name}")
        else:
            os.replace(pending, path)
    finally:
        Path(pending).unlink(missing_ok=True)


def _write_json(path, value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    _write_once(path, lambda stream: stream.write(data))


def _require_placental_recipient(memory, member, attempt, entries):
    """Check the active occupancy and independent terminal evidence under lock."""
    root = Path(memory)
    unavailable = "placental_delivery_recipient_unavailable"
    if not isinstance(member, str) or not womb_contact.ID.fullmatch(member):
        raise ValueError(unavailable)
    try:
        state = _read(root / "womb-state.json")
        rows = state["gestations"]
        if not isinstance(rows, list) or not all(isinstance(g, dict) for g in rows):
            raise ValueError(unavailable)
        matches = [g for g in rows if g.get("id") == member]
    except (KeyError, TypeError, ValueError, OSError) as error:
        raise ValueError(unavailable) from error
    if (len(matches) != 1 or matches[0].get("occupancy_id") != attempt
            or matches[0].get("state") not in ("gestating", "at_term", "birthing")
            or os.path.lexists(root / "womb-births" / f"{member}.certificate.json")
            or any(e.get("event") in ("birth_certified", "stillbirth_certified")
                   and e.get("gestation_id") == member for e in entries)):
        raise ValueError(unavailable)
    if any(e.get("action") == "gestation_occupancy_closed"
           and e.get("attempt_id") == attempt for e in entries):
        raise ValueError("placental_delivery_occupancy_closed")


class TwinStore:
    def __init__(self, memory, *, fixture=False):
        self.memory = Path(memory)
        self.contact = womb_contact.ContactStore(self.memory, fixture=fixture)

    def addresses(self, attempt, *, now=None):
        now = now or datetime.now(timezone.utc)
        record = self.contact._records()[attempt]
        terminal = record.get("terminal")
        if terminal:
            if terminal["outcome"] != "started":
                raise ValueError("founding_attempt_closed")
        else:
            womb_contact._contact(record, now)
            if not record.get("terms"):
                raise ValueError("founding_terms_not_locked")
        return [{"member": f"{attempt}-f0-{index}", "channel": f"{attempt}-umbilicus-{index}"}
                for index in (1, 2)]

    def prepare(self, attempt, config, loin, draws, *, fixture=False, after_member=None, now=None):
        import torch

        if fixture is not self.contact.fixture:
            raise ValueError("founding_fixture_mode_mismatch")
        with womb_ledger.exclusive(self.memory / "womb-state.lock"):
            record = self.contact._records()[attempt]
            addresses = self.addresses(attempt, now=now)
            contribution = record.get("descendant_contribution") or {}
            if record.get("terminal") or len(draws) != 2 or contribution.get("sha256") != womb_contact._hash(loin):
                raise ValueError("founding_contribution_unbound")
            if draws[0]["womb"]["seed"] == draws[1]["womb"]["seed"]:
                raise ValueError("founding_draws_must_be_distinct")
            alphabet = record["terms"].get("verified_alphabet_hash")
            if not fixture:
                import womb_wiring

                if not alphabet:
                    raise ValueError("founding_full_alphabet_verification_required")
                womb_wiring.require_frozen_alphabet(Path(__file__).resolve().parents[3],
                                                   self.memory, expected_hash=alphabet)
            directory = self.memory / "womb-founding-staging" / attempt
            directory.mkdir(parents=True, exist_ok=True)
            prepared = []
            for index, (address, draw) in enumerate(zip(addresses, draws)):
                member, channel = address["member"], address["channel"]
                checkpoint = directory / f"{member}.pt"
                manifest_path = directory / f"{member}.prepared.json"
                preparation_hash = womb_contact._hash({"config": config, "draw": draw, "loin": loin})
                if checkpoint.exists() and manifest_path.exists():
                    item = _read(manifest_path)
                    if (item["preparation_hash"] != preparation_hash
                            or item["checkpoint_hash"] != womb_founder._file_hash(checkpoint)):
                        raise ValueError("founding_prepared_checkpoint_changed")
                else:
                    if checkpoint.exists():
                        # A crash can land the checkpoint before its preparation receipt.
                        saved = torch.load(checkpoint, map_location="cpu", weights_only=True)
                        if saved.get("preparation_hash") != preparation_hash or saved.get("child") != member:
                            raise ValueError("founding_partial_checkpoint_conflict")
                    else:
                        model, constructor = womb_founder.assemble(config, loin, draw["womb"], fixture=fixture)
                        if not fixture and constructor["alphabet_hash"] != alphabet:
                            raise ValueError("founding_alphabet_pin_mismatch")
                        _write_once(checkpoint, lambda stream: torch.save({
                            "config": config, "state_dict": model.state_dict(),
                            "founder": constructor, "child": member, "preparation_hash": preparation_hash,
                            "initial_episode_state": {"events": {}, "attention_flags": {}},
                            "flow_state": model.flow_router.new_state(member) if model.flow_router else {},
                        }, stream))
                    item = {**address, "checkpoint_hash": womb_founder._file_hash(checkpoint),
                            "preparation_hash": preparation_hash, "contract": draw["contract"],
                            "manifests": draw["manifests"], "counselor": draw["counselor"],
                            "admission_signature": draw["admission_signature"]}
                    _write_json(manifest_path, item)
                _write_json(directory / f"{channel}.channel.json",
                            {"attempt": attempt, "recipient": member, "channel": channel})
                prepared.append(item)
                if after_member:
                    after_member(index, item)
            receipt = {"contact_attempt": attempt, "terms_hash": record["terms_hash"],
                       "contribution_hash": contribution["sha256"], "members": prepared, "fixture": fixture}
            self._record_union_reward(record, receipt, now=now)
            return receipt

    def _record_union_reward(self, record, receipt, *, now=None):
        """Record a qualitative completion reward once, without affecting consent or admission."""
        events = record.setdefault("union_rewards", {})
        event_id = f"{receipt['contact_attempt']}-founding-transfer-complete"
        event = {"action": "union_reward_observed", "event_id": event_id,
                 "attempt_id": receipt["contact_attempt"],
                 "completion_hash": womb_contact._hash(receipt),
                 "at": (now or datetime.now(timezone.utc)).isoformat(),
                 "emotion": "ecstasy", "quality": "indescribable", "quantity": "indescribable",
                 "trigger": "both_founder_checkpoints_staged",
                 "participants": [{"role": role, "identity": record["pair"][role],
                                   "affective_state": {"named_emotion": "ecstasy", "phase": "peak",
                                                        "quality": "indescribable",
                                                        "quantity": "indescribable"},
                                   "reward_observation": {"kind": "reward_observed",
                                                          "id": f"{event_id}-{role}",
                                                          "domain": "union", "intensity": None,
                                                          "emotion": "ecstasy",
                                                          "quality": "indescribable",
                                                          "quantity": "indescribable"}}
                                  for role in ("loin", "womb")]}
        previous = events.get(event_id)
        if previous is not None:
            if previous != event:
                # Retry timestamps may differ; identity is anchored to completion hash.
                comparable = {key: value for key, value in event.items() if key != "at"}
                prior_comparable = {key: value for key, value in previous.items() if key != "at"}
                if comparable != prior_comparable:
                    raise ValueError("union_reward_completion_conflict")
            return
        events[event_id] = event
        self.contact._publish(record, "union_reward_observed", now or datetime.now(timezone.utc))

    def seal(self, receipt, signature):
        if (not womb_identity.is_gate_signer(signature.get("signed_by")) or not signature.get("at")
                or signature.get("staging_hash") != womb_contact._hash(receipt)):
            raise ValueError("founding_start_requires_gate_admission")
        bound = {**receipt, "signature": signature}
        path = self.memory / "womb-founding-staging" / receipt["contact_attempt"] / "verified-start.json"
        with womb_ledger.exclusive(self.memory / "womb-state.lock"):
            _write_json(path, bound)
        return womb_contact._hash(bound)

    def deliver(self, attempt, batch_id, purpose, deliveries,
                human_allowlist=None, allowlist_config_path=None):
        if not all(isinstance(value, str) and womb_contact.ID.fullmatch(value)
                   for value in (attempt, batch_id, purpose)):
            raise ValueError("placental_delivery_address_invalid")
        with womb_ledger.exclusive(self.memory / "womb-state.lock"):
            record = self.contact._records()[attempt]
            terminal = record.get("terminal") or {}
            if terminal.get("outcome") != "started":
                raise ValueError("placental_delivery_requires_committed_start")
            addresses = terminal["receipt"]["members"]
            members = {item["member"]: item for item in addresses}
            if len(addresses) != 2 or len(members) != 2 or len({item["channel"] for item in addresses}) != 2:
                raise ValueError("placental_ambiguous_address")
            entries, _ = womb_ledger.read(self.contact.ledger)
            request_hash = womb_contact._hash(deliveries)
            duplicate = [entry for entry in entries
                         if womb_ledger.event_name(entry) == "placental_delivery_accepted"
                         and entry.get("attempt_id") == attempt and entry.get("batch_id") == batch_id]
            if duplicate:
                if (sorted(entry["recipient"] for entry in duplicate) != sorted(deliveries)
                        or any(entry["request_hash"] != request_hash or entry["purpose"] != purpose
                               for entry in duplicate)):
                    raise ValueError("placental_duplicate_batch_conflict")
                return [entry["recipient"] for entry in duplicate]
            if not deliveries or any(member not in members for member in deliveries):
                raise ValueError("placental_private_or_unaddressed_recipient")
            sealed = womb_admission.placenta.load_fingerprints(self.memory / "womb-sealed-fingerprints.jsonl")
            if not sealed:
                raise ValueError("placental_delivery_sealed_screen_unavailable")
            recalled = recalls(self.memory)
            for member in deliveries:
                _require_placental_recipient(self.memory, member, attempt, entries)
            records = []
            for member, batch in sorted(deliveries.items()):
                target = members[member]
                if batch.get("channel") != target["channel"] or not batch.get("rows"):
                    raise ValueError("placental_delivery_channel_mismatch")
                intake = LotIntake(self.memory / "womb-lots", member, recalled)
                decisions = womb_admission.placenta.intake_rows(
                    batch["rows"], sealed, intake,
                    allowed_source_prefixes=target["corpus_sources"],
                    human_allowlist=human_allowlist,
                    allowlist_config_path=allowlist_config_path,
                    mem_dir=self.memory)
                transient = [d for d in decisions
                             if womb_admission.placenta.is_transient(d)]
                if transient:
                    # Screen absent: defer the whole delivery; no row
                    # is judged, quarantined, or recorded as refused.
                    raise ValueError("placental_delivery_deferred:" + ",".join(
                        d["reason"] for d in transient))
                if any(decision["decision"] != "admit" for decision in decisions):
                    raise ValueError("placental_delivery_refused:" + ",".join(
                        decision["reason"] for decision in decisions if decision["decision"] != "admit"))
                records.append({"action": "placental_delivery_accepted", "attempt_id": attempt,
                                "human_allowlist": womb_admission.placenta.allowlist_identity(
                                    human_allowlist,
                                    config_path=allowlist_config_path,
                                    mem_dir=self.memory),
                                "batch_id": batch_id, "purpose": purpose, "recipient": member,
                                "channel": target["channel"], "request_hash": request_hash,
                                "rows": batch["rows"], "ts": datetime.now(timezone.utc).isoformat()})
            womb_ledger.append(self.contact.ledger, records)
            return [entry["recipient"] for entry in records]

    def consume(self, attempt, member, batch, checkpoint_path, outcome):
        if not isinstance(outcome, dict) or bool(outcome.get("measurement")) == bool(outcome.get("fault")):
            raise ValueError("placental_consumption_requires_outcome_or_fault")
        with womb_ledger.exclusive(self.memory / "womb-state.lock"):
            entries, _ = womb_ledger.read(self.contact.ledger)
            deliveries = [entry for entry in entries if entry.get("action") == "placental_delivery_accepted"
                             and (entry["attempt_id"], entry["recipient"], entry["batch_id"])
                             == (attempt, member, batch)]
            if len(deliveries) != 1:
                raise ValueError("placental_consumption_missing_delivery")
            _require_placental_recipient(self.memory, member, attempt, entries)
            delivery = deliveries[0]
            import torch
            digest = womb_founder._file_hash(checkpoint_path)
            saved = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
            if (saved.get("child") or (saved.get("identity") or {}).get("child")) != member:
                raise ValueError("placental_consumption_checkpoint_wrong_child")
            receipt = {"action": "placental_batch_consumed", "attempt_id": attempt, "recipient": member,
                       "batch_id": batch, "channel": delivery["channel"], "checkpoint_hash": digest,
                       "outcome": outcome}
            for entry in entries:
                if womb_ledger.event_name(entry) == receipt["action"] and all(
                    entry.get(key) == receipt[key] for key in ("attempt_id", "recipient", "batch_id")
                ):
                    if any(entry.get(key) != value for key, value in receipt.items()):
                        raise ValueError("placental_consumption_receipt_conflict")
                    return receipt
            womb_ledger.append(self.contact.ledger, [receipt])
            return receipt

    def episodes(self, member):
        entries, _ = womb_ledger.read(self.contact.ledger)
        recalled = recalls(self.memory)
        return [{"event_id": f"{entry['batch_id']}:{row['row_id']}", "batch_id": entry["batch_id"],
                 "episode": row, "training_eligible": row.get("training_eligible") is True
                 and row.get("lot_hash") not in recalled and row.get("source_lot_hash") not in recalled}
                for entry in entries if womb_ledger.event_name(entry) == "placental_delivery_accepted"
                and entry["recipient"] == member for row in entry["rows"]]


def project(state, entries):
    members = {member["id"]: member for member in state.get("gestations", [])}
    inserted = []
    for entry in entries:
        if womb_ledger.event_name(entry) != "gestation_admitted" or not entry.get("occupancy_id"):
            continue
        member = entry["gestation_id"]
        if member in members:
            if members[member].get("occupancy_id") != entry["occupancy_id"]:
                raise ValueError("founder_admission_conflicts_with_existing_member")
            continue
        gestation_record = gestation.new_gestation(entry["contract"], member, entry["ts"])
        gestation_record["admission"] = {key: value for key, value in entry.items()
                                          if key not in ("previous_hash", "entry_hash", "contract")}
        gestation_record["occupancy_id"] = entry["occupancy_id"]
        gestation_record["sibling"] = entry["sibling"]
        gestation_record["founder_checkpoint_hash"] = entry["checkpoint_hash"]
        state.setdefault("gestations", []).append(gestation_record)
        state["totals"]["gestationsAdmitted"] += 1
        members[member] = gestation_record
        inserted.append(member)
    return inserted


def closeable_occupancies(state, entries):
    closed = {entry.get("attempt_id") for entry in entries if womb_ledger.event_name(entry) == "gestation_occupancy_closed"}
    occupancies = {}
    for member in state.get("gestations", []):
        if member.get("occupancy_id") and member["occupancy_id"] not in closed:
            occupancies.setdefault(member["occupancy_id"], []).append(member)
    settled = {"shadow", "live", "archived", "reabsorbed"}
    return [attempt for attempt, members in occupancies.items()
            if len(members) == 2 and all(member.get("state") in settled for member in members)]

