"""Write a commit's tree as raw blob bytes, refusing unsafe trees (008 §2.3-2.4).

No `git archive`, no checkout: `.gitattributes` and filters have no effect.
Every check runs before anything is written. Writes never follow links on
the host. The result is verified against a manifest of (path, mode, blob ID),
recomputing each blob ID from the bytes on disk.
"""

import hashlib
import json
import os
import shutil
import stat
import subprocess
import unicodedata
from collections import deque
from dataclasses import dataclass

from . import gitenv

REGULAR = "100644"
EXECUTABLE = "100755"
SYMLINK = "120000"
GITLINK = "160000"
ALLOWED_MODES = {REGULAR, EXECUTABLE, SYMLINK}
MAX_LINK_TARGET = 4096
MAX_LINK_HOPS = 40
MAX_DEPTH = 64
MAX_PATH_BYTES = 4096
LISTING_BYTES_PER_ENTRY = 128 + MAX_PATH_BYTES  # bound on one ls-tree record


class TreeRefused(Exception):
    pass


class ManifestMismatch(Exception):
    pass


@dataclass(frozen=True)
class Entry:
    mode: str
    oid: str
    path: str
    size: int


@dataclass(frozen=True)
class Manifest:
    entries: tuple  # of Entry, sorted by path

    def as_json(self):
        rows = [{"path": e.path, "mode": e.mode, "blob": e.oid} for e in self.entries]
        return json.dumps({"entries": rows}, sort_keys=True, separators=(",", ":"))

    def digest(self):
        return hashlib.sha256(self.as_json().encode("utf-8")).hexdigest()

    def find(self, path):
        for entry in self.entries:
            if entry.path == path:
                return entry
        return None


