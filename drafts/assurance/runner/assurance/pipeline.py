"""One boundary revalidation run, from fetch to receipt (008 §2-§7), and the
check that a receipt is still current."""

import datetime
import json
import os
import secrets
from dataclasses import dataclass

from . import container, gates, gitenv, materialise, mirror, policy, receipts
from . import install as installation
from .verdict import FAIL, PASS, decide

REFUSALS = (mirror.FetchRefused, materialise.TreeRefused, materialise.ManifestMismatch,
            policy.PolicyRefused, policy.GateConfigError, installation.InstallRefused,
            gitenv.GitError, OSError, ValueError)


@dataclass(frozen=True)
class Request:
    head_ref: str
    head_sha: str
    base_ref: str
    base_sha: str
    brief_path: str | None  # required unless no_brief
    no_brief: bool = False


def _now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def _brief(request, source_manifest):
    if request.no_brief == (request.brief_path is not None):
        raise policy.PolicyRefused("name exactly one of a brief path or explicit no brief")
    if request.no_brief:
        return "none (Z0 declared no brief)"
    materialise.check_path(request.brief_path.encode("utf-8"))
    entry = source_manifest.find(request.brief_path)
    if entry is None:
        raise policy.PolicyRefused(f"brief {request.brief_path} is not in the candidate")
    if entry.mode not in (materialise.REGULAR, materialise.EXECUTABLE):
        raise policy.PolicyRefused(f"brief {request.brief_path} is not a regular file")
    return entry.oid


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


def run(cfg, install, request, run_gate=container.run_gate, podman_run=container.podman_run):
    """Run every policy gate on the request's head and append one receipt.

    Inputs stay frozen and in place unless every container's removal was
    confirmed; a gate whose removal is uncertain stops any further launch.
    """
    run_id = secrets.token_hex(8)
    runs = os.path.join(cfg.state_dir, "runs")
    os.makedirs(runs, mode=0o700, exist_ok=True)
    run_dir = os.path.join(runs, run_id)
    os.mkdir(run_dir, 0o700)
    source = os.path.join(run_dir, "src")
    policy_dir = os.path.join(run_dir, "policy")
    manifest_dir = os.path.join(run_dir, "manifest")
    body = {
        "run_id": run_id, "started_at": _now(), "stage": "refused", "usable": False,
        "head_ref": request.head_ref, "candidate_sha": request.head_sha,
        "base_ref": request.base_ref, "base_sha": request.base_sha,
        "assurance_revision": install.assurance_revision, "install_digest": install.digest(),
        "image_digest": install.image_id, "toolchain_lock_digest": install.lock_blob,
        "policy_digest": None, "brief_path": request.brief_path, "brief_digest": None,
        "hidden_suite_digest": receipts.HIDDEN_SUITE, "source_manifest_digest": None, "gates": [],
    }
    disposed = True
    try:
        try:
            installation.verify(install, cfg.assurance_git_dir, podman_run)
            git_dir = mirror.ensure(os.path.join(cfg.state_dir, "mirror.git"))
            mirror.fetch_exact(git_dir, cfg.repo_url, request.head_ref, request.head_sha,
                               request.base_ref, request.base_sha)
            source_manifest = materialise.materialise(
                git_dir, f"{request.head_sha}^{{tree}}", source,
                cfg.max_tree_bytes, cfg.max_tree_entries)
            materialise.freeze(source)
            body["source_manifest_digest"] = source_manifest.digest()
            body["brief_digest"] = _brief(request, source_manifest)
            os.mkdir(manifest_dir, 0o700)
            manifest_text = source_manifest.as_json()
            with open(os.path.join(manifest_dir, "source.json"), "x", encoding="utf-8") as handle:
                handle.write(manifest_text)
            materialise.freeze(manifest_dir)
            policy_manifest = policy.snapshot(cfg, install, policy_dir)
            body["policy_digest"] = policy_manifest.digest()
            approved = policy.load_gates(policy_dir)
        except REFUSALS as error:
            body.update(verdict=FAIL, reasons=[f"refused before any gate: {error}"], finished_at=_now())
            return receipts.append(os.path.join(cfg.state_dir, "evidence"), body)

        mounts = container.Mounts(source=source, policy=policy_dir, manifest_dir=manifest_dir)
        results, integrity, stopped = [], [], []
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
            argv = container.run_argv(name, install.image_id, approved.limits, mounts, command)
            result = run_gate(gate.name, argv, approved.limits, install.image_id)
            results.append(result)
            if not result.removed:
                disposed = False
                stopped.append(f"stopped: removal of {result.container} not confirmed; inputs kept at {run_dir}")
                break
        if not integrity:
            integrity = _integrity(source, source_manifest, policy_dir, policy_manifest,
                                   manifest_dir, manifest_text)
        verdict, reasons = decide([g.name for g in approved.gates], results, integrity + stopped)
        body.update(stage="complete", usable=verdict == PASS, gates=[r.evidence() for r in results],
                    verdict=verdict, reasons=reasons, finished_at=_now())
        return receipts.append(os.path.join(cfg.state_dir, "evidence"), body)
    except BaseException:
        disposed = False  # unknown state: keep the inputs for inspection
        raise
    finally:
        if disposed:
            for path in (source, policy_dir, manifest_dir):
                materialise.thaw_and_remove(path)
            os.rmdir(run_dir)


