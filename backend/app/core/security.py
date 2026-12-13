import asyncio
import ipaddress
import re
import socket
from collections.abc import Awaitable, Callable
from pathlib import Path
from urllib.parse import urlparse

ResolverFn = Callable[[str, int], Awaitable[list[str]]]

_SAFE_HEX_OR_ID_RE = re.compile(r"^[a-f0-9]{64}$")
_SAFE_EXT_RE = re.compile(r"^\.[a-z0-9]{2,8}$")


class SsrfBlockedError(Exception):
    """Raised when an outbound URL resolves to a disallowed network or scheme."""


class ArtifactTooLargeError(Exception):
    """Raised when a remote artifact exceeds configured byte size limits."""


async def default_dns_resolver(host: str, port: int) -> list[str]:
    """Resolve host DNS records into IP address strings using the running event loop."""
    loop = asyncio.get_running_loop()
    infos = await loop.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    return [str(info[4][0]) for info in infos if len(info[4]) > 0]


def _is_disallowed_ip(raw_ip: str) -> bool:
    try:
        addr = ipaddress.ip_address(raw_ip)
    except ValueError:
        return True
    return (
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_multicast
        or addr.is_reserved
        or addr.is_unspecified
    )


async def validate_outbound_url(
    url: str,
    *,
    resolver: ResolverFn | None = None,
) -> str:
    """Validate an HTTPS URL and reject private, loopback, or metadata IP targets."""
    parsed = urlparse(url.strip())
    if parsed.scheme.lower() != "https":
        raise SsrfBlockedError("Only HTTPS URLs are permitted for outbound artifact acquisition")
    if parsed.username or parsed.password:
        raise SsrfBlockedError("Embedded URL credentials are not permitted")
    host = parsed.hostname
    if not host:
        raise SsrfBlockedError("Outbound URL missing valid hostname")

    # Reject literal disallowed IPs without even querying DNS
    try:
        ipaddress.ip_address(host)
    except ValueError:
        resolve_fn = resolver or default_dns_resolver
        try:
            ips = await resolve_fn(host, parsed.port or 443)
        except OSError as exc:
            raise SsrfBlockedError(f"Unable to resolve host: {host}") from exc
        if not ips or any(_is_disallowed_ip(ip) for ip in ips):
            raise SsrfBlockedError(f"Host resolved to disallowed IP range: {host}") from None
    else:
        if _is_disallowed_ip(host):
            raise SsrfBlockedError(f"Disallowed literal IP address: {host}")

    return url.strip()


def safe_storage_path(base_dir: Path, sha256_hex: str, ext: str) -> Path:
    """Construct a traversal-safe file path anchored cleanly under `base_dir`."""
    if not _SAFE_HEX_OR_ID_RE.match(sha256_hex):
        raise ValueError("Artifact identifier must be a lowercase 64-char SHA-256 hex digest")
    cleaned_ext = ext.lower()
    if not _SAFE_EXT_RE.match(cleaned_ext):
        raise ValueError("Unsupported artifact extension")

    resolved_base = base_dir.resolve()
    candidate = (resolved_base / f"{sha256_hex}{cleaned_ext}").resolve()
    if not candidate.is_relative_to(resolved_base):
        raise ValueError("Path escapes configured artifact storage directory")
    return candidate
