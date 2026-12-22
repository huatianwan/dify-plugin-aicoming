# Privacy Policy — AIComing Dify Plugin

Last updated: 2026-12-22

This plugin (`huatianwan/aicoming`) connects your Dify workflows to the **AIComing AI Token Marketplace** API (`https://api.gptcoming.cn/v1`, or a custom OpenAI-compatible Base URL explicitly configured by you).

## Data Sent to External Services

When you invoke a tool or validate credentials, the plugin transmits only the inputs required to execute that request:
- **API Key** (sent via the `Authorization: Bearer` header; never logged or written to disk by the plugin).
- **Prompts, system instructions, chat messages, image URLs, and video parameters** supplied in the tool call.

## Data Storage & Retention

- This plugin does **not** store, cache, or resell any user prompts, outputs, files, or API keys locally.
- Credential validation runs a lightweight `GET /models` check against your configured `base_url`.
- Downloaded video (`MP4`) and image blobs are streamed directly back to Dify as tool outputs in memory.

## Third-Party Processing

API requests are processed by the upstream endpoint configured in `base_url` (by default `https://api.gptcoming.cn/v1`, operated by AIComing / Nanjing Yushun Intelligent Technology Co., Ltd. — https://aicoming.top/en). Please review AIComing's terms and avoid submitting regulated personal data unless authorized.

## Contact

- Support Email: `support@aicoming.top`
- Official Telegram Group: https://t.me/aicoming02
- Website: https://aicoming.top/en
