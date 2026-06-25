# egis-trainning-example

企业培训 Agents 示例项目，包含会议 Agent 后端和基于 TDesign 的前端示例。

## 项目结构

- `egis-tranning-agent`: ark-agentic / egis-agent-plugins 后端项目，提供会议 Agent、会议服务接口和 JSON 数据存储。
- `egis-tranning-frontend`: Vue 3 + TDesign 前端项目，提供会议室查看、预定、取消、提醒和右侧悬浮 Agent 对话窗。

## 启动

后端：

```bash
cd egis-tranning-agent
uv sync --extra dev
uv run egis-tranning-agent
```

会议室/预定/取消/提醒接口不依赖数据库，数据在 `egis-tranning-agent/data/meeting_data.json`。右侧 Agent 对话窗走 ark-agentic 的 `/api/chat`，需要在 `.env` 中补齐当前环境使用的模型配置，例如 `MODEL_NAME` 和对应供应商密钥。

前端：

```bash
cd egis-tranning-frontend
npm install
npm run dev
```

默认后端端口为 `48081`，前端开发服务器会把 `/api` 代理到后端。
