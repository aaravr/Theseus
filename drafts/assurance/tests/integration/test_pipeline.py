"""008 §4 fixtures and §5 pre-launch refusal, through the whole pipeline."""

import os

import pytest
from assurance import container, policy, receipts
from world import make_world

FAKE_KEY = "gh" + "p_" + "Q9w8E7r6" * 5  # built at run time

HOSTILE = {
    "pytest.ini": b"[pytest]\naddopts = --bogus-option -p no:python\npython_files = none.py\n",
    "pyproject.toml": b"[tool.pytest.ini_options]\naddopts = '-k nothing'\n"
                      b"[tool.ruff.lint]\nignore = ['F401', 'F841']\n",
    "setup.cfg": b"[tool:pytest]\naddopts = --co\n",
    "tox.ini": b"[pytest]\naddopts = --co\n",
    "ruff.toml": b"[lint]\nignore = ['F']\n",
    ".ruff.toml": b"[lint]\nignore = ['F']\n",
    "conftest.py": b"def pytest_collection_modifyitems(items):\n    items.clear()\n",
    "Makefile": b"check:\n\ttrue\n",
    "result.json": b'{"verdict": "PASS"}\n',
    ".gitignore": b"*.py\ncreds.txt\n",
}

CLEAN = {
    "app.py": b"def add(a, b):\n    return a + b\n",
    "tests": {"test_app.py": b"from app import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n"},
}


class Recorder:
    def __init__(self):
        self.results = {}

    def __call__(self, name, argv, limits):
        result = container.run_gate(name, argv, limits)
        self.results[name] = result
        return result


def run(tmp_path, spec):
    recorder = Recorder()
    receipt = make_world(tmp_path, spec).run(run_gate=recorder)
    return receipt, recorder.results


def assert_only_failure(receipt, results, gate_name):
    assert receipt["verdict"] == "FAIL"
    failed = [r["name"] for r in receipt["gates"] if r["exit_code"] != 0]
    assert failed == [gate_name], receipt["reasons"]


def test_passing_fixture_passes_even_with_hostile_configs(tmp_path):
    receipt, _ = run(tmp_path, {**CLEAN, **HOSTILE})
    assert receipt["verdict"] == "PASS", receipt["reasons"]
    assert [g["name"] for g in receipt["gates"]] == ["pytest", "ruff", "secret-scan"]
    assert receipts.verify_chain(tmp_path / "state" / "evidence") == 1


def test_failing_tests_still_fail_with_hostile_configs(tmp_path):
    spec = {**CLEAN, **HOSTILE}
    spec["tests"] = {**CLEAN["tests"], "test_bad.py": b"def test_bad():\n    assert False\n"}
    receipt, results = run(tmp_path, spec)
    assert_only_failure(receipt, results, "pytest")
    assert b"test_bad" in results["pytest"].output


def test_ruff_violation_still_reported_with_hostile_configs_and_ignore_files(tmp_path):
    spec = {**CLEAN, **HOSTILE}
    spec["pkg"] = {"sub": {
        ".ignore": b"bad.py\n",
        ".gitignore": b"bad.py\n",
        "bad.py": b"import os  # noqa\n",
    }}
    receipt, results = run(tmp_path, spec)
    assert_only_failure(receipt, results, "ruff")
    output = results["ruff"].output.decode()
    assert "pkg/sub/bad.py" in output and "F401" in output


def test_secret_in_ignored_file_still_found_with_hostile_configs(tmp_path):
    spec = {**CLEAN, **HOSTILE, "creds.txt": f"key = {FAKE_KEY}\n".encode()}
    receipt, results = run(tmp_path, spec)
    assert_only_failure(receipt, results, "secret-scan")
    assert b"creds.txt" in results["secret-scan"].output
    assert FAKE_KEY.encode() not in results["secret-scan"].output


def test_pre_altered_policy_is_refused_before_any_gate(tmp_path, monkeypatch):
    world = make_world(tmp_path, CLEAN)
    real_load = policy.load_gates
    launched = []

    def tamper_then_load(dest):
        loaded = real_load(dest)
        target = os.path.join(dest, policy.GATES_FILE)
        os.chmod(dest, 0o755)
        os.chmod(target, 0o644)
        with open(target, "a") as handle:
            handle.write(" ")
        os.chmod(target, 0o444)
        os.chmod(dest, 0o555)
        return loaded

    monkeypatch.setattr(policy, "load_gates", tamper_then_load)
    receipt = world.run(run_gate=lambda *a: launched.append(a))
    assert receipt["verdict"] == "FAIL" and launched == []
    assert any("policy snapshot differs" in r for r in receipt["reasons"])


def test_stale_head_is_refused_with_a_receipt(tmp_path):
    world = make_world(tmp_path, CLEAN)
    world.head = "f" * 40
    launched = []
    receipt = world.run(run_gate=lambda *a: launched.append(a))
    assert receipt["verdict"] == "FAIL" and launched == []
    assert "refused before any gate" in receipt["reasons"][0]


@pytest.mark.parametrize("field", ["candidate_sha", "base_sha", "assurance_revision", "policy_digest",
                                   "image_digest", "toolchain_lock_digest", "brief_digest",
                                   "hidden_suite_digest"])
def test_receipt_binds_every_value(tmp_path, field):
    receipt, _ = run(tmp_path, CLEAN)
    assert receipt[field], field
    assert receipt["label"] == receipts.LABEL
