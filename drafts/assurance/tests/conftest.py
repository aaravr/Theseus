"""Test-suite setup for the runner draft. Run by Z0 only (008 §Roles):

    cd drafts/assurance && python -m pytest tests/unit
    THESEUS_TEST_IMAGE_ID=<id> THESEUS_EVIDENCE_FILE=<path> python -m pytest tests/integration tests/adversarial
    THESEUS_EVIDENCE_FILE=<path> python -m pytest tests/wsl/test_workstation.py      (agent context)
    THESEUS_REPLICA_IMAGE=<id> THESEUS_EVIDENCE_FILE=<path> python -m pytest tests/wsl/test_replica.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "runner"))
sys.path.insert(0, str(HERE))
