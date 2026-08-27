# 通用聊天 AgentScope 工具调用链规划 - Local 版

> 版本：v1.1
> 日期：2026-08-27
> 状态：G3 读取工具代码已完成；普通聊天固定 SQLite 检索，下一 Gate 为上下文压缩

## 1. 目标与边界

通用聊天负责日常问答、写作、分析、联网检索和本地资料读取，与学习画像对话完全隔离。SQLite 是会话事实来源；AgentScope 只负责单次运行的推理、工具选择和模型调用，不持久化 Agent 对象，也不得直接访问 SQLite、Zvec、DiskCache、文件系统或密钥。

首期开放读取型能力：联网搜索、本地资源检索、资源正文读取、图片/PDF OCR。保存文档、修改资源、执行命令等有副作用工具延后，且必须增加用户确认。

## 2. 分层组件

```text
POST /api/chat/conversations/{id}/runs
  -> ChatRunService
     -> ContextAssembler / ContextCompressor
     -> ModelRuntimeFactory
     -> ChatToolkitFactory / ToolPolicy
     -> AgentScope Agent + ReActConfig
        -> application 工具用例
     -> ChatEventPublisher (SSE)
     -> ChatRepository (SQLite)
```

- `ChatRunService`：控制一次运行的生命周期、取消、持久化和异常收口。
- `ModelRuntimeFactory`：读取模型配置并创建 Anthropic、OpenAI Chat、OpenAI Responses 或 Gemini runtime；API Key 只在此解密。
- `ChatToolkitFactory`：按前端开关、附件类型和后端能力组装 AgentScope `Toolkit`。
- `ToolPolicy`：校验工具是否启用、参数范围、路径边界、超时和结果大小。
- `ContextAssembler`：加载摘要、最近消息、附件和必要的工具结果。
- `ChatEventPublisher`：只发布可展示事件，不输出模型隐藏思维链。

## 3. 调用链

1. API 校验会话、模型、附件和“联网搜索”开关，保存用户消息并创建 `chat_run`。
2. 上下文组装器加载有效摘要与最近消息；达到模型配置的压缩阈值时先生成结构化摘要。
3. Runtime Factory 使用该会话选择的模型配置创建 AgentScope 模型和 formatter。
4. Toolkit Factory 注册允许的工具；搜索关闭时不向模型暴露搜索 schema。
5. AgentScope `Agent` 使用 `ReActConfig(max_iters=6)` 运行；首期 `FunctionTool` 设置 `is_concurrency_safe=False`，按顺序执行工具，避免本地资源竞争和不可控成本。
6. 每次工具调用先写 `tool_invocation`，再调用 application 服务；结果截断、结构化后返回 Agent。
7. SSE 持续发送文本增量、工具状态和上下文状态；最终消息、Token 用量和运行状态统一提交 SQLite。
8. 用户取消时终止当前 run，保留已经完成的工具记录，但不把半截助手文本标记为完成消息。

## 4. 首期工具目录

| 工具 | application 用例 | 启用条件 | 返回约束 |
| --- | --- | --- | --- |
| `delegate_web_search` | 1–3 个搜索子 Agent -> `WebSearchService.search` | 模型判断需要联网，且至少存在 3 个可用供应商 | 子代理报告、各自三服务交集、符合度及真实来源 |
| `search_local_resources` | `ResourceToolService.search` | SQLite 资源索引可用 | 资源 ID、摘要、来源和标签；固定使用关键词检索，不接入 Zvec |
| `read_resource` | `ResourceToolService.read` | 资源存在且路径合法 | 已保存正文或本地文本，最多 50000 字符 |
| `recognize_resource_text` | `ResourceToolService.recognize` -> `OcrToolService` | 本地图片/PDF或远程图片 | OCR 文本、实际模型与降级信息 |
| `get_resource_metadata` | `ResourceToolService.metadata` | 资源存在 | 类型、MIME、大小、标签和来源 |

