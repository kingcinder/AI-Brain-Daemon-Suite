# A5 batch replay

One call emits one unsigned JSON report with every founding organ and all 77 mapped flows. Public flow checks cover delayed delivery, state writes, recipients, acknowledgment, and duplicate replay after state serialization. Public slot probes check finite, correctly shaped activations. Neither check supplies a sealed held-out organ score.

From the project root, with the Womb Python environment:

- Fixture: `python skills/womb-memory/scripts/a5_batch.py --fixture`
- Inventory: `python skills/womb-memory/scripts/a5_batch.py`
- Candidate: `python skills/womb-memory/scripts/a5_batch.py --checkpoint F0.pt --checkpoint-sha256 LOWERCASE_SHA256 --tokenizer founding-tokenizer.json`

A candidate must provide the exact hash, full F0 shape and weights, mapped-flow pin, and matching tokenizer. Until approved organ-specific held-out suites produce real measurements, all held-out scores are null. This runner never issues a certificate, modifies an A5/A6 gate, or changes the live daemon. Exit 0 means fixture smoke passed; exit 1 means a public check failed; exit 2 means invalid inputs; exit 3 means a report was emitted but qualification is not established.

The saved fixture JSON is reviewable plumbing evidence, not measured F0 or independent review. A5 still requires versioned held-out organ suites, results from a pinned F0, and separate independent review and gate signing.