def blob_id(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def caseless(text):
    """Canonical caseless form: NFD(casefold(NFD(text)))."""
    return unicodedata.normalize("NFD", unicodedata.normalize("NFD", text).casefold())


# ---- listing and checks (pure; nothing touches the filesystem) ----

def parse_ls_tree(raw, max_entries=None):
    """Parse `git ls-tree -r -z -l --full-tree` output, refusing past `max_entries`."""
    if raw and not raw.endswith(b"\0"):
        raise TreeRefused("truncated tree listing")
    entries = []
    for record in raw.split(b"\0")[:-1]:
        if max_entries is not None and len(entries) >= max_entries:
            raise TreeRefused(f"more than {max_entries} entries")
        meta, tab, path = record.partition(b"\t")
        parts = meta.split()
        if not tab or len(parts) != 4:
            raise TreeRefused(f"malformed tree entry {record!r}")
        mode, kind, oid, size = (part.decode("ascii") for part in parts)
        if mode == GITLINK or kind == "commit":
            raise TreeRefused(f"gitlink refused: {path!r}")
        if mode not in ALLOWED_MODES or kind != "blob":
            raise TreeRefused(f"mode {mode} {kind} refused: {path!r}")
        if len(oid) != 40 or not size.isdigit():
            raise TreeRefused(f"malformed tree entry {record!r}")
        entries.append(Entry(mode, oid, check_path(path), int(size)))
    return entries


def check_path(raw):
    if len(raw) > MAX_PATH_BYTES or raw.count(b"/") >= MAX_DEPTH:
        raise TreeRefused(f"path too long or too deep: {raw[:80]!r}")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise TreeRefused(f"path is not UTF-8: {raw!r}") from error
    for component in text.split("/"):
        if component in ("", ".", ".."):
            raise TreeRefused(f"unsafe path component in {text!r}")
        # Also catch spellings that some filesystems treat as `.git`.
        if caseless(component).rstrip(". ") == ".git":
            raise TreeRefused(f"`.git` component in {text!r}")
    return text


def check_collisions(paths):
    seen = {}
    files = set(paths)
    for path in paths:
        parts = path.split("/")
        for depth in range(1, len(parts) + 1):
            prefix = "/".join(parts[:depth])
            if depth < len(parts) and prefix in files:
                raise TreeRefused(f"{prefix!r} is both a file and a directory")
            other = seen.setdefault(caseless(prefix), prefix)
            if other != prefix:
                raise TreeRefused(f"case or normalisation collision: {other!r} and {prefix!r}")


def check_bounds(entries, max_bytes, max_entries):
    if len(entries) > max_entries:
        raise TreeRefused(f"{len(entries)} entries exceed the bound {max_entries}")
    total = sum(entry.size for entry in entries)
    if total > max_bytes:
        raise TreeRefused(f"{total} bytes exceed the bound {max_bytes}")


def check_link_target(path, target):
    if not target or b"\0" in target or len(target) > MAX_LINK_TARGET:
        raise TreeRefused(f"symlink {path!r} has an invalid target")
    try:
        text = target.decode("utf-8")
    except UnicodeDecodeError as error:
        raise TreeRefused(f"symlink {path!r} target is not UTF-8") from error
    if text.startswith("/"):
        raise TreeRefused(f"symlink {path!r} is absolute")
    return text


def check_symlinks(links):
    """Refuse any link that resolves outside the tree, following in-tree links.

    `links` maps link path -> target text. Resolution is lexical over the tree
    model: `..` above the root, at any point in a chain, is an escape.
    """
    for path in links:
        current = path.split("/")[:-1]
        pending = deque(links[path].split("/"))
        hops = 0
        while pending:
            component = pending.popleft()
            if component in ("", "."):
                continue
            if component == "..":
                if not current:
                    raise TreeRefused(f"symlink {path!r} resolves outside the tree")
                current.pop()
                continue
            candidate = "/".join(current + [component])
            if candidate in links:
                hops += 1
                if hops > MAX_LINK_HOPS:
                    raise TreeRefused(f"symlink {path!r} loops")
                pending = deque(links[candidate].split("/")) + pending
                continue
            current.append(component)


# ---- reading blobs ----

class BlobReader:
    """One `git cat-file --batch` process; each blob is checked by ID."""

    def __init__(self, git_dir):
        self.process = subprocess.Popen(
            gitenv.argv(git_dir, "cat-file", "--batch"),
            env=dict(gitenv.ENV), cwd="/", stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, close_fds=True,
        )

    def read(self, entry):
        self.process.stdin.write(entry.oid.encode("ascii") + b"\n")
        self.process.stdin.flush()
        header = self.process.stdout.readline().split()
        if len(header) != 3 or header[0] != entry.oid.encode() or header[1] != b"blob":
            raise TreeRefused(f"blob for {entry.path!r} unavailable")
        size = int(header[2])
        if size != entry.size:
            raise TreeRefused(f"blob for {entry.path!r} has an unexpected size")
        data = self.process.stdout.read(size)
        if len(data) != size or self.process.stdout.read(1) != b"\n":
            raise TreeRefused(f"blob for {entry.path!r} truncated")
        if blob_id(data) != entry.oid:
            raise TreeRefused(f"blob for {entry.path!r} does not match its ID")
        return data

    def close(self):
        self.process.stdin.close()
        self.process.wait(timeout=30)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        if self.process.poll() is None:
            self.process.kill()
            self.process.wait()


# ---- writing ----

def _open_parent(root_fd, parts):
    """Open (creating as needed) the directory `parts` below root, never following
    a link. Returns a new descriptor; at most two are open at any time."""
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    fd = os.dup(root_fd)
    try:
        for name in parts:
            try:
                os.mkdir(name, 0o755, dir_fd=fd)
            except FileExistsError:
                pass
            child = os.open(name, flags, dir_fd=fd)
            os.close(fd)
            fd = child
    except BaseException:
        os.close(fd)
        raise
    return fd


def _write_file(parent, name, mode, data):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
    fd = os.open(name, flags, mode, dir_fd=parent)
    try:
        os.fchmod(fd, mode)
        view = memoryview(data)
        while view:
            view = view[os.write(fd, view):]
    finally:
        os.close(fd)


def materialise(git_dir, tree_ish, dest, max_bytes, max_entries, allow_symlinks=True):
    """Write `tree_ish` from `git_dir` into the new directory `dest`.

    Every check runs before `dest` is created; on a refusal nothing is written.
    """
    listing = gitenv.run(git_dir, "ls-tree", "-r", "-z", "-l", "--full-tree", tree_ish,
                         limit=max_entries * LISTING_BYTES_PER_ENTRY)
    entries = sorted(parse_ls_tree(listing, max_entries), key=lambda e: e.path)
    check_bounds(entries, max_bytes, max_entries)
    check_collisions([entry.path for entry in entries])
    links = [entry for entry in entries if entry.mode == SYMLINK]
    if links and not allow_symlinks:
        raise TreeRefused(f"symlinks are not allowed here: {links[0].path!r}")
    with BlobReader(git_dir) as reader:
        targets = {}
        for entry in links:
            if entry.size > MAX_LINK_TARGET:
                raise TreeRefused(f"symlink {entry.path!r} target too long")
            targets[entry.path] = check_link_target(entry.path, reader.read(entry))
        check_symlinks(targets)

        os.mkdir(dest, 0o700)  # must not already exist
        root_fd = os.open(dest, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            for entry in entries:  # regular files first, links last: nothing is written through one
                if entry.mode == SYMLINK:
                    continue
                parts = entry.path.split("/")
                parent = _open_parent(root_fd, parts[:-1])
                try:
                    mode = 0o755 if entry.mode == EXECUTABLE else 0o644
                    _write_file(parent, parts[-1], mode, reader.read(entry))
                finally:
                    os.close(parent)
            for entry in links:
                parts = entry.path.split("/")
                parent = _open_parent(root_fd, parts[:-1])
                try:
                    os.symlink(targets[entry.path], parts[-1], dir_fd=parent)
                finally:
                    os.close(parent)
        finally:
            os.close(root_fd)
        reader.close()
    manifest = Manifest(tuple(entries))
    verify(dest, manifest)
    return manifest


# ---- verification ----

def scan(root):
    """Return ({path: (mode, blob ID)}, {directory paths}) without following links."""
    found = {}
    dirs = set()
    stack = [""]
    while stack:
        rel = stack.pop()
        full = os.path.join(root, rel) if rel else root
        with os.scandir(full) as listing:
            for item in listing:
                path = f"{rel}/{item.name}" if rel else item.name
                st = item.stat(follow_symlinks=False)
                if stat.S_ISDIR(st.st_mode):
                    dirs.add(path)
                    stack.append(path)
                elif stat.S_ISLNK(st.st_mode):
                    found[path] = (SYMLINK, blob_id(os.fsencode(os.readlink(item.path))))
                elif stat.S_ISREG(st.st_mode):
                    fd = os.open(item.path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
                    with os.fdopen(fd, "rb") as handle:
                        data = handle.read()
                    mode = EXECUTABLE if st.st_mode & stat.S_IXUSR else REGULAR
                    found[path] = (mode, blob_id(data))
                else:
                    found[path] = ("special", "")
    return found, dirs


def verify(root, manifest):
    found, dirs = scan(root)
    expected = {entry.path: (entry.mode, entry.oid) for entry in manifest.entries}
    expected_dirs = set()
    for path in expected:
        parts = path.split("/")
        for depth in range(1, len(parts)):
            expected_dirs.add("/".join(parts[:depth]))
    for path in sorted(set(found) | set(expected)):
        if found.get(path) != expected.get(path):
            raise ManifestMismatch(f"{path}: expected {expected.get(path)}, found {found.get(path)}")
    if dirs != expected_dirs:
        extra = sorted(dirs ^ expected_dirs)
        raise ManifestMismatch(f"directories differ: {extra[:5]}")


def walk_nofollow(root):
    """Yield (path, lstat) for everything below root, children before parents.
    Classification uses lstat only; links are never followed or descended."""
    with os.scandir(root) as listing:
        items = list(listing)
    for item in items:
        st = item.stat(follow_symlinks=False)
        if stat.S_ISDIR(st.st_mode):
            yield from walk_nofollow(item.path)
        yield item.path, st


def freeze(root):
    """Remove every write bit: files, then directories bottom-up, then root."""
    for path, st in walk_nofollow(root):
        if stat.S_ISREG(st.st_mode):
            os.chmod(path, 0o555 if st.st_mode & stat.S_IXUSR else 0o444)
        elif stat.S_ISDIR(st.st_mode):
            os.chmod(path, 0o555)
    os.chmod(root, 0o555)


def thaw_and_remove(root):
    """Remove a frozen tree created by this runner."""
    if not os.path.lexists(root):
        return
    _thaw(root)
    shutil.rmtree(root)


def _thaw(directory):
    os.chmod(directory, 0o700)
    with os.scandir(directory) as listing:
        items = list(listing)
    for item in items:
        if stat.S_ISDIR(item.stat(follow_symlinks=False).st_mode):
            _thaw(item.path)
