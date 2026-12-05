#!/usr/bin/env python3
"""Build the synthetic test DB for extract_resolved.py (spec §7)."""
import sqlite3, sys

path = sys.argv[1]
con = sqlite3.connect(path)
con.executescript("""
CREATE TABLE passages(rowid INTEGER PRIMARY KEY, source_id TEXT NOT NULL,
                      chunk_idx INTEGER NOT NULL, section_anchor TEXT,
                      char_start INTEGER, char_end INTEGER, text TEXT NOT NULL);
CREATE TABLE labels_audit(passage_id INTEGER, source_id TEXT, label TEXT,
                          status TEXT, validator TEXT, tier TEXT);
""")
for i in range(1, 11):
    con.execute("INSERT INTO passages VALUES (?,?,?,?,?,?,?)",
                (i, f"op:{1000+i}", 0, None, 0, 10, f"Passage text {i}."))
rows = [
    # 4 genuinely resolved
    (1, "op:1001", "HOLDING", "adjudicated", "gpt6-author", None),
    (2, "op:1002", "ANALYSIS", "adjudicated", "gpt6-author", None),
    (3, "op:1003", "FACTS", "resolved", "gpt6-author", None),
    (4, "op:1004", "ORDER", "final", "gpt6-author", None),
    # unresolved states
    (5, "op:1005", "HOLDING", "pending_review", "gpt6-author", None),
    (6, "op:1006", "FACTS", "pending_review", "gpt6-author", None),
    (7, "op:1007", "ANALYSIS", "unreviewed", None, None),
    (8, "op:1008", "ORDER", "proposed", "gpt6-author", None),
    # resolved but quarantined source
    (9, "op:2715357", "HOLDING", "adjudicated", "gpt6-author", None),
    # resolved but out-of-vocabulary label
    (10, "op:1010", "DISCUSSION_SECTION", "adjudicated", "gpt6-author", None),
]
con.executemany("INSERT INTO labels_audit VALUES (?,?,?,?,?,?)", rows)
con.commit()
print("synthetic DB written:", path)
