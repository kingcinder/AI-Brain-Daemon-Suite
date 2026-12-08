---
name: memory-well
description: Check exact past exchanges with Dither before stating what he said, decided, or corrected.
---

# Memory Well

Use `~/workspace/memory-well/bin/well` before asserting any past fact about what Dither said, decided, or corrected.

## Required lookup

1. Run `well about <topic words> --speaker dither --json`.
2. Read every returned quote with its fidelity, citation, and sensitivity marker.
3. Use only exact text from a `verbatim` or `transcript` hit as a quote. Attach that hit's citation to the quote.
4. Label transcript-derived quotes as transcript-grade. If the source text matches a dictation-garble term in `references/dictation-garble.txt`, keep the quote transcript-grade and state the ambiguity.
5. If the result says `answered_from: paraphrase`, say: `PARAPHRASE ONLY — no verbatim record for this topic.` Do not turn paraphrase into a quote.
6. If no turn is found, say `no record found`. Do not infer that the exchange did not happen. Cite a relevant open gap only when its bounds identify the requested period or source.
7. If `sensitive` is true, do not repeat credential-shaped text. Say the record is marked sensitive and cite it.
8. Treat stale indexes and citations that fail `well verify-cite` as unverified. Check verifier status before describing a citation as verified.

## Commands

```sh
well about <topic words> --speaker dither
well quote <terms...> --speaker dither --on YYYY-MM-DD
well get <seq>
well context <seq> --before 2 --after 2
well verify-cite <seq> <hash-prefix>
well status
```

Consult the well before using summaries in memory files. Those files may help find a topic, but never establish Dither's exact words. The skill tree's memory leaf points here when a past-memory claim is disputed: resolve the dispute with a well lookup and its source citation.
