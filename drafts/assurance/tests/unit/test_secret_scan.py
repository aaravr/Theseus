"""008 §4: the policy secret scan walks the manifest, so ignore rules don't apply."""

import json
import subprocess
import sys
from pathlib import Path

SCAN = Path(__file__).resolve().parents[2] / "policy" / "public" / "secret_scan.py"
# Built at run time so this file never contains a credential-shaped string.
FAKE_KEY = "gh" + "p_" + "A1b2C3d4" * 5


def run_scan(tmp_path, files):
    src = tmp_path / "src"
    src.mkdir()
    entries = []
    for name, data in files.items():
        (src / name).parent.mkdir(parents=True, exist_ok=True)
        (src / name).write_text(data)
        entries.append({"path": name, "mode": "100644", "blob": "0" * 40})
    manifest = tmp_path / "source.json"
    manifest.write_text(json.dumps({"entries": entries}))
    return subprocess.run([sys.executable, "-I", str(SCAN), str(manifest), str(src)],
                          capture_output=True, text=True, check=False)


def test_secret_in_a_gitignored_file_is_found(tmp_path):
    result = run_scan(tmp_path, {".gitignore": "creds.txt\n", "creds.txt": f"x = {FAKE_KEY}\n"})
    assert result.returncode == 1
    assert "creds.txt" in result.stdout and FAKE_KEY not in result.stdout


def test_clean_tree_passes(tmp_path):
    result = run_scan(tmp_path, {"a.py": "print('hello')\n"})
    assert result.returncode == 0, result.stdout


def test_unreadable_entry_is_incomplete_not_pass(tmp_path):
    result = run_scan(tmp_path, {"a.py": "x\n"})
    manifest = tmp_path / "source.json"
    data = json.loads(manifest.read_text())
    data["entries"].append({"path": "missing.py", "mode": "100644", "blob": "0" * 40})
    manifest.write_text(json.dumps(data))
    result = subprocess.run([sys.executable, "-I", str(SCAN), str(manifest), str(tmp_path / "src")],
                            capture_output=True, text=True, check=False)
    assert result.returncode == 2
