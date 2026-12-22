from __future__ import annotations

import time
from typing import Any

import httpx

DEFAULT_BASE_URL = "https://api.gptcoming.cn/v1"


class AicomingApiError(RuntimeError):
    """Raised when the AIComing API returns an error or times out."""


def normalize_base_url(raw: str | None) -> str:
    return str(raw or DEFAULT_BASE_URL).strip().rstrip("/") or DEFAULT_BASE_URL


def auth_headers(api_key: str, extra: dict[str, str] | None = None) -> dict[str, str]:
    headers = {"Authorization": f"Bearer {api_key}"}
    if extra:
        headers.update(extra)
    return headers


def parse_json_or_raise(resp: httpx.Response, label: str) -> dict[str, Any]:
    text = resp.text
    parsed: Any = None
    try:
        parsed = resp.json() if text else {}
    except ValueError:
        parsed = None

    if resp.status_code >= 400:
        msg = text
        if isinstance(parsed, dict):
            err = parsed.get("error")
            if isinstance(err, dict) and err.get("message"):
                msg = str(err["message"])
            elif parsed.get("message"):
                msg = str(parsed["message"])
        raise AicomingApiError(f"{label} failed (HTTP {resp.status_code}): {msg[:400]}")

    if not isinstance(parsed, dict):
        raise AicomingApiError(f"{label} returned non-JSON response: {text[:200]}")

    return parsed


def resolve_model(selected: str | None, custom: str | None, fallback: str) -> str:
    custom_val = str(custom or "").strip()
    if custom_val:
        return custom_val
    sel_val = str(selected or "").strip()
    return sel_val or fallback


def parse_csv(raw: str | None) -> list[str]:
    if not raw:
        return []
    parts = str(raw).replace("\n", ",").split(",")
    return [p.strip() for p in parts if p.strip()]


def submit_video(
    base_url: str,
    api_key: str,
    payload: dict[str, Any],
    timeout_sec: float = 320.0,
) -> dict[str, Any]:
    with httpx.Client(timeout=timeout_sec) as client:
        resp = client.post(
            f"{base_url}/videos",
            headers=auth_headers(api_key, {"Content-Type": "application/json", "Accept": "application/json"}),
            json=payload,
        )
    return parse_json_or_raise(resp, "POST /videos")


def poll_video_until_done(
    base_url: str,
    api_key: str,
    task_id: str,
    poll_interval_sec: float = 4.0,
    max_wait_sec: float = 300.0,
) -> dict[str, Any]:
    deadline = time.monotonic() + max_wait_sec
    with httpx.Client(timeout=60.0) as client:
        while time.monotonic() < deadline:
            resp = client.get(
                f"{base_url}/videos/{task_id}",
                headers=auth_headers(api_key, {"Accept": "application/json"}),
            )
            data = parse_json_or_raise(resp, f"GET /videos/{task_id}")
            status = str(data.get("status") or "").lower()
            if status in ("completed", "succeeded"):
                return data
            if status in ("failed", "cancelled", "canceled"):
                err_obj = data.get("error")
                reason = err_obj.get("message") if isinstance(err_obj, dict) else (err_obj or "unknown error")
                raise AicomingApiError(f"Video task {task_id} {status}: {reason}")
            time.sleep(poll_interval_sec)
    raise AicomingApiError(
        f"Video task {task_id} timed out after {int(max_wait_sec)}s. Poll GET /videos/{task_id} later — do NOT resubmit."
    )


def download_video_content(
    base_url: str,
    api_key: str,
    task_id: str,
    timeout_sec: float = 120.0,
) -> tuple[bytes, str]:
    with httpx.Client(timeout=timeout_sec, follow_redirects=True) as client:
        resp = client.get(
            f"{base_url}/videos/{task_id}/content",
            headers=auth_headers(api_key),
        )
    if resp.status_code >= 400:
        raise AicomingApiError(
            f"GET /videos/{task_id}/content failed (HTTP {resp.status_code}): {resp.text[:240]}"
        )
    mime = resp.headers.get("content-type", "video/mp4").split(";")[0].strip() or "video/mp4"
    return resp.content, mime


def upload_asset_from_url(
    base_url: str,
    api_key: str,
    image_url: str,
    asset_name: str = "",
    asset_type: str = "image",
    timeout_sec: float = 60.0,
) -> dict[str, Any]:
    body: dict[str, Any] = {"url": image_url, "type": asset_type}
    if asset_name:
        body["name"] = asset_name
    with httpx.Client(timeout=timeout_sec) as client:
        resp = client.post(
            f"{base_url}/assets",
            headers=auth_headers(api_key, {"Content-Type": "application/json", "Accept": "application/json"}),
            json=body,
        )
    payload = parse_json_or_raise(resp, "POST /assets")
    return payload["data"] if isinstance(payload.get("data"), dict) else payload


def poll_asset_until_active(
    base_url: str,
    api_key: str,
    asset_id: str,
    poll_interval_sec: float = 3.0,
    max_wait_sec: float = 120.0,
) -> dict[str, Any]:
    deadline = time.monotonic() + max_wait_sec
    with httpx.Client(timeout=30.0) as client:
        while time.monotonic() < deadline:
            resp = client.get(
                f"{base_url}/assets/{asset_id}",
                headers=auth_headers(api_key, {"Accept": "application/json"}),
            )
            payload = parse_json_or_raise(resp, f"GET /assets/{asset_id}")
            data = payload["data"] if isinstance(payload.get("data"), dict) else payload
            status = str(data.get("status") or "").lower()
            if status == "active":
                return data
            if status in ("failed", "rejected", "error"):
                raise AicomingApiError(f"Asset {asset_id} {status}: {data.get('error') or data.get('message') or 'rejected'}")
            time.sleep(poll_interval_sec)
    raise AicomingApiError(f"Asset {asset_id} did not become active within {int(max_wait_sec)}s.")


def chat_complete(
    base_url: str,
    api_key: str,
    payload: dict[str, Any],
    timeout_sec: float = 120.0,
) -> dict[str, Any]:
    with httpx.Client(timeout=timeout_sec) as client:
        resp = client.post(
            f"{base_url}/chat/completions",
            headers=auth_headers(api_key, {"Content-Type": "application/json", "Accept": "application/json"}),
            json=payload,
        )
    return parse_json_or_raise(resp, "POST /chat/completions")


def generate_image(
    base_url: str,
    api_key: str,
    payload: dict[str, Any],
    timeout_sec: float = 120.0,
) -> dict[str, Any]:
    with httpx.Client(timeout=timeout_sec) as client:
        resp = client.post(
            f"{base_url}/images/generations",
            headers=auth_headers(api_key, {"Content-Type": "application/json", "Accept": "application/json"}),
            json=payload,
        )
    return parse_json_or_raise(resp, "POST /images/generations")


def download_binary_url(url: str, timeout_sec: float = 60.0) -> tuple[bytes, str]:
    with httpx.Client(timeout=timeout_sec, follow_redirects=True) as client:
        resp = client.get(url)
    if resp.status_code >= 400:
        raise AicomingApiError(f"Binary download failed (HTTP {resp.status_code}): {url}")
    mime = resp.headers.get("content-type", "application/octet-stream").split(";")[0].strip() or "application/octet-stream"
    return resp.content, mime
