#!/usr/bin/python3
"""Seal check for the disposable verification VM (vm-procedure.md section 5).

Runs as root on the VM console, by Z0. Python 3.10 standard library only.
It is procedure code sealed into the parent disk, not the runner and not code
under test.

  seal_check.py baseline   print the canonical manifest, then its SHA-256
  seal_check.py check      print the SHA-256 and every failed exclusion

Both modes run every exclusion and exit 1 on any failure, so a manifest is
never produced for a state that fails an exclusion. Every producer must
succeed. An inspection error is a failure, never "absent". The manifest
holds only values expected to be identical on every fresh boot of the same
sealed parent. Stability is shown by two clean boots (procedure section 4.4).
"""
import errno
import hashlib
import json
import os
import re
import socket
import stat
import subprocess
import sys

ENV = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"}
CONF = "/etc/theseus-vm"
SCRIPTS = "/opt/theseus-vm"
USERS = ("tester", "theseus-launcher")
BANNED_MODULES = {
    "hv_sock", "hv_utils", "hv_balloon", "vsock", "vsock_loopback", "vmw_vsock_virtio_transport",
    "vmw_vsock_virtio_transport_common", "vmw_vsock_vmci_transport", "9p", "9pnet", "9pnet_virtio",
    "virtiofs", "cifs", "smbfs_common", "ksmbd", "nfs", "nfsv3", "nfsv4", "nfsd", "fscache",
}
BANNED_FSTYPES = {"9p", "virtiofs", "cifs", "smb3", "smbfs", "nfs", "nfs4", "drvfs", "vboxsf", "fuse.sshfs", "fuse.rclone"}
BANNED_PACKAGES_PREFIX = ("openssh-server", "linux-cloud-tools", "hyperv-daemons", "unattended-upgrades", "snapd", "cloud-init")
BANNED_UNITS = ("ssh.service", "sshd.service", "ssh.socket", "hv-kvp-daemon.service", "hv-vss-daemon.service",
                "hv-fcopy-daemon.service", "systemd-resolved.service", "systemd-timesyncd.service",
                "systemd-networkd.service", "unattended-upgrades.service", "snapd.service")
CREDENTIAL_PATHS = (".ssh", ".git-credentials", ".config/gh", ".docker", ".config/containers/auth.json", ".netrc",
                    ".aws", ".azure", ".config/gcloud", ".kube", ".codex", ".claude", ".gnupg", ".password-store",
                    ".local/share/keyrings")
# Assembled from parts so this file does not match its own scan.
TOKEN_RE = re.compile("|".join([
    "gh" + "[pousr]_[A-Za-z0-9]{20,}", "github" + "_pat_", "s" + "k-[A-Za-z0-9_-]{20,}", "AK" + "IA[0-9A-Z]{16}",
    "-----BEGIN [A-Z ]*PRIV" + "ATE KEY",
]).encode())
SOCKET_TABLES = ("tcp", "tcp6", "udp", "udp6", "udplite", "udplite6", "raw", "raw6")


class InspectionError(Exception):
    pass


def run(argv, user=None):
    """Run a producer; any non-zero status or launch failure is an InspectionError."""
    if user is not None:
        uid = int(read_passwd()[user]["uid"])
        argv = ["setpriv", f"--reuid={uid}", f"--regid={read_passwd()[user]['gid']}", "--init-groups", "--", *argv]
        env = dict(ENV, HOME=read_passwd()[user]["home"], XDG_RUNTIME_DIR=f"/run/user/{uid}")
    else:
        env = ENV
    try:
        p = subprocess.run(argv, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=120, check=False)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise InspectionError(f"{argv[0]}: {e}") from e
    if p.returncode != 0:
        raise InspectionError(f"{' '.join(argv)}: status {p.returncode}: {p.stderr.decode(errors='replace')[:400]}")
    return p.stdout.decode()


