from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from utils.client import chat_complete, normalize_base_url, resolve_model


class ChatCompletionTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        api_key = str(self.runtime.credentials["api_key"]).strip()
        base_url = normalize_base_url(self.runtime.credentials.get("base_url"))

        model = resolve_model(tool_parameters.get("model"), tool_parameters.get("custom_model"), "deepseek-v4.1-flash")
        user_msg = str(tool_parameters.get("user_message") or "").strip()
        if not user_msg:
            raise ValueError("Parameter 'user_message' is required.")

        messages: list[dict[str, str]] = []
        sys_prompt = str(tool_parameters.get("system_prompt") or "").strip()
        if sys_prompt:
            messages.append({"role": "system", "content": sys_prompt})
        messages.append({"role": "user", "content": user_msg})

        payload: dict[str, Any] = {"model": model, "messages": messages}
        if tool_parameters.get("max_tokens") is not None and str(tool_parameters.get("max_tokens")) != "":
            payload["max_tokens"] = int(float(tool_parameters["max_tokens"]))
        if tool_parameters.get("temperature") is not None and str(tool_parameters.get("temperature")) != "":
            payload["temperature"] = float(tool_parameters["temperature"])

        resp = chat_complete(base_url, api_key, payload)
        choices = resp.get("choices") or []
        content = ""
        if choices and isinstance(choices[0], dict):
            msg = choices[0].get("message") or {}
            content = str(msg.get("content") or "")

        yield self.create_json_message(
            {
                "model": resp.get("model") or model,
                "content": content,
                "usage": resp.get("usage"),
            }
        )
        yield self.create_text_message(content)