主 Agent 不再直接持有 `web_search`，只在前端允许联网时注册 `delegate_web_search`。模型先判断当前问题是否需要网络搜索；需要时再按复杂度传入 `agent_count=1..3`：简单单点查询使用 1，普通交叉核验使用 2，高不确定性、冲突或重要结论使用 3。一次委派按所选数量并行创建临时 AgentScope 搜索子 Agent；每个子 Agent 使用独立模型实例，且各自从可用服务中随机抽取 3 个 API 并行搜索，因此单次委派最多调用 9 个搜索 API。`WebSearchService` 对每组三家结果执行 URL 规范化、标题相似聚类和符合度评分，子 Agent 再生成受来源约束的证据报告。所有报告返回主 Agent 后，由主 Agent比较共同证据、冲突和评分并组织最终回答。

## 5. 上下文与持久化

新增独立表：`chat_conversations`、`chat_messages`、`chat_runs`、`chat_tool_invocations`、`chat_context_snapshots`、`chat_attachments`。搜索工具只把最多 12 条受控结果转换为 `search_result` 内容块写入消息，保留标题、摘要、来源、URL 和评分元数据，不保存供应商原始大响应。每个内容块由用户自主选择仅保存引用或下载本地副本。

上下文顺序为：系统提示词 -> 最近有效摘要 -> 最近消息 -> 当前附件说明 -> 用户消息。压缩阈值读取模型的 `compression_context_window`，总上限读取 `context_window`；摘要保留目标、约束、已确认事实、工具来源和未完成事项，最近 6 条消息不压缩。

## 6. API 与 SSE

- `GET/POST /api/chat/conversations`
- `PATCH/DELETE /api/chat/conversations/{id}`
- `GET /api/chat/conversations/{id}/messages`
- `POST /api/chat/conversations/{id}/runs`
- `GET /api/chat/runs/{runId}/events`
- `POST /api/chat/runs/{runId}/cancel`

SSE 事件固定为 `run.started`、`context.updated`、`message.delta`、`tool.started`、`tool.completed`、`message.completed`、`run.failed`、`run.cancelled`。工具结果可展示摘要与引用，但不发送 API Key、完整异常栈或隐藏推理过程。

## 7. 实施 Gate

1. **G0 依赖可用（已完成）**：AgentScope 已固定为 `2.0.6`，锁文件解析 MCP `1.29.0`；`Agent`、`ReActConfig`、`Toolkit`、`FunctionTool` 和四类模型 runtime 均可正常导入。
2. **G1 会话闭环（开发完成，待运行联调）**：已完成聊天表、仓储、前端真实会话加载和刷新恢复代码。
3. **G2 AgentScope 闭环（开发完成，待运行联调）**：已接入 A/O/G Model Factory、临时 Agent、空 Toolkit、SSE 事件、断线续传和取消；工具注册进入 G3。
4. **G3 读取工具（代码完成，待专用测试分支联调）**：`delegate_web_search` 支持动态委派 1–3 个搜索子 Agent；本地 Toolkit 已注册资源索引检索、元数据、正文读取和 OCR。所有能力通过 application 服务访问，资源读取限制长度，远程正文不做隐式抓取。普通聊天固定使用 SQLite 关键词检索，Zvec 仅由学习模块使用。
5. **G4 上下文治理**：接入真实 Token 计数、自动压缩、快照和恢复。
6. **G5 稳定性**：补充超时、重试、结果限额、审计字段与专用测试分支。

当前联网搜索验收切片为：允许模型联网 -> 主 Agent先判断是否需要搜索 -> 需要时选择 1–3 个子 Agent 并调用 `delegate_web_search` -> 每个子 Agent 随机调用 3 个搜索 API 并处理交集与符合度 -> 报告返回主 Agent -> 主 Agent 汇总真实来源、共同证据与不确定性。前端显示实际子 Agent 完成数、API 调用数、交集数、平均符合度和耗时；关闭开关时 Toolkit 不注册委派工具。
