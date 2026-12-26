"""One boundary revalidation run, from fetch to receipt (008 §2-§7)."""

import datetime
import json
import os
import secrets
from dataclasses import dataclass

from . import container, gates, gitenv, materialise, mirror, policy, receipts
from .verdict import FAIL, decide


@dataclass(frozen=True)
class Request:
    head_ref: str
    head_sha: str
    base_ref: str
    base_sha: str
    brief_path: str | None = None


def _now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def check_image(cfg):
    result = container.podman_run("image", "inspect", "--format", "{{.Id}}", cfg.image_id)
    found = result.stdout.decode("ascii", "replace").strip()
    if result.returncode != 0 or found != cfg.image_id:
        raise policy.PolicyRefused(f"approved image {cfg.image_id} is not present")


def _integrity(source, source_manifest, policy_dir, policy_manifest, manifest_dir, manifest_text):
    reasons = []
    try:
        materialise.verify(source, source_manifest)
    except materialise.ManifestMismatch as error:
        reasons.append(f"candidate tree changed: {error}")
    try:
        policy.verify_snapshot(policy_dir, policy_manifest)
    except policy.PolicyRefused as error:
        reasons.append(str(error))
    try:
        with open(os.path.join(manifest_dir, "source.json"), encoding="utf-8") as handle:
            if handle.read() != manifest_text:
                reasons.append("candidate manifest file changed")
    except OSError as error:
        reasons.append(f"candidate manifest file unreadable: {error}")
    return reasons


def run(cfg, request, run_gate=container.run_gate):
    """Run every policy gate on the request's head and append one receipt."""
    run_id = secrets.token_hex(8)
    run_dir = os.path.join(cfg.state_dir, "runs", run_id)
    os.makedirs(os.path.join(cfg.state_dir, "runs"), mode=0o700, exist_ok=True)
    os.mkdir(run_dir, 0o700)
    body = {
        "run_id": run_id,
        "started_at": _now(),
        "head_ref": request.head_ref,
        "base_ref": request.base_ref,
        "candidate_sha": request.head_sha,
        "base_sha": request.base_sha,
        "assurance_revision": cfg.assurance_revision,
        "policy_digest": None,
        "image_digest": cfg.image_id,
        "toolchain_lock_digest": None,
        "brief_digest": None,
        "hidden_suite_digest": receipts.HIDDEN_SUITE,
        "source_manifest_digest": None,
        "gates": [],
    }
    source = os.path.join(run_dir, "src")
    policy_dir = os.path.join(run_dir, "policy")
    manifest_dir = os.path.join(run_dir, "manifest")
    try:
        try:
            check_image(cfg)
            body["toolchain_lock_digest"] = policy.toolchain_lock_digest(cfg)
            git_dir = mirror.ensure(os.path.join(cfg.state_dir, "mirror.git"))
            mirror.fetch_exact(git_dir, cfg.repo_url, request.head_ref, request.head_sha,
                               request.base_ref, request.base_sha)
            source_manifest = materialise.materialise(
                git_dir, f"{request.head_sha}^{{tree}}", source,
                cfg.max_tree_bytes, cfg.max_tree_entries)
            materialise.freeze(source)
            body["source_manifest_digest"] = source_manifest.digest()
            os.mkdir(manifest_dir, 0o700)
            manifest_text = source_manifest.as_json()
            with open(os.path.join(manifest_dir, "source.json"), "x", encoding="utf-8") as handle:
                handle.write(manifest_text)
            materialise.freeze(manifest_dir)
            policy_manifest = policy.snapshot(cfg, policy_dir)
            body["policy_digest"] = policy_manifest.digest()
            approved = policy.load_gates(policy_dir)
            if request.brief_path is not None:
                materialise.check_path(request.brief_path.encode("utf-8"))
                entry = source_manifest.find(request.brief_path)
                if entry is None:
                    raise policy.PolicyRefused(f"brief {request.brief_path} is not in the candidate")
                body["brief_digest"] = entry.oid
            else:
                body["brief_digest"] = "none"
        except (mirror.FetchRefused, materialise.TreeRefused, materialise.ManifestMismatch,
                policy.PolicyRefused, policy.GateConfigError, gitenv.GitError,
                OSError, ValueError) as error:
            body.update(verdict=FAIL, reasons=[f"refused before any gate: {error}"],
                        finished_at=_now())
            return receipts.append(os.path.join(cfg.state_dir, "evidence"), body)

        mounts = container.Mounts(source=source, policy=policy_dir, manifest_dir=manifest_dir)
        results, integrity = [], []
        for gate in approved.gates:
            integrity = _integrity(source, source_manifest, policy_dir, policy_manifest,
                                   manifest_dir, manifest_text)
            if integrity:
                break  # refused before this gate launches
            try:
                command = gates.command(gate, source_manifest)
            except policy.GateConfigError as error:
                results.append(container.GateResult(name=gate.name, removed=True, error=str(error)))
                continue
            name = f"theseus-gate-{run_id}-{gate.name}"
            argv = container.run_argv(name, cfg.image_id, approved.limits, mounts, command)
            results.append(run_gate(gate.name, argv, approved.limits))
        if not integrity:
            integrity = _integrity(source, source_manifest, policy_dir, policy_manifest,
                                   manifest_dir, manifest_text)
        verdict, reasons = decide([g.name for g in approved.gates], results, integrity)
        body.update(gates=[r.evidence() for r in results], verdict=verdict, reasons=reasons,
                    finished_at=_now())
        return receipts.append(os.path.join(cfg.state_dir, "evidence"), body)
    finally:
        for path in (source, policy_dir, manifest_dir):
            materialise.thaw_and_remove(path)
        os.rmdir(run_dir)


def changed_bindings(receipt, current):
    """A receipt is void if any bound value differs from `current` (008 §7)."""
    return [key for key in receipts.BOUND_FIELDS if receipt.get(key) != current.get(key)]


def summary(receipt):
    keys = ("seq", "verdict", "reasons", "candidate_sha", "base_sha", "label", "hash")
    return json.dumps({key: receipt.get(key) for key in keys}, indent=2)
