"""The runner's own configuration: a JSON file owned by theseus-launcher.

JSON rather than TOML because the runner uses the host's /usr/bin/python3
(3.10 on Ubuntu 22.04), which has no tomllib, and a vendored parser would be
more unreviewed code on the trusted side.
"""

import json
import re
from dataclasses import dataclass
from pathlib import Path

from . import pathguard

URL = re.compile(r"^(?:https://[A-Za-z0-9.-]+/[A-Za-z0-9._/-]+|file:///[A-Za-z0-9._/-]+)$")
SHA1 = re.compile(r"^[0-9a-f]{40}$")
IMAGE_ID = re.compile(r"^[0-9a-f]{64}$")


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Config:
    repo_url: str            # trusted Theseus repository; candidate input never names it
    state_dir: Path          # mirror.git, runs/, evidence/
    assurance_git_dir: Path  # bare clone of theseus-assurance, installed by Z0
    assurance_revision: str  # the approved revision
    image_id: str            # approved gate image, by content ID
    max_tree_bytes: int
    max_tree_entries: int


FIELDS = {
    "repo_url", "state_dir", "assurance_git_dir", "assurance_revision",
    "image_id", "max_tree_bytes", "max_tree_entries",
}


def _int(data, key, low, high):
    value = data[key]
    if not isinstance(value, int) or isinstance(value, bool) or not low <= value <= high:
        raise ConfigError(f"{key} must be an integer in [{low}, {high}]")
    return value


def parse(data):
    if not isinstance(data, dict) or set(data) != FIELDS:
        raise ConfigError(f"configuration must have exactly the keys {sorted(FIELDS)}")
    if not isinstance(data["repo_url"], str) or not URL.match(data["repo_url"]):
        raise ConfigError("repo_url must be an https:// or file:/// URL")
    for key in ("state_dir", "assurance_git_dir"):
        if not isinstance(data[key], str) or not data[key].startswith("/"):
            raise ConfigError(f"{key} must be an absolute path")
    if not isinstance(data["assurance_revision"], str) or not SHA1.match(data["assurance_revision"]):
        raise ConfigError("assurance_revision must be a full commit ID")
    if not isinstance(data["image_id"], str) or not IMAGE_ID.match(data["image_id"]):
        raise ConfigError("image_id must be a 64-hex image ID")
    return Config(
        repo_url=data["repo_url"],
        state_dir=Path(data["state_dir"]),
        assurance_git_dir=Path(data["assurance_git_dir"]),
        assurance_revision=data["assurance_revision"],
        image_id=data["image_id"],
        max_tree_bytes=_int(data, "max_tree_bytes", 1, 4 << 30),
        max_tree_entries=_int(data, "max_tree_entries", 1, 1_000_000),
    )


def load(path):
    real = pathguard.require_trusted_file(path)
    with open(real, "rb") as handle:
        data = json.load(handle)
    cfg = parse(data)
    pathguard.require_trusted_dir(cfg.state_dir)
    pathguard.require_trusted_dir(cfg.assurance_git_dir)
    return cfg
