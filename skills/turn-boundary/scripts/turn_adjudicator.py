#!/usr/bin/env python3
"""Pass 2 mechanical turn adjudicator.

Turn-boundary granularity is the fidelity ceiling. Nothing here intercepts, reviews, or
alters a reply mid-generation. Pass 1 shapes the inputs Atlas reads at the start of a turn;
Pass 2 adjudicates a turn only after it is complete and recorded.
"""

from __future__ import annotations

import argparse
import json
import re
import tempfile
import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DEFAULT_WORKSPACE = Path("~/.juno-brain/workspace")
SCRIPT_DIR = Path(__file__).resolve().parent
REFRAINS_PATH = SCRIPT_DIR / "banned_refrains.json"
COMMITMENT_RE = re.compile(r"\bi\s+(?:will|['’]ll|promise|won't|will\s+not)\b", re.IGNORECASE)
WORD_RE = re.compile(r"[\w']+", re.UNICODE)
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])(?:\s+|$)|\n+")
BULLET_PREFIX_RE = re.compile(r"(?m)^\s*(?:[-*]\s+|\d+\.\s+)")
# Agent turns carry an identity, not just a generic role: "atlas" (or
# generic "assistant" from the live runtime) is Atlas; "juno" is the
# predecessor agent's historical turns. Both are adjudicated, but
# consecutive-similarity state is kept per agent -- Atlas is not Juno
# and her turns are never compared as a continuation of Juno's.
AGENT_ROLE_IDENTITY = {"atlas": "atlas", "assistant": "atlas", "juno": "juno"}


def agent_identity(turn: dict[str, Any]) -> str | None:
    return AGENT_ROLE_IDENTITY.get(str(turn.get("role", "")))


def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')).strip().lower()


def words(text: str) -> list[str]:
    return WORD_RE.findall(normalize_text(text))


def sentence_texts(text: str, *, normalize: bool = False) -> list[str]:
    stripped = BULLET_PREFIX_RE.sub("", text)
    sentences = [sentence.strip() for sentence in SENTENCE_SPLIT_RE.split(stripped) if sentence.strip()]
    if normalize:
        return [normalize_text(sentence) for sentence in sentences]
    return sentences


def ngrams(tokens: list[str], size: int) -> list[tuple[str, ...]]:
    return [tuple(tokens[i:i + size]) for i in range(max(0, len(tokens) - size + 1))]


def jaccard(left: set[tuple[str, ...]], right: set[tuple[str, ...]]) -> float:
    union = left | right
    return len(left & right) / len(union) if union else 0.0


