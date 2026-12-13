from urllib.parse import quote

import httpx

from app.core.config import Settings
from app.models.paper import OpenAccessInfo, normalize_doi


class UnpaywallClient:
    """Async Unpaywall `/v2/{doi}` resolver (never calls broken `/v2/search`)."""

    BASE_URL = "https://api.unpaywall.org/v2"

    def __init__(self, http: httpx.AsyncClient, settings: Settings) -> None:
        self._http = http
        self._email = settings.unpaywall_email

    async def lookup_oa(self, doi: str) -> OpenAccessInfo | None:
        """Resolve OA PDF URL and license when a real contact email is configured."""
        normalized = normalize_doi(doi)
        if not normalized or not self._email:
            return None

        url = f"{self.BASE_URL}/{quote(normalized, safe='/')}"
        response = await self._http.get(url, params={"email": self._email})
        if response.status_code in {404, 422}:
            return None
        if response.status_code >= 500:
            return None
        response.raise_for_status()

        data = response.json()
        best = data.get("best_oa_location") or {}
        oa_url = best.get("url_for_pdf") or best.get("url")
        return OpenAccessInfo(
            is_oa=bool(data.get("is_oa", False)),
            oa_url=oa_url,
            license=best.get("license"),
        )