def read(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError as e:
        raise InspectionError(f"{path}: {e}") from e


def sha256(data):
    return hashlib.sha256(data).hexdigest()


_PASSWD = None


def read_passwd():
    global _PASSWD
    if _PASSWD is None:
        _PASSWD = {}
        for line in read("/etc/passwd").decode().splitlines():
            name, _, uid, gid, _, home, shell = line.split(":")
            _PASSWD[name] = {"uid": uid, "gid": gid, "home": home, "shell": shell}
    return _PASSWD


def environment_name():
    name = read(f"{CONF}/environment").decode().strip()
    if name not in ("base", "golden"):
        raise InspectionError(f"{CONF}/environment: unexpected {name!r}")
    return name


VOLATILE = (".local/share/containers",)  # Podman's own databases; images are recorded through Podman instead


def tree_listing(root, volatile=()):
    """Deterministic listing of a tree: type, mode, owner, size, content hash. Links are not followed.
    A volatile subtree is recorded as present or absent, never by content."""
    out = []
    if not os.path.lexists(root):
        return [f"{root} absent"]
    def raise_error(e):
        raise InspectionError(str(e))

    for dirpath, dirnames, filenames in os.walk(root, onerror=raise_error):
        dirnames.sort()
        for v in volatile:
            if os.path.join(root, v) == dirpath:
                out.append(f"{dirpath} volatile-present")
                dirnames[:] = []
                filenames = []
        for name in sorted(dirnames) + sorted(filenames):
            p = os.path.join(dirpath, name)
            st = os.lstat(p)
            kind = stat.S_IFMT(st.st_mode)
            line = f"{p} {oct(st.st_mode)} {st.st_uid}:{st.st_gid}"
            if kind == stat.S_IFREG:
                line += f" {st.st_size} {sha256(read(p))}"
            elif kind == stat.S_IFLNK:
                line += f" -> {os.readlink(p)}"
            elif kind != stat.S_IFDIR:
                line += " special"
            out.append(line)
    return out


def mounts():
    rows = []
    for line in read("/proc/self/mountinfo").decode().splitlines():
        left, right = line.split(" - ", 1)
        target = left.split()[4]
        fstype, source = right.split()[:2]
        rows.append((target, fstype, source))
    return sorted(rows)


def manifest():
    env = environment_name()
    passwd = read_passwd()
    sections = {}
    sections["environment"] = [env]
    sections["kernel"] = [os.uname().release, read("/proc/cmdline").decode().strip()]
    sections["installer"] = [read(f"{CONF}/installer.sha256").decode().strip()]
    sections["packages"] = sorted(run(["dpkg-query", "-W", "-f=${Package} ${Version} ${db:Status-Abbrev}\\n"]).splitlines())
    sections["units"] = sorted(run(["systemctl", "list-unit-files", "--no-legend", "--no-pager"]).splitlines())
    sections["users"] = sorted(":".join([n, v["uid"], v["gid"], v["home"], v["shell"]]) for n, v in passwd.items())
    sections["groups"] = sorted(read("/etc/group").decode().splitlines())
    files = ["/etc/passwd", "/etc/group", "/etc/shadow", "/etc/gshadow", "/etc/sudoers", "/etc/subuid", "/etc/subgid",
             "/etc/fstab", "/etc/hosts", "/etc/nsswitch.conf", "/etc/modprobe.d/theseus-seal.conf", "/etc/environment"]
    sections["files"] = [f"{p} {sha256(read(p))}" for p in files]
    for d in ("/etc/sudoers.d", "/etc/containers", "/etc/polkit-1", CONF, SCRIPTS, "/etc/systemd/system", "/etc/apt"):
        sections["tree " + d] = tree_listing(d)
    for name, v in sorted(passwd.items()):
        if v["home"].startswith(("/home/", "/root")) and os.path.isdir(v["home"]):
            sections["home " + name] = tree_listing(v["home"], VOLATILE)
    sections["mounts"] = [" ".join(r) for r in mounts()]
    sections["links"] = sorted(os.listdir("/sys/class/net"))
    images = {}
    for user in USERS:
        raw = run(["podman", "images", "--no-trunc", "--format", "json"], user=user)
        images[user] = sorted(f"{i['Id']} {','.join(sorted(i.get('Names') or []))} {i.get('Digest', '')}" for i in json.loads(raw or "[]"))
        sections["images " + user] = images[user]
    sections["wheelhouse"] = tree_listing("/opt/theseus/wheelhouse")
    text = "".join(f"# {k}\n" + "".join(f"{x}\n" for x in v) for k, v in sections.items())
    return text, images


def exclusions(images):
    """Return a list of failure strings. Each check distinguishes absence from inspection failure."""
    fail = []
    env = environment_name()
    passwd = read_passwd()
    if os.geteuid() != 0:
        fail.append("not running as root")
    state = subprocess.run(["systemctl", "is-system-running", "--wait"], env=ENV, capture_output=True, timeout=300)
    if state.stdout.decode().strip() != "running":
        failed = subprocess.run(["systemctl", "--failed", "--no-legend", "--plain"], env=ENV, capture_output=True)
        fail.append(f"system state {state.stdout.decode().strip()!r}; failed units: {failed.stdout.decode().strip()!r}")
    links = sorted(os.listdir("/sys/class/net"))
    if links != ["lo"]:
        fail.append(f"interfaces {links}")
    v4 = read("/proc/net/route").decode().splitlines()[1:]
    if v4:
        fail.append(f"IPv4 routes {v4}")
    v6 = [ln.split()[-1] for ln in read("/proc/net/ipv6_route").decode().splitlines()]
    if any(dev != "lo" for dev in v6):
        fail.append(f"IPv6 route on a device other than lo: {sorted(set(v6))}")
    for table in SOCKET_TABLES:
        rows = read(f"/proc/net/{table}").decode().splitlines()[1:]
        if rows:
            fail.append(f"/proc/net/{table} has {len(rows)} socket(s)")
    try:
        s = socket.socket(socket.AF_VSOCK, socket.SOCK_STREAM)
        s.close()
        fail.append("AF_VSOCK socket could be created")
    except OSError as e:
        if e.errno != errno.EAFNOSUPPORT:
            fail.append(f"AF_VSOCK probe: unexpected error {e!r}")
    for dev in ("/dev/vsock", "/dev/vhost-vsock", "/dev/vmbus/hv_kvp", "/dev/vmbus/hv_vss", "/dev/vmbus/hv_fcopy"):
        if os.path.lexists(dev):
            fail.append(f"{dev} present")
    loaded = {ln.split()[0] for ln in read("/proc/modules").decode().splitlines()}
    if loaded & BANNED_MODULES:
        fail.append(f"banned modules loaded: {sorted(loaded & BANNED_MODULES)}")
    builtin = {os.path.basename(ln).removesuffix(".ko").replace("-", "_")
               for ln in read(f"/lib/modules/{os.uname().release}/modules.builtin").decode().splitlines()}
    if builtin & BANNED_MODULES:
        fail.append(f"banned facilities built into the kernel: {sorted(builtin & BANNED_MODULES)}")
    shares = [r for r in mounts() if r[1] in BANNED_FSTYPES]
    if shares:
        fail.append(f"host-share filesystem mounted: {shares}")
    for pkg in run(["dpkg-query", "-W", "-f=${Package} ${db:Status-Abbrev}\\n"]).splitlines():
        name, status = pkg.split(" ", 1)
        if name.startswith(BANNED_PACKAGES_PREFIX) and status.startswith("i"):
            fail.append(f"banned package installed: {name}")
    for unit in BANNED_UNITS:
        p = subprocess.run(["systemctl", "is-active", unit], env=ENV, capture_output=True)
        if p.stdout.decode().strip() not in ("inactive", "unknown"):
            fail.append(f"unit {unit}: {p.stdout.decode().strip()!r}")
    homes = sorted({v["home"] for v in passwd.values() if os.path.isdir(v["home"])} | {"/root"})
    for home in homes:
        for rel in CREDENTIAL_PATHS:
            if os.path.lexists(os.path.join(home, rel)):
                fail.append(f"credential path {home}/{rel}")
        for rel in (".gitconfig", ".config/git/config"):
            p = os.path.join(home, rel)
            if os.path.lexists(p) and re.search(rb"(?im)^\s*\[credential|^\s*helper\s*=", read(p)):
                fail.append(f"git credential helper in {p}")
    if os.path.lexists("/etc/gitconfig") and re.search(rb"(?im)^\s*\[credential|^\s*helper\s*=", read("/etc/gitconfig")):
        fail.append("git credential helper in /etc/gitconfig")
    for auth in ("/etc/containers/auth.json", "/run/containers/0/auth.json"):
        if os.path.lexists(auth):
            fail.append(f"registry credentials {auth}")
    if os.path.isdir("/run/user"):
        for uid in os.listdir("/run/user"):
            if os.path.lexists(f"/run/user/{uid}/containers/auth.json"):
                fail.append(f"registry credentials /run/user/{uid}/containers/auth.json")
    for line in read("/proc/net/unix").decode().splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 8 and re.search(r"ssh|gpg-agent|S\.gpg|keyring|agent\.", parts[7]):
            fail.append(f"agent socket {parts[7]}")
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            environ = read(f"/proc/{pid}/environ")
        except InspectionError:
            continue  # the process exited during the scan
        if b"SSH_AUTH_SOCK=" in environ or b"GPG_AGENT_INFO=" in environ:
            fail.append(f"process {pid} carries an agent variable")
    for top in ("/etc", "/root", "/home", "/opt"):
        for dirpath, dirnames, filenames in os.walk(top):
            if dirpath.startswith(SCRIPTS):
                continue
            for name in filenames:
                p = os.path.join(dirpath, name)
                st = os.lstat(p)
                if stat.S_ISREG(st.st_mode) and st.st_size <= 1 << 20 and TOKEN_RE.search(read(p)):
                    fail.append(f"token-shaped string in {p}")
    groups = {ln.split(":")[0]: ln.split(":")[3].split(",") for ln in read("/etc/group").decode().splitlines()}
    sudoers = read("/etc/sudoers") + b"".join(read(os.path.join("/etc/sudoers.d", n)) for n in sorted(os.listdir("/etc/sudoers.d")))
    for user in USERS:
        if user not in passwd:
            fail.append(f"user {user} missing")
            continue
        for g in ("sudo", "admin", "wheel", "adm", "lxd", "docker", "kvm", "disk"):
            if user in groups.get(g, []):
                fail.append(f"{user} is in group {g}")
        if re.search(rb"(?m)^[^#]*\b" + re.escape(user.encode()) + rb"\b", sudoers):
            fail.append(f"sudoers mentions {user}")
        if not re.match(r"^[!*]", shadow_field(user)):
            fail.append(f"{user} password is not locked")
    if re.search(rb"(?m)^\s*(%users|ALL)\s+ALL", sudoers):
        fail.append("sudoers grants a broad rule")
    # golden: /etc/theseus-vm/expected-images holds "<user> <full image ID>" lines from the build record.
    # base: no images for any user.
    expected = {u: [] for u in USERS}
    if env == "golden":
        for line in read(f"{CONF}/expected-images").decode().splitlines():
            user, image_id = line.split()
            if user not in expected or not re.fullmatch(r"[0-9a-f]{64}", image_id):
                raise InspectionError(f"expected-images line {line!r}")
            expected[user].append(image_id)
        if not any(expected.values()):
            fail.append("golden: expected-images is empty")
    for user in USERS:
        ids = sorted(i.split()[0] for i in images[user])
        want = sorted(expected[user])
        if ids != want:
            fail.append(f"{env}: images for {user} {ids} differ from expected {want}")
    wheel = os.path.isdir("/opt/theseus/wheelhouse")
    if wheel != (env == "golden"):
        fail.append(f"{env}: wheelhouse {'present' if wheel else 'absent'}")
    return fail


def shadow_field(user):
    for line in read("/etc/shadow").decode().splitlines():
        if line.split(":")[0] == user:
            return line.split(":")[1]
    raise InspectionError(f"{user} not in /etc/shadow")


def evaluate():
    """Return (manifest_text, manifest_sha256, failures). Producer errors become failures."""
    try:
        text, images = manifest()
    except (InspectionError, ValueError, KeyError, json.JSONDecodeError) as e:
        return None, None, [f"manifest producer failed: {e}"]
    try:
        failures = exclusions(images)
    except (InspectionError, ValueError, KeyError, OSError) as e:
        failures = [f"exclusion check failed: {e}"]
    return text, sha256(text.encode()), failures


def main(argv):
    if len(argv) != 2 or argv[1] not in ("baseline", "check"):
        print("usage: seal_check.py baseline|check", file=sys.stderr)
        return 2
    text, digest, failures = evaluate()
    if argv[1] == "baseline" and text is not None and not failures:
        sys.stdout.write(text)
    for f in failures:
        print(f"SEAL FAIL: {f}")
    print(f"MANIFEST {digest}")
    print("SEAL OK" if not failures else f"SEAL FAILED ({len(failures)})")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
