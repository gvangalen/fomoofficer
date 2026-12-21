"""Exact HTTPS origin for the synthetic passkey test only."""

from dataclasses import dataclass
import ipaddress
import re
from urllib.parse import urlsplit


_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
_PRODUCT_DOMAINS = ("fomoofficer.com", "tradamind.com")


@dataclass(frozen=True)
class IsolatedPasskeySite:
    origin: str
    rp_id: str

    @classmethod
    def from_origin(cls, origin: str) -> "IsolatedPasskeySite":
        try:
            target = urlsplit(origin)
            host, port = target.hostname, target.port
        except ValueError:
            raise ValueError("An exact, separate staging HTTPS origin is required") from None
        if (
            target.scheme != "https" or not host or "." not in host or len(host) > 253
            or not all(_LABEL.fullmatch(label) for label in host.split("."))
            or target.path or target.query or target.fragment or target.username or target.password
            or any(host == domain or host.endswith("." + domain) for domain in _PRODUCT_DOMAINS)
            or port == 0
            or origin != f"https://{host}{f':{port}' if port is not None and port != 443 else ''}"
        ):
            raise ValueError("An exact, separate staging HTTPS origin is required")
        try:
            ipaddress.ip_address(host)
        except ValueError:
            return cls(origin, host)
        raise ValueError("A staging DNS name is required for WebAuthn")
