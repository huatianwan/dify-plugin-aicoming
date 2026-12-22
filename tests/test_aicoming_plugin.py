import json
import pathlib
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace

import httpx
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Real L3 SDK imports — no mocks!
import dify_plugin  # noqa: E402
from dify_plugin import Plugin, Tool, ToolProvider  # noqa: E402
from dify_plugin.entities.tool import ToolInvokeMessage  # noqa: E402
from dify_plugin.errors.tool import ToolProviderCredentialValidationError  # noqa: E402

from provider.aicoming import AicomingProvider  # noqa: E402
from tools.chat_completion import ChatCompletionTool  # noqa: E402
from tools.generate_image import GenerateImageTool  # noqa: E402
from tools.generate_video import GenerateVideoTool  # noqa: E402
from tools.upload_character_asset import UploadCharacterAssetTool  # noqa: E402
from utils.client import AicomingApiError  # noqa: E402

FORBIDDEN = ("AI Token Exchange", "api.aicoming.top", "开放式", "淘宝", "relay station", "discord", "2024084162")


def _make_runtime(base_url: str, api_key: str = "sk-test-123") -> SimpleNamespace:
    return SimpleNamespace(credentials={"api_key": api_key, "base_url": base_url})


def _instantiate_tool(cls, base_url: str):
    obj = cls.__new__(cls)
    obj.runtime = _make_runtime(base_url)
    obj.session = None
    obj.response_type = ToolInvokeMessage
    return obj


