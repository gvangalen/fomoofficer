"""Restricted webpush transport: approved origins, public DNS and pinned TLS sockets."""
import ipaddress
import socket
import ssl
from urllib.parse import urlsplit

import requests
from urllib3 import HTTPSConnectionPool
from urllib3.connection import HTTPSConnection
from urllib3.util import Timeout

# Exact service hosts only: never accept arbitrary provider-domain subdomains.
APPROVED_PUSH_HOSTS = frozenset({
    "fcm.googleapis.com", "updates.push.services.mozilla.com", "web.push.apple.com",
})


def validate_push_endpoint(endpoint: str):
    if (not isinstance(endpoint, str) or not 1 <= len(endpoint) <= 4096
            or not endpoint.isascii() or any(ord(c) <= 32 or ord(c) == 127 for c in endpoint)
            or "\\" in endpoint):
        raise ValueError("Invalid webpush endpoint")
    try:
        parsed = urlsplit(endpoint)
        if (parsed.scheme != "https" or parsed.hostname not in APPROVED_PUSH_HOSTS
                or parsed.port not in (None, 443) or parsed.username is not None
                or parsed.password is not None or parsed.fragment
                or not parsed.path.startswith("/") or parsed.path == "/"
                or parsed.netloc.lower() not in {parsed.hostname, parsed.hostname + ":443"}):
            raise ValueError("Unapproved webpush endpoint")
    except (ValueError, TypeError) as exc:
        raise ValueError("Unapproved webpush endpoint") from exc
    return parsed


_TRANSITION_NETWORKS = tuple(ipaddress.ip_network(cidr) for cidr in (
    "64:ff9b::/96", "64:ff9b:1::/48", "2001::/32", "2002::/16", "fec0::/10",
))


def public_push_addresses(host):
    addresses = []
    for family, socktype, proto, canonname, sockaddr in socket.getaddrinfo(
            host, 443, type=socket.SOCK_STREAM):
        address = ipaddress.ip_address(sockaddr[0])
        if (any(address in network for network in _TRANSITION_NETWORKS)
                or not address.is_global or address.is_multicast or address.is_reserved
                or (isinstance(address, ipaddress.IPv6Address)
                                      and address.ipv4_mapped is not None)):
            raise ValueError("Non-public webpush destination")
        addresses.append(str(address))
    if not addresses:
        raise ValueError("Unresolved webpush destination")
    return addresses


class RestrictedPushSession(requests.Session):
    """pywebpush POST hook. Ignore proxy environment and never follow redirects.

    Resolve once, reject the complete DNS result if any address is non-public,
    then connect to a numeric address. TLS SNI and certificate matching retain
    the approved original hostname; a second DNS lookup cannot rebind it.
    """
    def __init__(self):
        super().__init__()
        self.trust_env = False
        self._push_pools = []

    def post(self, url, data=None, headers=None, timeout=None, **kwargs):
        if kwargs:
            raise ValueError("Unsupported webpush transport options")
        parsed = validate_push_endpoint(url)
        address = public_push_addresses(parsed.hostname)[0]

        class PinnedHTTPSConnection(HTTPSConnection):
            def _new_conn(self):
                return socket.create_connection((address, 443), timeout=5)

        class PinnedPool(HTTPSConnectionPool):
            ConnectionCls = PinnedHTTPSConnection

        pool = PinnedPool(parsed.hostname, port=443, cert_reqs=ssl.CERT_REQUIRED,
                          ca_certs=requests.certs.where(), maxsize=1)
        self._push_pools.append(pool)
        response = pool.urlopen("POST", parsed.path + ("?" + parsed.query if parsed.query else ""),
                                body=data, headers=headers, redirect=False, retries=False, preload_content=False,
                                timeout=Timeout(connect=5, read=10))
        if 300 <= response.status < 400:
            response.close()
            raise ValueError("Webpush redirects are forbidden")
        prepared = requests.Request("POST", url, headers=headers).prepare()
        return requests.adapters.HTTPAdapter().build_response(prepared, response)

    def close(self):
        for pool in self._push_pools:
            pool.close()
        super().close()
