import errno, os, pwd, shutil, socket, subprocess, sys, tempfile
want = sys.argv[1] if len(sys.argv) > 1 else "tester"
res = []
def check(name, ok, seen):
    res.append(ok)
    print(("PASS " if ok else "FAIL ") + name + " " + str(seen))
def conn(fam, addr):
    s = socket.socket(fam, socket.SOCK_STREAM)
    s.settimeout(3)
    try:
        return s.connect_ex(addr)
    finally:
        s.close()
def denied(name, fn):
    try:
        fn()
        check(name, False, "allowed")
    except PermissionError as e:
        check(name, True, e.errno)
    except OSError as e:
        check(name, False, e.errno)
r = conn(socket.AF_INET, ("1.1.1.1", 53))
check("tcp4_unreachable", r == errno.ENETUNREACH, r)
r = conn(socket.AF_INET6, ("2606:4700:4700::1111", 53, 0, 0))
check("tcp6_unreachable", r == errno.ENETUNREACH, r)
try:
    socket.getaddrinfo("example.com", 53)
    check("dns_fails", False, "resolved")
except socket.gaierror as e:
    check("dns_fails", True, e.errno)
denied("root_dir_denied", lambda: os.listdir("/root"))
denied("shadow_denied", lambda: open("/etc/shadow").close())
p = subprocess.run(["sudo", "-n", "true"], capture_output=True)
check("sudo_denied", p.returncode != 0, p.returncode)
me = pwd.getpwuid(os.getuid()).pw_name
check("user_is_" + want, me == want, me)
a = [k for k in ("SSH_AUTH_SOCK", "GPG_AGENT_INFO") if k in os.environ]
check("no_agent_env", not a, a)
d = tempfile.mkdtemp()
f = os.path.join(d, "w")
with open(f, "w") as h:
    h.write("ok")
with open(f) as h:
    check("scratch_writable", h.read() == "ok", d)
shutil.rmtree(d)
n = sum(res)
print("RESULT " + ("ok" if all(res) else "problems") + " %d/%d" % (n, len(res)))
sys.exit(0 if all(res) else 1)
