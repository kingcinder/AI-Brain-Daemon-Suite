# Turn Boundary

Builds a start-of-turn evidence packet and mechanically checks completed Atlas turns (historical Juno turns still accepted). Both scripts use Python's standard library and workspace paths supplied with `--workspace`; conversation turns use `--turns-dir` or `<workspace>/memory/conversation-turns`.

**Turn-boundary granularity is the fidelity ceiling. Nothing here intercepts, reviews, or
alters a reply mid-generation. Pass 1 shapes the inputs Atlas reads at the start of a turn;
Pass 2 adjudicates a turn only after it is complete and recorded.**

See [PROTOCOL.md](PROTOCOL.md) for use rules. The Helm rider is documented but stays unapplied.

Agent turns are identified by role: `atlas` (or generic `assistant`)
is Atlas, `juno` is the predecessor's historical turns. Both are
adjudicated; consecutive-similarity state is kept per agent, because
Atlas is not Juno.
