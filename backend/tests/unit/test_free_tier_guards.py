import pytest

from app.core.config import Settings
from app.retrieval.pinecone_adapter import resolve_server_namespace
from app.security.scanner import MalwareScannerService


def test_pinecone_public_namespace_isolation() -> None:
    assert (
        resolve_server_namespace(is_public=True, public_namespace="public-corpus-free")
        == "public-corpus-free"
    )
    assert resolve_server_namespace(is_public=False, owner_user_id="u-123") == "user-u-123"


@pytest.mark.asyncio
async def test_require_clamav_for_uploads_fails_closed_when_clamav_disabled() -> None:
    scanner = MalwareScannerService(
        Settings(enable_clamav=False, require_clamav_for_uploads=True)
    )
    res = await scanner.scan_bytes(b"%PDF-1.4\n%safe bytes\n", declared_kind="pdf")
    assert res.clean is False
    assert res.decision.blocked is True
    assert res.decision.reason_code == "CLAMAV_UNAVAILABLE_FAIL_CLOSED"
