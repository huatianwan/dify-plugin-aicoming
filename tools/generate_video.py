from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from utils.client import (
    download_video_content,
    normalize_base_url,
    parse_csv,
    poll_video_until_done,
    resolve_model,
    submit_video,
)


class GenerateVideoTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        api_key = str(self.runtime.credentials["api_key"]).strip()
        base_url = normalize_base_url(self.runtime.credentials.get("base_url"))

        model = resolve_model(tool_parameters.get("model"), tool_parameters.get("custom_model"), "seedance-2.5")
        prompt = str(tool_parameters.get("prompt") or "").strip()
        if not prompt:
            raise ValueError("Parameter 'prompt' is required.")

        payload: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "resolution": str(tool_parameters.get("resolution") or "720p"),
            "seconds": int(float(tool_parameters.get("seconds") or 5)),
            "aspect_ratio": str(tool_parameters.get("aspect_ratio") or "16:9"),
        }
        refs = parse_csv(tool_parameters.get("image_urls"))
        if refs:
            payload["image_urls"] = refs

        created = submit_video(base_url, api_key, payload)
        task_id = str(created.get("id") or "")
        result = created

        wait_for = tool_parameters.get("wait_for_completion", True)
        if wait_for and task_id:
            status_now = str(created.get("status") or "").lower()
            if status_now not in ("completed", "succeeded"):
                poll_interval = float(tool_parameters.get("poll_interval_seconds") or 4.0)
                max_wait = float(tool_parameters.get("max_wait_seconds") or 300.0)
                result = poll_video_until_done(base_url, api_key, task_id, poll_interval, max_wait)

        metadata = result.get("metadata") if isinstance(result.get("metadata"), dict) else {}
        video_url = metadata.get("video_url") or result.get("video_url") or ""

        out_json = {
            "id": task_id,
            "model": model,
            "status": result.get("status"),
            "video_url": video_url,
            "raw": result,
        }
        yield self.create_json_message(out_json)

        if wait_for and tool_parameters.get("download_mp4", True) and task_id:
            raw_bytes, mime = download_video_content(base_url, api_key, task_id)
            yield self.create_blob_message(
                blob=raw_bytes,
                meta={"mime_type": mime, "filename": f"{task_id}.mp4"},
            )
        elif video_url:
            yield self.create_text_message(str(video_url))
