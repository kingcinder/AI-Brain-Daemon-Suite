"""Transactional reciprocal contact and Womb-first conception terms."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import uuid

import womb_admission
import womb_bars
import womb_identity
import womb_ledger

ROLE = ("womb", "loin")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,95}")
SHA256 = re.compile(r"[a-f0-9]{64}")


def _hash(value):
    packed = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(packed.encode()).hexdigest()


def _iso(value):
    return value.astimezone(timezone.utc).isoformat()


def _terms(value, now):
    registry = womb_bars.load_registry()
    womb_bars.require_identity(registry, value.get("bar_registry"), "contact terms")
    windows = ("sustain_seconds", "challenge_seconds", "recovery_seconds", "term_seconds")
    if not all(type(value.get(key)) in (int, float) and math.isfinite(value[key]) and value[key] > 0
               for key in windows):
        raise ValueError("contact_term_window_invalid")
    if max(value[key] for key in windows[:-1]) >= value["term_seconds"]:
        raise ValueError("contact_term_subwindow_outside_term")
    conditions = value.get("disqualifiers")
    if not isinstance(conditions, dict) or not all(
        isinstance(key, str) and key and isinstance(item, dict)
        and all(isinstance(item.get(field), str) and item[field]
                for field in ("evidence_kind", "counterevidence_kind"))
        for key, item in conditions.items()
    ):
        raise ValueError("contact_disqualifiers_invalid")
    return {**deepcopy(value), "locked_at": _iso(now),
            "expires_at": _iso(now + timedelta(seconds=value["term_seconds"]))}


def _terminal(record, result, now, **data):
    record["terminal"] = {"outcome": result, "at": _iso(now), **data}


def _advance(record, now):
    terms = record.get("terms")
    if not terms:
        return
    expiry = datetime.fromisoformat(terms["expires_at"])
    challenge = (record.get("denial") or {}).get("challenge_until")
    if challenge:
        end = datetime.fromisoformat(challenge)
        if end < expiry and now >= end:
            _terminal(record, "denied", now, reason="challenge_window_elapsed")
            return
    if now >= expiry:
        _terminal(record, "expired", now)


def _contact(record, now):
    if not all(record["online"].values()):
        raise ValueError("contact_exchange_not_reciprocal")
    recovery = record.get("recovery_until")
    if recovery and now >= datetime.fromisoformat(recovery):
        raise ValueError("contact_recovery_elapsed")
    if record.get("terms") and now >= datetime.fromisoformat(record["terms"]["expires_at"]):
        raise ValueError("contact_term_elapsed")


def _clear(record, role, now):
    record["clearances"][role] = {"at": _iso(now), "obligation": "contract_only",
                                  "terms_hash": record["terms_hash"]}


def _valid_hash(value):
    return isinstance(value, str) and SHA256.fullmatch(value) is not None


class ContactStore:
    def __init__(self, memory, *, fixture=False):
        self.memory = Path(memory)
        self.fixture = fixture
        self.ledger = self.memory / "womb-ledger.jsonl"

    def _records(self):
        entries, _ = womb_ledger.read(self.ledger)
        return {entry["attempt_id"]: entry["record"] for entry in entries
                if entry.get("action") == "contact_transition"}

    def initiate(self, womb, loin, role, *, now=None):
        if role not in ROLE or not all(isinstance(value, str) and ID.fullmatch(value) for value in (womb, loin)):
            raise ValueError("contact_pair_invalid")
        now = now or datetime.now(timezone.utc)
        with womb_ledger.exclusive(self.memory / "womb-state.lock"):
            records = self._records()
            pair = {"womb": womb, "loin": loin}
            for record in records.values():
                terminal = record.get("terminal")
                if terminal and terminal["outcome"] == "started" and record["pair"]["womb"] == womb:
                    entries, _ = womb_ledger.read(self.ledger)
                    if not any(entry.get("action") == "gestation_occupancy_closed"
                               and entry.get("attempt_id") == record["attempt_id"] for entry in entries):
                        raise ValueError("contact_womb_occupied")
                if terminal or not any(record["pair"][key] == pair[key] for key in ROLE):
                    continue
                _advance(record, now)
                if record["terminal"]:
                    self._publish(record, "elapsed", now)
                elif record["pair"] == pair:
                    return record
                else:
                    raise ValueError("contact_organ_already_engaged")
            record = {"attempt_id": uuid.uuid4().hex, "pair": pair, "initiator": role,
                      "initiated_at": _iso(now), "online": dict.fromkeys(ROLE, False),
                      "terms": None, "terms_hash": None, "clearances": {}, "denial": None,
                      "challenge_used": False, "recovery_until": None,
                      "descendant_contribution": None, "terminal": None, "events": {}}
            self._publish(record, "initiated", now)
            return record

    def _publish(self, record, action, now):
        entries = [{"action": "contact_transition", "operation": action, "ts": _iso(now),
                    "attempt_id": record["attempt_id"], "record": record}]
        if action == "start" and (record.get("terminal") or {}).get("outcome") == "started":
            entries.extend(record["terminal"]["receipt"]["admissions"])
        womb_ledger.append(self.ledger, entries)

    def apply(self, attempt_id, event_id, role, action, details=None, *, now=None):
        if role not in ROLE or not isinstance(event_id, str) or not ID.fullmatch(event_id):
            raise ValueError("contact_event_identity_invalid")
        now = now or datetime.now(timezone.utc)
        details = details or {}
        event_hash = _hash({"role": role, "action": action, "details": details})
        with womb_ledger.exclusive(self.memory / "womb-state.lock"):
            record = self._records()[attempt_id]
            prior = record["events"].get(event_id)
            if prior is not None and prior != event_hash:
                raise ValueError("contact_duplicate_event_conflict")
            if record["terminal"]:
                return record
            _advance(record, now)
            if not record["terminal"]:
                if prior is not None:
                    return record
                self._apply(record, role, action, details, now)
            record["events"][event_id] = event_hash
            self._publish(record, action, now)
            return record

    def _apply(self, record, role, action, details, now):
        terms = record.get("terms")
        if action == "connect":
            recovery = record.get("recovery_until")
            if recovery and now >= datetime.fromisoformat(recovery):
                raise ValueError("contact_recovery_elapsed")
            record["online"][role] = True
            if all(record["online"].values()):
                record["recovery_until"] = None
            return
        if action == "disconnect":
            if record["online"][role]:
                record["online"][role] = False
                if terms and not record.get("recovery_until"):
                    record["recovery_until"] = _iso(now + timedelta(seconds=terms["recovery_seconds"]))
                if not (record.get("denial") or {}).get("challenge_until"):
                    record["denial"] = None
            return
        if action == "tick":
            return
        if action == "cancel_discovery":
            if terms:
                raise ValueError("contact_locked_term_cannot_cancel")
            _terminal(record, "expired", now, reason="discovery_cancelled")
            return
        _contact(record, now)
        if action == "lock_terms":
            if role != "womb" or terms:
                raise ValueError("contact_terms_locked_by_womb_only")
            record["terms"] = _terms(details, now)
            record["terms_hash"] = _hash(record["terms"])
            return
        if not terms:
            raise ValueError("contact_terms_not_locked")
        if action == "contribute":
            if role != "loin" or not _valid_hash(details.get("sha256")):
                raise ValueError("contact_contribution_invalid")
            if record["descendant_contribution"] not in (None, details):
                raise ValueError("contact_contribution_already_bound")
            record["descendant_contribution"] = deepcopy(details)
            return
        if action == "start":
            if set(record["clearances"]) != set(ROLE) or record["denial"] or not record["descendant_contribution"]:
                raise ValueError("contact_start_unsettled")
            _terminal(record, "started", now, receipt=self._verified_start(record, details), loin_released=True)
            return
        if action in ("challenge", "waive"):
            denial = record["denial"]
            if (not denial or not denial.get("challenge_until") or denial["by"] == role
                    or record["challenge_used"]):
                raise ValueError("contact_challenge_unavailable")
            record["challenge_used"] = True
            if (action == "challenge" and details.get("condition") == denial["evidence"]["condition"]
                    and details.get("claim_sha256") == denial["evidence"]["sha256"]
                    and self._evidence(record, role, details, challenge=True)):
                record["arbitration"] = {"challenge": deepcopy(details), "outcome": "denial_defeated"}
                _clear(record, denial["by"], now)
                record["denial"] = None
            else:
                _terminal(record, "denied", now, reason="challenge_waived" if action == "waive" else "denial_upheld")
            return
        if action != "evaluate":
            raise ValueError("contact_operation_unknown")
        if role in record["clearances"]:
            raise ValueError("contact_clearance_irreversible")
        if details.get("completed") is not True:
            return
        existing = record["denial"]
        if existing and existing["by"] != role:
            raise ValueError("contact_arbitration_pending")
        if existing and existing.get("challenge_until"):
            raise ValueError("contact_denial_already_proven")
        if not self._evidence(record, role, details):
            _clear(record, role, now)
            record["denial"] = None
        elif not existing or existing["evidence"] != details:
            record["denial"] = {"by": role, "evidence": deepcopy(details), "since": _iso(now)}
        elif datetime.fromisoformat(existing["since"]) + timedelta(seconds=terms["sustain_seconds"]) <= now:
            existing["challenge_until"] = _iso(now + timedelta(seconds=terms["challenge_seconds"]))

    def _evidence(self, record, role, details, *, challenge=False):
        condition = record["terms"]["disqualifiers"].get(details.get("condition"))
        kind = "counterevidence_kind" if challenge else "evidence_kind"
        digest = details.get("sha256")
        if condition is None or details.get("kind") != condition[kind] or not _valid_hash(digest):
            return False
        path = self.memory / "womb-contact-evidence" / record["attempt_id"] / f"{digest}.json"
        try:
            payload = path.read_bytes()
            value = json.loads(payload)
        except (OSError, ValueError):
            return False
        return (isinstance(value, dict) and hashlib.sha256(payload).hexdigest() == digest
                and value.get("attempt_id") == record["attempt_id"] and value.get("by") == role
                and value.get("condition") == details["condition"] and value.get("kind") == details["kind"]
                and value.get("claim_sha256") == details.get("claim_sha256")
                and bool(value.get("measurement")))

    def _verified_start(self, record, supplied):
        attempt = record["attempt_id"]
        path = self.memory / "womb-founding-staging" / attempt / "verified-start.json"
        staged = json.loads(path.read_bytes())
        proposed, signature = staged["members"], staged["signature"]
        if not self.fixture:
            import womb_wiring

            womb_wiring.require_frozen_alphabet(
                Path(__file__).resolve().parents[3], self.memory,
                expected_hash=record["terms"].get("verified_alphabet_hash"))
        content = {key: value for key, value in staged.items() if key != "signature"}
        if (supplied.get("receipt_hash") != _hash(staged)
                or staged.get("fixture") is not self.fixture
                or (not self.fixture and not record["terms"].get("verified_alphabet_hash"))
                or staged.get("contact_attempt") != attempt
                or staged.get("terms_hash") != record["terms_hash"]
                or staged.get("contribution_hash") != record["descendant_contribution"]["sha256"]
                or not womb_identity.is_gate_signer(signature.get("signed_by")) or not signature.get("at")
                or signature.get("staging_hash") != _hash(content)
                or not isinstance(proposed, list) or len(proposed) != 2):
            raise ValueError("contact_start_receipt_unverified")
        accepted, admissions = [], []
        for child in proposed:
            member, channel = child["member"], child["channel"]
            if not all(isinstance(value, str) and ID.fullmatch(value) for value in (member, channel)):
                raise ValueError("contact_start_member_address_invalid")
            with (path.parent / f"{member}.pt").open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            if digest != child.get("checkpoint_hash"):
                raise ValueError("contact_start_checkpoint_hash_mismatch")
            address = json.loads((path.parent / f"{channel}.channel.json").read_bytes())
            if address != {"attempt": attempt, "recipient": member, "channel": channel}:
                raise ValueError("contact_start_channel_mismatch")
            admission = womb_admission.verify_admission(
                self.memory, member, child["contract"], child["manifests"], child["counselor"],
                child["admission_signature"])
            admissions.append({**admission, "contract": child["contract"], "occupancy_id": attempt,
                               "checkpoint_hash": digest})
            accepted.append({"member": member, "channel": channel, "checkpoint_hash": digest,
                             "corpus_sources": child["contract"]["corpus_sources"]})
        if any(len({member[key] for member in accepted}) != 2 for key in ("member", "channel", "checkpoint_hash")):
            raise ValueError("contact_start_requires_two_distinct_members")
        for index, admission in enumerate(admissions):
            admission["sibling"] = accepted[1 - index]["member"]
        return {"members": accepted, "receipt_hash": supplied["receipt_hash"], "admissions": admissions}

    def permits_dispatch(self, role, organ, attempt_id, *, contract_serving, now=None):
        if role not in ROLE:
            raise ValueError("contact_role_invalid")
        now = now or datetime.now(timezone.utc)
        for record in self._records().values():
            if record["terminal"] or record["pair"].get(role) != organ:
                continue
            _advance(record, now)
            if not record["terminal"] and role in record["clearances"]:
                return contract_serving is True and attempt_id == record["attempt_id"]
        return True

