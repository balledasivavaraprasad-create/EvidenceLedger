import pytest
from fastapi import HTTPException

from app.api.v1.auth import _enforce_staging_allowlist
from app.core.config import Settings
from app.core.email import send_transactional_email
from app.retrieval.pinecone_adapter import resolve_server_namespace
from app.security.scanner import MalwareScannerService


def test_staging_allowlist_enforces_server_side_restriction() -> None:
    s = Settings(staging_allowed_emails=["tester@example.edu"])
    _enforce_staging_allowlist("Tester@Example.edu", s)
    with pytest.raises(HTTPException) as exc:
        _enforce_staging_allowlist("uninvited@example.com", s)
    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_https_resend_email_delivery_succeeds_without_smtp(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _FakeResp:
        def raise_for_status(self) -> None:
            return None

    class _FakeClient:
        def __init__(self, *args: object, **kwargs: object) -> None:
            pass

        async def __aenter__(self) -> "_FakeClient":
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

        async def post(self, url: str, **kwargs: object) -> _FakeResp:
            assert url == "https://api.resend.com/emails"
            return _FakeResp()

    monkeypatch.setattr("app.core.email.httpx.AsyncClient", _FakeClient)
    res = await send_transactional_email(
        settings=Settings(
            _env_file=None,
            resend_api_key="synthetic-resend-key",
            resend_from_email="mail@example.org",
        ),
        to_email="tester@example.edu",
        subject="Verify",
        text_body="Code",
        html_body="<p>Code</p>",
    )
    assert res.sent is True
    assert res.status == "sent"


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
