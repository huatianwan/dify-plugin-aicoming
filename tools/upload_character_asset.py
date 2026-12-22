from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from utils.client import normalize_base_url, poll_asset_until_active, upload_asset_from_url


class UploadCharacterAssetTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        api_key = str(self.runtime.credentials["api_key"]).strip()
        base_url = normalize_base_url(self.runtime.credentials.get("base_url"))

        image_url = str(tool_parameters.get("image_url") or "").strip()
        if not image_url:
            raise ValueError("Parameter 'image_url' is required.")

        asset_name = str(tool_parameters.get("asset_name") or "").strip()
        data = upload_asset_from_url(base_url, api_key, image_url, asset_name=asset_name, asset_type="image")
        asset_id = str(data.get("id") or "")

        if tool_parameters.get("wait_for_active", True) and asset_id:
            if str(data.get("status") or "").lower() != "active":
                poll_interval = float(tool_parameters.get("poll_interval_seconds") or 3.0)
                max_wait = float(tool_parameters.get("max_wait_seconds") or 120.0)
                data = poll_asset_until_active(base_url, api_key, asset_id, poll_interval, max_wait)

        asset_url = str(data.get("asset_url") or "")
        yield self.create_json_message(
            {
                "id": asset_id,
                "asset_url": asset_url,
                "status": data.get("status"),
                "raw": data,
            }
        )
        if asset_url:
            yield self.create_text_message(asset_url)
