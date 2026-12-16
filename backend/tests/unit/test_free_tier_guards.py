import pytest

from app.core.config import Settings
from app.security.scanner import MalwareScannerService


@pytest.mark.asyncio
async def test_require_clamav_for_uploads_fails_closed_when_clamav_disabled() -> None:
    scanner = MalwareScannerService(
        Settings(enable_clamav=False, require_clamav_for_uploads=True)
    )
    res = await scanner.scan_bytes(b"%PDF-1.4\n%safe bytes\n", declared_kind="pdf")
    assert res.clean is False
    assert res.decision.blocked is True
    assert res.decision.reason_code == "CLAMAV_UNAVAILABLE_FAIL_CLOSED"
