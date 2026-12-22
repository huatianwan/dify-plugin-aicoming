from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from utils.client import download_binary_url, generate_image, normalize_base_url, resolve_model


class GenerateImageTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        api_key = str(self.runtime.credentials["api_key"]).strip()
        base_url = normalize_base_url(self.runtime.credentials.get("base_url"))

        model = resolve_model(tool_parameters.get("model"), tool_parameters.get("custom_model"), "doubao-seedream-5-0-lite")
        prompt = str(tool_parameters.get("prompt") or "").strip()
        if not prompt:
            raise ValueError("Parameter 'prompt' is required.")

        payload: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "size": str(tool_parameters.get("size") or "1024x1024"),
        }
        resp = generate_image(base_url, api_key, payload)
        items = resp.get("data") or []
        image_url = ""
        if items and isinstance(items[0], dict):
            image_url = str(items[0].get("url") or "")

        yield self.create_json_message({"model": model, "image_url": image_url, "raw": resp})

        if tool_parameters.get("download_image", True) and image_url:
            blob, mime = download_binary_url(image_url)
            ext = "jpg" if "jpeg" in mime else "png"
            yield self.create_blob_message(
                blob=blob,
                meta={"mime_type": mime, "filename": f"aicoming-image.{ext}"},
            )
        elif image_url:
            yield self.create_text_message(image_url)
