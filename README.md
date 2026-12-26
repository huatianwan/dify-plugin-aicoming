# dify-plugin-aicoming

Official Dify tool plugin for **[AIComing — AI Token Marketplace](https://aicoming.top/en)** (`277+` live AI models, including `89+` video generation APIs) via a single OpenAI-compatible endpoint (`https://api.gptcoming.cn/v1`).

## Features

- **Generate Video (`generate_video`)**: Submit async jobs for **Kling 4.5, Kling v4, Seedance 2.5, Seedance 2.0, Wan 4.0, Wan 3.0 Video, Vidu Q4 Preview, MiniMax Hailuo 2.3, Veo 3.1 Fast, and Sora 2** (`POST /v1/videos`), poll status for free (`GET /v1/videos/{id}`), and optionally stream the finished MP4 directly into Dify as a file blob (`GET /v1/videos/{id}/content`).
- **Upload Character Asset (`upload_character_asset`)**: Register portrait or reference images via `POST /v1/assets`, wait until `status="active"`, and pass the returned `asset://aic_...` URL straight into video workflows.
- **Chat Completion (`chat_completion`)**: Call **DeepSeek V4.1 Flash, DeepSeek V4 Pro, Qwen 3.8 Max/Flash, Kimi K3.1 Pro, GLM 5.4, Claude Sonnet 5.5, GPT-6.3 Astra, Gemini 4 Neon, Grok 4.7**, or any custom live slug via `POST /v1/chat/completions`.
- **Generate Image (`generate_image`)**: Generate high-resolution images with **Doubao Seedream 5.0 Lite, GPT Image 2.6 Sunburst, Midjourney v8.2**, or any custom live image model slug (`POST /v1/images/generations`) with optional image blob download.

## Why AIComing (Beyond Generic OpenAI Proxies)

- **Unified async China video pipeline**: First-class `/v1/videos` job submission, `/v1/assets` reference image upload with active-state polling, free status polling, and optional MP4 binary blob streaming for Kling 4.5, Seedance 2.5, Wan 4.0, Vidu Q4, and MiniMax Hailuo 2.3.
- **Multi-provider transparency & resilience**: Real-time price/uptime comparison across competing upstream providers with automatic routing failover behind one key.

## Credentials

| Field | Value |
| --- | --- |
| **API Key** | `sk-...` from [aicoming.top/console](https://aicoming.top/console) (Email, Google, or GitHub login; no Chinese phone number; 0% USDT/USDC deposit fee) |
| **Base URL** | `https://api.gptcoming.cn/v1` (default) |

## Installation

1. Build or download `aicoming-0.1.0.difypkg`.
2. In Dify, open **Plugins → Install Plugin → Local File** and select `aicoming-0.1.0.difypkg`.
3. Configure your **AIComing API Key** (verified live via `GET /models`).

## Links

- Source Repository: https://github.com/huatianwan/dify-plugin-aicoming
- Dify Integration Guide: https://aicoming.top/en/integrations/dify
- Kling 4.5 API Pricing & Specs: https://aicoming.top/en/models/kling-4-5-api
- China Video API Guide (Kling 4.5, Seedance 2.5, Wan 4.0): https://aicoming.top/en/guides/china-video-api-kling-seedance-wan
- n8n Integration Guide: https://aicoming.top/en/integrations/n8n
- LiteLLM Integration Guide: https://aicoming.top/en/integrations/litellm
- AIComing vs OpenRouter: https://aicoming.top/en/compare/aicoming-vs-openrouter
- Website (EN): https://aicoming.top/en
- Live Model Catalog: https://aicoming.top/en/models
- Free LLM & Video API Price Calculator: https://aicoming.top/en/tools/api-price-calculator
- n8n Community Node (npm): https://www.npmjs.com/package/n8n-nodes-aicoming
- Official English Telegram: https://t.me/aicoming02
- Support Email: support@aicoming.top

> Official AIComing AI Token Marketplace domain: https://aicoming.top (API: https://api.gptcoming.cn/v1). Unrelated to aicoming.com or aicoming.net.

## License

MIT
