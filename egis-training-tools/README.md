# egis-training-tools

一个最小化的 MCP (Model Context Protocol) server 示例，实现「按姓名查电话号码」功能。
姓名与电话的映射关系维护在 `data/contacts.json` 中。

## 功能（Tools）

- `lookup_phone(name)`：根据姓名查询电话号码。
- `list_contacts()`：列出所有可查询的联系人姓名。

## 安装

使用 uv（推荐）：

```bash
cd egis-training-tools
uv sync
```

## 运行

传输方式通过环境变量控制：

| 变量            | 默认值      | 说明                                          |
| --------------- | ----------- | --------------------------------------------- |
| `MCP_TRANSPORT` | `stdio`     | 传输方式：`stdio` / `streamable-http` / `sse` |
| `MCP_HOST`      | `127.0.0.1` | HTTP 监听地址                                 |
| `MCP_PORT`      | `8000`      | HTTP 监听端口                                 |

stdio 方式（被 MCP 客户端以子进程拉起）：

```bash
uv run egis-training-tools
```

streamable-http 方式（HTTP 传输，端点为 `http://<host>:<port>/mcp`）：

```bash
MCP_TRANSPORT=streamable-http MCP_PORT=8000 uv run egis-training-tools
```

## 在 MCP 客户端中配置

stdio 方式：

```json
{
  "mcpServers": {
    "egis-training-tools": {
      "command": "uv",
      "args": ["--directory", "/绝对路径/egis-training-tools", "run", "egis-training-tools"]
    }
  }
}
```

streamable-http 方式（先按上面命令启动服务）：

```json
{
  "mcpServers": {
    "egis-training-tools": {
      "url": "http://127.0.0.1:8000/mcp"
    }
  }
}
```

## 维护联系人

直接编辑 `data/contacts.json`，格式为「姓名 -> 电话」：

```json
{
  "张三": "13800000001",
  "李四": "13800000002"
}
```

修改后无需重启即可生效（每次查询都会重新读取文件）。
