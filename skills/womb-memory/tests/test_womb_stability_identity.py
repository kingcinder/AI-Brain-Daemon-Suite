import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import womb_stability


def census(host="DESKTOP-D5EBT8P"):
    return {
        "host_name": host,
        "user_name": "cody",
        "cpu": ["AMD Ryzen 7 3700X 8-Core Processor"],
        "video": [
            {"Name": "NVIDIA Quadro K600", "DriverVersion": "30.0.14.7514"},
            {"Name": "AMD Radeon RX 5700 XT", "DriverVersion": "32.0.21045.29003"},
        ],
    }


def test_current_host_identity_accepts_verified_directml_box():
    assert womb_stability._matches_directml_identity(census(), "AMD Radeon RX 5700 XT")


def test_old_or_unexpected_host_identity_remains_refused():
    assert not womb_stability._matches_directml_identity(
        census("DESKTOP-X1UNKNOWN"), "AMD Radeon RX 5700 XT"
    )
    assert not womb_stability._matches_directml_identity(
        census(), "NVIDIA Quadro K600"
    )
