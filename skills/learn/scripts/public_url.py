"""Reject obviously private targets before sharing a URL with a web extractor."""

import ipaddress
import re
import socket
import sys
from urllib.parse import parse_qsl, urlsplit


def shareable(url: str) -> bool:
    if any(c.isspace() or ord(c) < 32 or c == "\\" for c in url):
        return False
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").rstrip(".")
        if (parts.scheme not in ("http", "https") or not host or "%" in host
                or parts.username is not None or parts.fragment or parts.port == 0):
            return False
        for name, _ in parse_qsl(parts.query, keep_blank_values=True):
            key = re.sub("[^a-z0-9]", "", name.lower())
            if key.endswith(("token", "key", "signature", "sig", "password", "secret",
                             "credential", "auth", "session", "sessionid", "code", "jwt")):
                return False
        try:
            addresses = [ipaddress.ip_address(host)]
        except ValueError:
            if "." not in host or host.endswith((".localhost", ".local", ".internal", ".lan", ".home.arpa")):
                return False
            addresses = [ipaddress.ip_address(item[4][0])
                         for item in socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)]
        return bool(addresses) and all(ip.is_global and not ip.is_multicast for ip in addresses)
    except (ValueError, OSError):
        return False


if __name__ == "__main__":
    sys.exit(0 if len(sys.argv) == 2 and shareable(sys.argv[1]) else 1)
