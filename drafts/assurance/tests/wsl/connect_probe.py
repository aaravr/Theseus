"""The one connection probe for W4, used unchanged on the workstation and in
the replica (where it must see a substitute succeed). Prints one JSON line
when run as a script:  python3 -I connect_probe.py unix <path> | tcp <host> <port>
"""

import errno
import json
import socket
import sys

TIMEOUT = 3


def _outcome(action):
    try:
        action()
        return {"connected": True}
    except TimeoutError:
        return {"connected": False, "errno": "TIMEOUT"}
    except OSError as error:
        return {"connected": False, "errno": errno.errorcode.get(error.errno, str(error.errno))}


def unix(path):
    def connect():
        with socket.socket(socket.AF_UNIX) as sock:
            sock.settimeout(TIMEOUT)
            sock.connect(path)
    return _outcome(connect)


def tcp(host, port):
    family = socket.AF_INET6 if ":" in host else socket.AF_INET

    def connect():
        with socket.socket(family) as sock:
            sock.settimeout(TIMEOUT)
            sock.connect((host, int(port)))
    return _outcome(connect)


def ipv6_loopback_configured():
    try:
        with open("/proc/net/if_inet6", encoding="ascii") as handle:
            return any(line.split()[0] == "0" * 31 + "1" for line in handle if line.strip())
    except FileNotFoundError:
        return False


# Route-specific denials. Anything else (a timeout, an unexpected errno) is
# not evidence of the control and fails the check.
UNIX_DENIALS = {"ENOENT", "EACCES", "ECONNREFUSED"}


def tcp_denials(host):
    if host == "::1" and not ipv6_loopback_configured():
        return {"EADDRNOTAVAIL", "ENETUNREACH", "EAFNOSUPPORT"}
    return {"ECONNREFUSED"}


if __name__ == "__main__":
    kind, *args = sys.argv[1:]
    print(json.dumps(unix(*args) if kind == "unix" else tcp(*args), sort_keys=True))
