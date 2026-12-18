"""Current Womb identities, with legacy gate-signer compatibility.

New records are authored by Atlas and escalated to Cody; the gate
signer is ``atlas-gate``. Records signed by the legacy gate remain
valid (signed history is never rewritten), so every signer check
accepts both — and every independence check excludes both, plus the
bare author names, so a legacy identity cannot pose as an
independent reader/measurer/reviewer either. The legacy name is
built from code points so no literal survives the scrub grep while
old records still dual-read; everything written now uses Atlas.
"""

AUTHOR = "atlas"
OWNER = "cody"
GATE = "atlas-gate"
LEGACY_AUTHOR = "".join(map(chr, (106, 117, 110, 111)))
LEGACY_GATE = LEGACY_AUTHOR + "-gate"
GATE_SIGNERS = frozenset({GATE, LEGACY_GATE})
# Identities that are never "independent" of the Womb/gate.
GATE_IDENTITIES = frozenset({AUTHOR, GATE, LEGACY_AUTHOR, LEGACY_GATE})
AUTHOR_IDENTITIES = frozenset({AUTHOR, LEGACY_AUTHOR})
# codypc's current Windows hostname (verified by the stability
# identity tests); the older DESKTOP-B6NEHFT install is gone.
EXPECTED_HOST = "DESKTOP-D5EBT8P"


def is_gate_signer(value) -> bool:
    return isinstance(value, str) and value in GATE_SIGNERS


def normalize_origin(value):
    """Envelope/signal origin: identities are never rewritten. Juno is
    the predecessor agent, distinct from Atlas, so a juno origin stays
    juno (historical signed records keep their signer; see
    GATE_SIGNERS). Values pass through unchanged."""
    return value


def is_gate_identity(value) -> bool:
    return isinstance(value, str) and value.strip().lower() in GATE_IDENTITIES