def load_refrains() -> list[str]:
    try:
        patterns = json.loads(REFRAINS_PATH.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return []
    return [normalize_text(item) for item in patterns if isinstance(item, str) and item.strip()]


def adjudicate(turn: dict[str, Any], previous_by_chat: dict[str, list[tuple[str, ...]]],
               refrains: list[str]) -> tuple[dict[str, Any], list[tuple[str, ...]]]:
    raw_text = str(turn.get("text", ""))
    normalized = normalize_text(raw_text)
    tokens = words(raw_text)
    sentences_norm = sentence_texts(raw_text, normalize=True)
    counts = Counter(sentence for sentence in sentences_norm if sentence)
    repeated = sorted(((sentence, count) for sentence, count in counts.items() if count >= 3),
                      key=lambda item: (-item[1], item[0]))
    loop_signals: list[str] = []
    if repeated:
        loop_signals.append("repeated_sentence")

    grams8 = ngrams(tokens, 8)
    if len(tokens) >= 40 and grams8:
        counts8 = Counter(grams8)
        duplicate_positions = sum(counts8[gram] > 1 for gram in grams8)
        if duplicate_positions / len(grams8) > 0.25:
            loop_signals.append("internal_ngram")

    grams5 = ngrams(tokens, 5)
    chat = str(turn.get("chat", ""))
    current5 = set(grams5)
    prior = set(previous_by_chat.get(chat, []))
    if prior and current5 and jaccard(current5, prior) >= 0.5:
        loop_signals.append("consecutive_similarity")

    refrain_hits = [pattern for pattern in refrains if pattern in normalized]
    commitments = []
    for sentence in sentence_texts(raw_text):
        normalized_sentence = normalize_text(sentence)
        if COMMITMENT_RE.search(normalized_sentence) or "standing order" in normalized_sentence or "ordered" in normalized_sentence:
            commitments.append(sentence[:300])
            if len(commitments) == 5:
                break

    result = {
        "signal_id": turn.get("signal_id"),
        "agent": agent_identity(turn),
        "chat": turn.get("chat"),
        "ts": turn.get("ts"),
        "adjudicated_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "loop_detected": bool(loop_signals),
        "loop_signals": loop_signals,
        "top_repeated_sentence": repeated[0][0] if repeated else None,
        "refrain_hits": refrain_hits,
        "commitments": commitments,
        "word_count": len(tokens),
        "truncated": bool(turn.get("truncated", False)),
    }
    return result, grams5


def read_ledger(ledger_path: Path) -> tuple[list[dict[str, Any]], set[str]]:
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    try:
        with ledger_path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if not line.endswith("\n"):
                    raise ValueError("partial adjudication ledger, review required")
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    raise ValueError("invalid adjudication ledger") from None
                if not isinstance(row, dict) or row.get("signal_id") is None or str(row["signal_id"]) in seen:
                    raise ValueError("missing or duplicate adjudication identity")
                rows.append(row)
                seen.add(str(row["signal_id"]))
    except FileNotFoundError:
        pass
    return rows, seen


def load_watermark(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {}


def write_flags(flags_path: Path, ledger_rows: list[dict[str, Any]]) -> None:
    # Flags steer Atlas's next turn packet, so only Atlas verdicts count.
    # Legacy rows predate the agent stamp and are Juno's, never Atlas's:
    # a missing/unknown agent is treated as Juno, not assumed Atlas.
    atlas_rows = [row for row in ledger_rows if row.get("agent") == "atlas"]
    agent_rows = atlas_rows[-50:]
    latest_loop = next((row for row in reversed(agent_rows) if row.get("loop_detected")), None)
    latest_refrain = next((row for row in reversed(agent_rows) if row.get("refrain_hits")), None)
    refrain_patterns: list[str] = []
    for row in agent_rows:
        for pattern in row.get("refrain_hits", []):
            if pattern not in refrain_patterns:
                refrain_patterns.append(pattern)
    flags = {
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "agent": "atlas",
        "window": "last 50 processed atlas turns",
        "loop_detected": latest_loop is not None,
        "latest_loop_signal_id": latest_loop.get("signal_id") if latest_loop else None,
        "refrain_hit": latest_refrain is not None,
        "refrain_patterns": refrain_patterns,
        "latest_refrain_signal_id": latest_refrain.get("signal_id") if latest_refrain else None,
        "turns_processed_total": len(ledger_rows),
        "atlas_turns_processed_total": len(atlas_rows),
    }
    atomic_write(flags_path, json.dumps(flags, ensure_ascii=False, indent=2) + "\n")


def run_adjudicator(workspace: Path, turns_dir: Path) -> int:
    mem = workspace / "memory"
    mem.mkdir(parents=True, exist_ok=True)
    # OS releases the lock on interruption. Acquire before reading any cursor.
    with (mem / ".turn-adjudication.lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        return _adjudicate_locked(mem, turns_dir)


def _adjudicate_locked(mem: Path, turns_dir: Path) -> int:
    ledger_path = mem / "turn-adjudication-ledger.jsonl"
    watermark_path = mem / "turn-adjudicator-watermark.json"
    flags_path = mem / "turn-flags.json"
    ledger_rows, seen_ids = read_ledger(ledger_path)
    watermark = load_watermark(watermark_path)
    previous_by_chat: dict[tuple[str, str], list[tuple[str, ...]]] = {}
    # Current watermark entries carry the agent identity; legacy
    # prev_juno_5grams entries predate Atlas and are Juno's by name.
    for field, legacy_agent in (("prev_agent_5grams", None),
                                ("prev_juno_5grams", "juno")):
        prior_value = watermark.get(field, [])
        if isinstance(prior_value, list):
            for item in prior_value:
                if isinstance(item, dict) and isinstance(item.get("chat"), str) and isinstance(item.get("grams"), list):
                    agent = item.get("agent") if isinstance(item.get("agent"), str) else legacy_agent
                    if agent in ("atlas", "juno"):
                        previous_by_chat.setdefault(
                            (item["chat"], agent),
                            [tuple(str(word) for word in gram) for gram in item["grams"] if isinstance(gram, list)])
    refrains = load_refrains()
    processed = 0
    last_signal_id = watermark.get("last_signal_id")

    try:
        turn_files = sorted(turns_dir.glob("conv_*.json"), key=lambda path: path.name)
    except OSError:
        turn_files = []
    turns: list[tuple[Path, dict[str, Any]]] = []
    turns_by_id: dict[str, dict[str, Any]] = {}
    for path in turn_files:
        try:
            turn = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            continue
        if isinstance(turn, dict):
            turns.append((path, turn))
            if turn.get("signal_id") is not None:
                turns_by_id[str(turn["signal_id"])] = turn

    # Recover the narrow crash window after the ledger flush but before watermark rename.
    if ledger_rows and ledger_rows[-1].get("signal_id") != watermark.get("last_signal_id"):
        previous_by_chat = {}
        for row in ledger_rows:
            source_turn = turns_by_id.get(str(row.get("signal_id")))
            identity = agent_identity(source_turn) if source_turn else None
            if source_turn and identity:
                previous_by_chat[(str(source_turn.get("chat", "")), identity)] = ngrams(words(str(source_turn.get("text", ""))), 5)

        latest = ledger_rows[-1]["signal_id"]
        if all(str(row["signal_id"]) in turns_by_id for row in ledger_rows):
            restored = {
                "last_signal_id": latest,
                "last_ts": turns_by_id[str(latest)].get("ts"),
                "processed_count": len(ledger_rows),
                "prev_agent_5grams": [{"chat": chat, "agent": agent,
                                       "grams": [list(g) for g in grams]}
                                      for (chat, agent), grams in sorted(previous_by_chat.items())],
            }
            atomic_write(watermark_path, json.dumps(restored, ensure_ascii=False, indent=2) + "\n")

    for path, turn in turns:
        identity = agent_identity(turn)
        if identity is None:
            continue
        signal_id = turn.get("signal_id")
        if signal_id is None or str(signal_id) in seen_ids:
            continue
        chat_key = (str(turn.get("chat", "")), identity)
        verdict, grams5 = adjudicate(
            turn, {chat_key[0]: previous_by_chat.get(chat_key, [])}, refrains)
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        with ledger_path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(verdict, ensure_ascii=False, separators=(",", ":")) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        ledger_rows.append(verdict)
        seen_ids.add(str(signal_id))
        previous_by_chat[chat_key] = grams5
        last_signal_id = signal_id
        processed += 1
        watermark_value = {
            "last_signal_id": last_signal_id,
            "last_ts": turn.get("ts"),
            "processed_count": len(ledger_rows),
            "prev_agent_5grams": [
                {"chat": name, "agent": agent, "grams": [list(gram) for gram in grams]}
                for (name, agent), grams in sorted(previous_by_chat.items())
            ],
        }
        atomic_write(watermark_path, json.dumps(watermark_value, ensure_ascii=False, indent=2) + "\n")

    # A previous pulse can die after the last ledger fsync and before
    # publishing flags. Recover that projection without a duplicate verdict.
    if processed or (ledger_rows and load_watermark(flags_path).get("turns_processed_total") != len(ledger_rows)):
        write_flags(flags_path, ledger_rows)
    print(f"turn-adjudicator: processed {processed} new agent turns; total {len(ledger_rows)}")
    return processed


def main() -> int:
    parser = argparse.ArgumentParser(description="Mechanically adjudicate completed Atlas turns (historical Juno turns still accepted).")
    parser.add_argument("--workspace", type=Path, default=DEFAULT_WORKSPACE)
    parser.add_argument("--turns-dir", type=Path, default=None)
    args = parser.parse_args()
    workspace = args.workspace.expanduser().resolve()
    turns_dir = (args.turns_dir or workspace / "memory" / "conversation-turns").expanduser().resolve()
    run_adjudicator(workspace, turns_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
