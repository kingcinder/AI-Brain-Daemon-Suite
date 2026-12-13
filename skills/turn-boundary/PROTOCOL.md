# Turn-Boundary Protocol

**Turn-boundary granularity is the fidelity ceiling. Nothing here intercepts, reviews, or
alters a reply mid-generation. Pass 1 shapes the inputs Juno reads at the start of a turn;
Pass 2 adjudicates a turn only after it is complete and recorded.**

## Text chat

At turn start, read `memory/turn-packet.md` or `.json` before answering when the turn touches harness state, health, the twins/womb, or any standing commitment. Treat every `STALE` section as unknown, not as good news.

When previous-turn flags show `loop_detected` or `refrain_hit`, name the signal internally and change the act: answer the actual last sentence, add a fact or a real question, or stop. Do not recite the flag. A `refrain_hit` can fire when someone mentions or discusses a refrain; treat it as a prompt to check, not proof of relapse.

## Voice

Per-utterance reads are impossible. Rely on packet freshness (pulse cadence about 30 minutes) and Pass 2 flags surfacing at the next text turn or wake.

## Evidence

The packet is evidence, not an order. It never overrides Dither's live word.
