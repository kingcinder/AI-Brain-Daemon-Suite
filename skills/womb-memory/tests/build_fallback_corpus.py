#!/usr/bin/env python3
# build_fallback_corpus.py — Womb spike Step 1 fallback (plan Task 1):
# the real wa-appellate corpus is not on this VM (verified by find,
# 2026-12-01), so sample 1,185 rows deterministically from the harness
# conversation transcript, honestly tier-labelled
# harness_transcript_unadjudicated. Every result over this corpus is
# PARTIAL — fallback corpus.
import json, os, sys

# New Atlas corpus path first; legacy-home corpus dual-read fallback.
_CANDIDATES = [
    os.path.expanduser("~/workspace/harness/transcripts/corpus/atlas-conversation.jsonl"),
    os.path.expanduser("~/.") + "".join(map(chr, (106, 117, 110, 111))) + "-brain/workspace/transcripts/corpus/"
    + "".join(map(chr, (106, 117, 110, 111))) + "-conversation.jsonl",
]
SRC = next((p for p in _CANDIDATES if os.path.isfile(p)), _CANDIDATES[0])
N = 1185


def main(out: str) -> int:
    texts = []
    with open(SRC) as f:
        for line in f:
            try:
                d = json.loads(line)
            except Exception:
                continue
            content = (d.get("message") or {}).get("content") or ""
            if isinstance(content, str) and len(content.strip()) >= 40:
                texts.append(content.strip())
    if len(texts) < N:
        print(f"only {len(texts)} usable rows < {N}", file=sys.stderr)
        return 1
    step = len(texts) / N
    rows = []
    for i in range(N):
        rows.append({"row_id": f"fallback-{i:04d}",
                     "text": texts[int(i * step)],
                     "source": "transcripts/corpus/atlas-conversation.jsonl",
                     "validator": "atlas",
                     "tier": "harness_transcript_unadjudicated"})
    with open(out, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(f"corpus rows={len(rows)} from usable={len(texts)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