class TestAicomingDifyPlugin(unittest.TestCase):
    def test_01_manifest_yaml_and_forbidden_terms(self):
        self.assertTrue(issubclass(AicomingProvider, ToolProvider))
        self.assertTrue(issubclass(GenerateVideoTool, Tool))
        self.assertIsNotNone(Plugin)
        self.assertIsNotNone(dify_plugin)

        manifest = yaml.safe_load((ROOT / "manifest.yaml").read_text("utf-8"))
        self.assertEqual(manifest["type"], "plugin")
        self.assertEqual(manifest["name"], "aicoming")
        self.assertTrue((ROOT / "_assets" / manifest["icon"]).exists())
        self.assertTrue((ROOT / manifest["privacy"]).exists())

        prov_path = ROOT / manifest["plugins"]["tools"][0]
        prov = yaml.safe_load(prov_path.read_text("utf-8"))
        self.assertTrue((ROOT / prov["extra"]["python"]["source"]).exists())

        for tpath in prov["tools"]:
            ty = yaml.safe_load((ROOT / tpath).read_text("utf-8"))
            self.assertTrue((ROOT / ty["extra"]["python"]["source"]).exists())

        for fp in list(ROOT.glob("*.md")) + list(ROOT.glob("*.yaml")) + list((ROOT / "provider").glob("*.yaml")) + list((ROOT / "tools").glob("*.yaml")):
            text = fp.read_text("utf-8").lower()
            for term in FORBIDDEN:
                self.assertNotIn(term.lower(), text, f"Forbidden term '{term}' in {fp.name}")

    def test_02_all_tools_and_auth_against_mock_server(self):
        state = {"video_polls": 0, "asset_polls": 0, "last_auth": ""}
        port_box = {}

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                return

            def _send_json(self, code: int, obj: dict):
                body = json.dumps(obj).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                state["last_auth"] = self.headers.get("Authorization", "")
                if self.path == "/v1/models":
                    if state["last_auth"] != "Bearer sk-valid":
                        return self._send_json(401, {"error": {"message": "invalid_key"}})
                    return self._send_json(200, {"data": [{"slug": "kling-4.5"}]})
                if self.path == "/v1/videos/vid_ok":
                    state["video_polls"] += 1
                    if state["video_polls"] < 2:
                        return self._send_json(200, {"id": "vid_ok", "status": "in_progress"})
                    return self._send_json(
                        200,
                        {"id": "vid_ok", "status": "completed", "metadata": {"video_url": "https://cdn.example.com/ok.mp4"}},
                    )
                if self.path == "/v1/videos/vid_fail":
                    return self._send_json(200, {"id": "vid_fail", "status": "failed", "error": {"message": "policy_blocked"}})
                if self.path == "/v1/videos/vid_ok/content":
                    body = b"FAKE_MP4_DIFY"
                    self.send_response(200)
                    self.send_header("Content-Type", "video/mp4")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                if self.path == "/v1/assets/aic_1":
                    state["asset_polls"] += 1
                    st = "active" if state["asset_polls"] >= 2 else "processing"
                    return self._send_json(200, {"code": 0, "data": {"id": "aic_1", "asset_url": "asset://aic_1", "status": st}})
                if self.path == "/img.png":
                    body = b"FAKE_PNG_DIFY"
                    self.send_response(200)
                    self.send_header("Content-Type", "image/png")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                self._send_json(404, {"error": "not found"})

            def do_POST(self):
                length = int(self.headers.get("Content-Length", "0"))
                data = json.loads(self.rfile.read(length).decode("utf-8"))
                if self.path == "/v1/videos":
                    if data.get("prompt") == "FAIL_ME":
                        return self._send_json(200, {"id": "vid_fail", "status": "queued"})
                    return self._send_json(200, {"id": "vid_ok", "status": "queued"})
                if self.path == "/v1/assets":
                    return self._send_json(200, {"code": 0, "data": {"id": "aic_1", "asset_url": "asset://aic_1", "status": "processing"}})
                if self.path == "/v1/chat/completions":
                    return self._send_json(
                        200,
                        {"model": data["model"], "choices": [{"message": {"content": "Hello Dify!"}}], "usage": {"total_tokens": 9}},
                    )
                if self.path == "/v1/images/generations":
                    return self._send_json(200, {"data": [{"url": f"http://127.0.0.1:{port_box['port']}/img.png"}]})
                self._send_json(404, {"error": "not found"})

        srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        port_box["port"] = srv.server_address[1]
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            base_url = f"http://127.0.0.1:{port_box['port']}/v1"

            # Credential validation
            provider = AicomingProvider.__new__(AicomingProvider)
            provider._validate_credentials({"api_key": "sk-valid", "base_url": base_url})
            with self.assertRaises(ToolProviderCredentialValidationError):
                provider._validate_credentials({"api_key": "sk-bad", "base_url": base_url})

            # Video generate + poll + MP4 blob
            vid_tool = _instantiate_tool(GenerateVideoTool, base_url)
            vid_msgs = list(
                vid_tool._invoke(
                    {
                        "model": "seedance-2.5",
                        "prompt": "test clip",
                        "image_urls": "asset://aic_1",
                        "wait_for_completion": True,
                        "download_mp4": True,
                        "poll_interval_seconds": 0.05,
                        "max_wait_seconds": 5,
                    }
                )
            )
            self.assertEqual(len(vid_msgs), 2)
            self.assertEqual(vid_msgs[0].message.json_object["status"], "completed")
            self.assertEqual(vid_msgs[1].message.blob, b"FAKE_MP4_DIFY")

            # Video failure raises clear error
            with self.assertRaises(AicomingApiError):
                list(
                    vid_tool._invoke(
                        {
                            "model": "seedance-2.5",
                            "prompt": "FAIL_ME",
                            "wait_for_completion": True,
                            "poll_interval_seconds": 0.05,
                            "max_wait_seconds": 5,
                        }
                    )
                )

            # Asset upload + poll until active
            asset_tool = _instantiate_tool(UploadCharacterAssetTool, base_url)
            asset_msgs = list(
                asset_tool._invoke(
                    {
                        "image_url": "https://example.com/face.jpg",
                        "asset_name": "hero",
                        "wait_for_active": True,
                        "poll_interval_seconds": 0.05,
                        "max_wait_seconds": 5,
                    }
                )
            )
            self.assertEqual(asset_msgs[0].message.json_object["status"], "active")
            self.assertEqual(asset_msgs[1].message.text, "asset://aic_1")

            # Chat completion
            chat_tool = _instantiate_tool(ChatCompletionTool, base_url)
            chat_msgs = list(chat_tool._invoke({"model": "deepseek-v4.1-flash", "user_message": "Hi"}))
            self.assertEqual(chat_msgs[1].message.text, "Hello Dify!")

            # Image generation + blob
            img_tool = _instantiate_tool(GenerateImageTool, base_url)
            img_msgs = list(img_tool._invoke({"model": "doubao-seedream-5-0-lite", "prompt": "cat", "download_image": True}))
            self.assertEqual(img_msgs[1].message.blob, b"FAKE_PNG_DIFY")
        finally:
            srv.shutdown()
            srv.server_close()

    def test_03_all_select_model_slugs_exist_live(self):
        slugs = []
        for fn in ("generate_video.yaml", "chat_completion.yaml", "generate_image.yaml"):
            doc = yaml.safe_load((ROOT / "tools" / fn).read_text("utf-8"))
            for p in doc["parameters"]:
                if p["name"] == "model":
                    slugs.extend(opt["value"] for opt in p["options"])
        self.assertGreaterEqual(len(slugs), 20)
        resp = httpx.get("https://aicoming.top/api/v1/models", timeout=15.0)
        self.assertEqual(resp.status_code, 200)
        live = {m["slug"] for m in resp.json().get("data", [])}
        missing = [s for s in slugs if s not in live]
        self.assertEqual(missing, [], f"Missing live slugs: {missing}")


if __name__ == "__main__":
    unittest.main()
