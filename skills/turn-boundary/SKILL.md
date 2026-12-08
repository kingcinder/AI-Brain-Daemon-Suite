# Turn Boundary

Builds a start-of-turn evidence packet and mechanically checks completed Juno turns. Both scripts use Python's standard library and workspace paths supplied with `--workspace`; conversation turns use `--turns-dir` or `<workspace>/memory/conversation-turns`.

**Turn-boundary granularity is the fidelity ceiling. Nothing here intercepts, reviews, or
alters a reply mid-generation. Pass 1 shapes the inputs Juno reads at the start of a turn;
Pass 2 adjudicates a turn only after it is complete and recorded.**

See [PROTOCOL.md](PROTOCOL.md) for use rules. The Helm rider is documented but stays unapplied.
