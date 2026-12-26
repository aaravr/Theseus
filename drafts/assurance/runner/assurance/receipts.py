"""Append-only, hash-chained receipts in the evidence store (008 §7).

Each line is one JSON receipt whose `hash` covers every other field,
including `prev`, the previous receipt's hash. The chain is verified in full
before every append, under an exclusive lock.
"""

import fcntl
import hashlib
import json
import os

LABEL = "boundary revalidation receipt, not admission"
HIDDEN_SUITE = "not applicable: Z2b not yet built"
GENESIS = "0" * 64
FILE = "receipts.jsonl"

BOUND_FIELDS = (
    "candidate_sha", "base_sha", "assurance_revision", "policy_digest",
    "image_digest", "toolchain_lock_digest", "brief_digest", "hidden_suite_digest",
)


class ChainBroken(Exception):
    pass


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def record_hash(record):
    body = {key: value for key, value in record.items() if key != "hash"}
    return hashlib.sha256(canonical(body)).hexdigest()


def verify_lines(lines):
    """Return the last hash, or raise ChainBroken."""
    prev = GENESIS
    for seq, line in enumerate(lines):
        try:
            record = json.loads(line)
        except ValueError as error:
            raise ChainBroken(f"receipt {seq}: not JSON") from error
        if record.get("seq") != seq or record.get("prev") != prev:
            raise ChainBroken(f"receipt {seq}: sequence or link broken")
        if record.get("hash") != record_hash(record):
            raise ChainBroken(f"receipt {seq}: hash mismatch")
        if record.get("label") != LABEL:
            raise ChainBroken(f"receipt {seq}: wrong label")
        prev = record["hash"]
    return prev


def _read_lines(handle):
    handle.seek(0)
    data = handle.read()
    if data and not data.endswith(b"\n"):
        raise ChainBroken("evidence file ends with a partial line")
    return [line for line in data.decode("utf-8").split("\n") if line]


def append(store_dir, body):
    missing = [key for key in BOUND_FIELDS if key not in body]
    if missing:
        raise ValueError(f"receipt is missing bound fields {missing}")
    os.makedirs(store_dir, mode=0o700, exist_ok=True)
    path = os.path.join(store_dir, FILE)
    flags = os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW | os.O_CLOEXEC
    fd = os.open(path, flags, 0o600)
    with os.fdopen(fd, "r+b") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        lines = _read_lines(handle)
        prev = verify_lines(lines)
        record = dict(body, seq=len(lines), prev=prev, label=LABEL)
        record["hash"] = record_hash(record)
        handle.write(canonical(record) + b"\n")
        handle.flush()
        os.fsync(handle.fileno())
    return record


def verify_chain(store_dir):
    path = os.path.join(store_dir, FILE)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, "rb") as handle:
        fcntl.flock(handle, fcntl.LOCK_SH)
        lines = _read_lines(handle)
        verify_lines(lines)
    return len(lines)
