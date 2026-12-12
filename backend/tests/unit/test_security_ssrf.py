from pathlib import Path

import pytest

from app.core.security import SsrfBlockedError, safe_storage_path, validate_outbound_url


@pytest.mark.asyncio
async def test_validate_outbound_url_blocks_loopback_private_and_metadata_ips() -> None:
    async def resolver_loopback(_host: str, _port: int) -> list[str]:
        return ["127.0.0.1"]

    with pytest.raises(SsrfBlockedError):
        await validate_outbound_url("https://localhost/secret.pdf", resolver=resolver_loopback)

    async def resolver_metadata(_host: str, _port: int) -> list[str]:
        return ["169.254.169.254"]

    with pytest.raises(SsrfBlockedError):
        await validate_outbound_url(
            "https://metadata.internal/latest", resolver=resolver_metadata
        )

    async def resolver_private(_host: str, _port: int) -> list[str]:
        return ["10.0.0.12"]

    with pytest.raises(SsrfBlockedError):
        await validate_outbound_url("https://internal.corp/doc.pdf", resolver=resolver_private)

    with pytest.raises(SsrfBlockedError):
        await validate_outbound_url("http://arxiv.org/pdf/2401.00001.pdf")


@pytest.mark.asyncio
async def test_validate_outbound_url_allows_public_https() -> None:
    async def resolver_public(_host: str, _port: int) -> list[str]:
        return ["128.84.21.199"]

    result = await validate_outbound_url(
        "https://arxiv.org/pdf/2401.00001.pdf", resolver=resolver_public
    )
    assert result == "https://arxiv.org/pdf/2401.00001.pdf"


def test_safe_storage_path_blocks_traversal(tmp_path: Path) -> None:
    path = safe_storage_path(tmp_path, "a" * 64, ".pdf")
    assert path.parent == tmp_path.resolve()

    with pytest.raises(ValueError):
        safe_storage_path(tmp_path, "../escape", ".pdf")
