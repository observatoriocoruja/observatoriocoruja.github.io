"""Offline prototype of bounded URL triage and evidence extraction.
No remote transport is implemented. No sockets, DNS, browser, credentials or AI.
The network policy validators are prerequisites, not proof of egress enforcement.
"""
import hashlib
import ipaddress
import re
from urllib.parse import urlsplit, urlunsplit

PILOT = {"observatoriocoruja.github.io": {"/"}}
FIXTURE = b"PUBLIC SYNTHETIC FIXTURE\nDocumento de teste: acesso e extra\xc3\xa7\xc3\xa3o.\n"
MAX_BYTES = 1024 * 1024

def triage(raw):
    if not isinstance(raw, str) or not raw or len(raw) > 500 or raw != raw.strip() or re.search(r"[\x00-\x20\x7f\\]", raw):
        return {"valid": False, "state": "REJECTED", "reason": "invalid_input"}
    try:
        u = urlsplit(raw)
        if u.scheme.lower() != "https" or not u.netloc or not u.hostname or any(c in u.netloc for c in "@:%") or "?" in raw or "#" in raw:
            raise ValueError()
        host = u.hostname.lower()
        if not re.fullmatch(r"[a-z0-9.-]+", host) or "." not in host or host.endswith(".") or any(not x or len(x) > 63 or x.startswith("-") or x.endswith("-") for x in host.split(".")):
            raise ValueError()
        if re.search(r"(^|\.)(localhost|local|internal|test|invalid)$", host):
            raise ValueError()
        try:
            ipaddress.ip_address(host)
        except ValueError:
            pass
        else:
            raise ValueError()
        path = u.path or "/"
        return {"valid": True, "state": "OFFLINE_PILOT_CANDIDATE" if path in PILOT.get(host, set()) else "MANUAL_TRIAGE", "url": urlunsplit(("https", host, path, "", "")), "external_request": False, "http": "NOT_TESTED", "conclusion": "NOT_DETERMINED"}
    except (ValueError, UnicodeError):
        return {"valid": False, "state": "REJECTED", "reason": "unsafe_or_unsupported_url"}

def check_resolved_addresses(addresses):
    """Return false for empty/non-global/mixed DNS answers. Not a resolver."""
    if not addresses:
        return False
    try:
        parsed = [ipaddress.ip_address(a) for a in addresses]
        return all(a.is_global and not a.is_multicast and not a.is_reserved and not a.is_loopback and not a.is_link_local and not a.is_unspecified and not (isinstance(a, ipaddress.IPv6Address) and a.ipv4_mapped is not None) for a in parsed)
    except ValueError:
        return False

def check_redirect(destination):
    """Only known URLs, no network. Future transport must revalidate and pin DNS."""
    return triage(destination).get("state") == "OFFLINE_PILOT_CANDIDATE"

def example_report(payload=FIXTURE, mime="text/plain", simulated_status=200):
    """Classify supplied synthetic bytes. Never claim a remote transaction."""
    base = {"schema":"coruja.fixture.v1", "synthetic":True, "external_request":False, "simulated_status":simulated_status, "http_real":"NOT_TESTED", "conclusion":"NOT_DETERMINED"}
    if simulated_status != 200:
        return base | {"state":"FIXTURE_HTTP_ERROR", "extraction":"NOT_RUN"}
    if len(payload) > MAX_BYTES:
        return base | {"state":"FIXTURE_LIMIT", "extraction":"NOT_RUN"}
    if mime != "text/plain":
        return base | {"state":"FIXTURE_UNSUPPORTED_MIME","extraction":"NOT_RUN"}
    text = payload.decode("utf-8", errors="replace")
    return base | {"state":"FIXTURE_EXTRACTED" if text.strip() else "FIXTURE_EMPTY", "byte_count":len(payload), "sha256":hashlib.sha256(payload).hexdigest(), "text":text}
