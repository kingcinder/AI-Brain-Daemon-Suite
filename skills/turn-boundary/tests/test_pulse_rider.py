"""Run the disposable pulse-rider contract on its supported POSIX shell."""
import os
from pathlib import Path
import subprocess

import pytest


@pytest.mark.skipif(os.name != "posix", reason="pulse requires POSIX shell tools")
def test_disposable_pulse_rider():
    script = Path(__file__).with_suffix(".sh")
    subprocess.run(["bash", str(script)], check=True, timeout=90)
