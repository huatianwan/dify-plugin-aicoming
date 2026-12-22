from typing import Any

import httpx
from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from utils.client import AicomingApiError, auth_headers, normalize_base_url


class AicomingProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        api_key = str(credentials.get("api_key") or "").strip()
        if not api_key:
            raise ToolProviderCredentialValidationError("AIComing API Key is required.")

        base_url = normalize_base_url(credentials.get("base_url"))
        try:
            with httpx.Client(timeout=15.0) as client:
                resp = client.get(
                    f"{base_url}/models",
                    headers=auth_headers(api_key, {"Accept": "application/json"}),
                )
        except httpx.HTTPError as exc:
            raise ToolProviderCredentialValidationError(
                f"Unable to reach AIComing API ({base_url}/models): {exc}"
            ) from exc

        if resp.status_code != 200:
            snippet = resp.text[:240]
            raise ToolProviderCredentialValidationError(
                f"AIComing API rejected credentials (HTTP {resp.status_code}): {snippet}"
            )

        try:
            data = resp.json()
        except ValueError as exc:
            raise ToolProviderCredentialValidationError(
                f"AIComing API returned invalid JSON from {base_url}/models"
            ) from exc

        if not isinstance(data, dict) or not isinstance(data.get("data"), list):
            raise AicomingApiError(
                f"Unexpected /models response shape from {base_url}/models"
            )