def _remote_sha(git_dir, url, ref):
    mirror.check_ref(ref)
    out = gitenv.run(git_dir, "ls-remote", "--", url, ref, limit=4096).decode("ascii").split()
    return out[0] if len(out) == 2 and out[1] == ref else None


def current_bindings(cfg, install, receipt):
    """Recompute, independently of the receipt, every value it binds."""
    git_dir = os.path.join(cfg.state_dir, "mirror.git")
    head = _remote_sha(git_dir, cfg.repo_url, receipt["head_ref"])
    listing = gitenv.run(cfg.assurance_git_dir, "ls-tree", "-r", "-z", "-l", "--full-tree",
                         install.policy_tree,
                         limit=cfg.max_tree_entries * materialise.LISTING_BYTES_PER_ENTRY)
    entries = sorted(materialise.parse_ls_tree(listing, cfg.max_tree_entries), key=lambda e: e.path)
    brief = None
    if receipt.get("brief_path") is None:
        brief = receipt.get("brief_digest") if str(receipt.get("brief_digest", "")).startswith("none") else None
    elif head is not None:
        try:
            brief = gitenv.rev_parse(git_dir, f"{head}:{receipt['brief_path']}")
        except gitenv.GitError:
            brief = None
    return {
        "head_ref": receipt["head_ref"], "candidate_sha": head,
        "base_ref": receipt["base_ref"],
        "base_sha": _remote_sha(git_dir, cfg.repo_url, receipt["base_ref"]),
        "assurance_revision": install.assurance_revision, "install_digest": install.digest(),
        "policy_digest": materialise.Manifest(tuple(entries)).digest(),
        "image_digest": install.image_id, "toolchain_lock_digest": install.lock_blob,
        "brief_path": receipt.get("brief_path"), "brief_digest": brief,
        "hidden_suite_digest": receipts.HIDDEN_SUITE,
    }


def changed_bindings(receipt, current):
    """A receipt is void if any bound value differs from `current` (008 §7)."""
    return [key for key in receipts.BOUND_FIELDS if receipt.get(key) != current.get(key)]


def check_receipt(cfg, install, receipt, podman_run=container.podman_run):
    """'CURRENT' only for a complete PASS receipt whose bindings all still hold."""
    if receipt.get("stage") != "complete" or not receipt.get("usable"):
        return "NOT USABLE", [receipt.get("stage"), receipt.get("verdict")]
    try:
        installation.verify(install, cfg.assurance_git_dir, podman_run)
    except installation.InstallRefused as error:
        return "VOID", [f"installation: {error}"]
    changed = changed_bindings(receipt, current_bindings(cfg, install, receipt))
    return ("VOID", changed) if changed else ("CURRENT", [])


def summary(receipt):
    keys = ("seq", "stage", "usable", "verdict", "reasons", "candidate_sha", "base_sha", "label", "hash")
    return json.dumps({key: receipt.get(key) for key in keys}, indent=2)
