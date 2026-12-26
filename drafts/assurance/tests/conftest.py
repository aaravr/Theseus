"""Test-suite setup for the runner draft. Run by Z0 only (008 §Roles), from
the protected copy described in README "Running the tests", never from the
agent-writable checkout.

    python3 -I -m pytest tests/unit
    THESEUS_TEST_IMAGE_ID=<id> THESEUS_EVIDENCE_FILE=<path> THESEUS_EVIDENCE_RUN=<id> \
        python3 -I -m pytest tests/integration tests/adversarial
    (WSL: see tests/wsl/README section in README.md)
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "runner"))
sys.path.insert(0, str(HERE))


def pytest_sessionfinish(session, exitstatus):
    world = sys.modules.get("world")
    if world is not None:
        world.remove_labelled_images()
