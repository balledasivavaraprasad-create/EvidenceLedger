import asyncio
import hashlib
import re
import socket
import struct
import time
from typing import Literal

from app.core.config import Settings
from app.models.common import StrictModel
from app.security.policy import SecurityPolicyDecision

# Standard EICAR antivirus test string (safe non-malicious fixture)
EICAR_TEST_SIGNATURE = b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
_PDF_ACTIVE_CONTENT_RE = re.compile(
    rb"/(?:JavaScript|JS|Launch|EmbeddedFile|OpenAction|AA)\b", re.IGNORECASE
)
_XML_XXE_RE = re.compile(rb"<!(?:DOCTYPE|ENTITY)\b", re.IGNORECASE)


class MalwareScanResult(StrictModel):
    """Structured result of file signature, active-content, and ClamAV malware scanning."""

    clean: bool
    scanner: Literal["clamav_daemon", "builtin_signature"]
    threat_name: str | None = None
    file_sha256: str
    detected_mime: str
    latency_ms: float = 0.0
    decision: SecurityPolicyDecision


class MalwareScannerService:
    """Configurable persistent ClamAV (`clamd`) + deterministic active-content/EICAR scanner."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._cache: dict[str, MalwareScanResult] = {}

    @staticmethod
    def validate_file_signature(raw_bytes: bytes, declared_kind: str) -> str:
        """Verify magic bytes match PDF or XML/HTML; reject unexpected binary/archive bombs."""
        head = raw_bytes[:512].lstrip()
        if head.startswith(b"%PDF-"):
            return "application/pdf"
        if (
            head.startswith(b"<?xml")
            or head.startswith(b"<article")
            or head.startswith(b"<collection")
        ):
            return "application/xml"
        if head.startswith(b"<!DOCTYPE html") or head.startswith(b"<html"):
            return "text/html"
        if head.startswith(b"PK\x03\x04") or head.startswith(b"\x1f\x8b"):
            raise ValueError(
                "Compressed archive payloads are rejected to prevent decompression bombs"
            )
        if declared_kind == "pdf":
            raise ValueError("Declared PDF lacks valid %PDF- magic header")
        raise ValueError("Unsupported or unrecognized scientific document signature")

    def _scan_clamd_sync(self, raw_bytes: bytes) -> tuple[bool, str | None]:
        """Stream bytes via ClamAV INSTREAM protocol to a persistent `clamd` TCP socket."""
        host = getattr(self._settings, "clamav_host", "127.0.0.1")
        port = getattr(self._settings, "clamav_port", 3310)
        timeout = getattr(self._settings, "clamav_timeout_sec", 5.0)
        with socket.create_connection((host, port), timeout=timeout) as sock:
            sock.settimeout(timeout)
            sock.sendall(b"zINSTREAM\0")
            chunk_size = 8192
            for i in range(0, len(raw_bytes), chunk_size):
                chunk = raw_bytes[i : i + chunk_size]
                sock.sendall(struct.pack("!I", len(chunk)) + chunk)
            sock.sendall(struct.pack("!I", 0))
            reply = sock.recv(4096).decode("utf-8", errors="replace").strip("\0\r\n ")
        if reply.endswith("OK"):
            return True, None
        if "FOUND" in reply:
            return False, reply.split(":", 1)[-1].replace("FOUND", "").strip()
        raise RuntimeError(f"Unexpected clamd response: {reply}")

    async def ping_clamd(self) -> dict[str, object]:
        """Verify persistent ClamAV `clamd` health and signature readiness via zPING."""
        host = getattr(self._settings, "clamav_host", "127.0.0.1")
        port = getattr(self._settings, "clamav_port", 3310)
        timeout = getattr(self._settings, "clamav_timeout_sec", 5.0)
        try:
            def _ping() -> str:
                with socket.create_connection((host, port), timeout=timeout) as sock:
                    sock.settimeout(timeout)
                    sock.sendall(b"zPING\0")
                    return sock.recv(64).decode("utf-8", errors="replace").strip("\0\r\n ")

            pong = await asyncio.to_thread(_ping)
            return {"reachable": pong == "PONG", "response": pong, "host": host, "port": port}
        except Exception as exc:
            return {"reachable": False, "error": type(exc).__name__, "host": host, "port": port}

    async def scan_bytes(
        self,
        raw_bytes: bytes,
        *,
        declared_kind: str,
        max_bytes: int = 25 * 1024 * 1024,
    ) -> MalwareScanResult:
        """Validate file signature, active content, EICAR, and optional persistent ClamAV."""
        t0 = time.perf_counter()
        sha = hashlib.sha256(raw_bytes).hexdigest()
        cache_key = f"{sha}:{declared_kind}:{getattr(self._settings, 'enable_clamav', False)}"
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        if len(raw_bytes) > max_bytes:
            raise ValueError(f"Artifact exceeds maximum scan size ({len(raw_bytes)} > {max_bytes})")

        # 1. EICAR & active-content checks first (fail closed)
        if EICAR_TEST_SIGNATURE in raw_bytes:
            res = MalwareScanResult(
                clean=False,
                scanner="builtin_signature",
                threat_name="EICAR-Test-Signature",
                file_sha256=sha,
                detected_mime="application/octet-stream",
                latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                decision=SecurityPolicyDecision(
                    policy_id="scanner.malware.eicar",
                    stage="ingestion",
                    action="quarantine",
                    reason_code="MALWARE_SIGNATURE_DETECTED",
                    risk_level="critical",
                    audit_metadata={"threat": "EICAR-Test-Signature", "sha256": sha[:16]},
                ),
            )
            return res

        detected_mime = self.validate_file_signature(raw_bytes, declared_kind)

        if detected_mime == "application/pdf" and _PDF_ACTIVE_CONTENT_RE.search(raw_bytes):
            return MalwareScanResult(
                clean=False,
                scanner="builtin_signature",
                threat_name="PDF-Active-Content",
                file_sha256=sha,
                detected_mime=detected_mime,
                latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                decision=SecurityPolicyDecision(
                    policy_id="scanner.pdf.active_content",
                    stage="ingestion",
                    action="quarantine",
                    reason_code="PDF_ACTIVE_SCRIPT_BLOCKED",
                    risk_level="high",
                    audit_metadata={"sha256": sha[:16]},
                ),
            )

        if detected_mime == "application/xml" and _XML_XXE_RE.search(raw_bytes[:8192]):
            return MalwareScanResult(
                clean=False,
                scanner="builtin_signature",
                threat_name="XML-DOCTYPE-ENTITY",
                file_sha256=sha,
                detected_mime=detected_mime,
                latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                decision=SecurityPolicyDecision(
                    policy_id="scanner.xml.xxe",
                    stage="ingestion",
                    action="quarantine",
                    reason_code="XML_EXTERNAL_ENTITY_BLOCKED",
                    risk_level="high",
                    audit_metadata={"sha256": sha[:16]},
                ),
            )

        scanner_used: Literal["clamav_daemon", "builtin_signature"] = "builtin_signature"
        if getattr(self._settings, "enable_clamav", False):
            # Fail closed if ClamAV is explicitly enabled but unreachable
            clean, threat = await asyncio.to_thread(self._scan_clamd_sync, raw_bytes)
            scanner_used = "clamav_daemon"
            if not clean:
                return MalwareScanResult(
                    clean=False,
                    scanner=scanner_used,
                    threat_name=threat or "ClamAV-Threat",
                    file_sha256=sha,
                    detected_mime=detected_mime,
                    latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                    decision=SecurityPolicyDecision(
                        policy_id="scanner.clamav.threat",
                        stage="ingestion",
                        action="quarantine",
                        reason_code="CLAMAV_THREAT_DETECTED",
                        risk_level="critical",
                        audit_metadata={"threat": threat, "sha256": sha[:16]},
                    ),
                )
        elif getattr(self._settings, "require_clamav_for_uploads", False):
            return MalwareScanResult(
                clean=False,
                scanner="builtin_signature",
                threat_name="ClamAV-Unavailable-FailClosed",
                file_sha256=sha,
                detected_mime=detected_mime,
                latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                decision=SecurityPolicyDecision(
                    policy_id="scanner.clamav.required",
                    stage="ingestion",
                    action="block",
                    reason_code="CLAMAV_UNAVAILABLE_FAIL_CLOSED",
                    risk_level="high",
                    audit_metadata={"sha256": sha[:16]},
                ),
            )

        res = MalwareScanResult(
            clean=True,
            scanner=scanner_used,
            file_sha256=sha,
            detected_mime=detected_mime,
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            decision=SecurityPolicyDecision(
                policy_id="scanner.ingestion.clean",
                stage="ingestion",
                action="allow",
                reason_code="ARTIFACT_SCAN_CLEAN",
                risk_level="low",
                audit_metadata={"mime": detected_mime, "sha256": sha[:16]},
            ),
        )
        self._cache[cache_key] = res
        return res
