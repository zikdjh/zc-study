# back-local

Local 版 FastAPI 后端。当前已完成学习画像、分类和独立画像对话的第一批持久化用例，并搭建了通用聊天的 SQLite、AgentScope 与 SSE 基础闭环。

资源库已接入 `/api/resources` SQLite CRUD。网络图片、视频、文章和帖子默认使用 `REMOTE_REFERENCE`，只保存经过校验的 `http`/`https` URL 与来源元数据；用户可主动选择保存本地副本，资源随后使用 `LOCAL_FILE` 并继续保留来源 URL。明确导入、生成或用户确认下载的文件由 `LocalFileStoragePort` 写入 `data/resources/`，记录安全相对路径、SHA-256、MIME 和文件大小。

技术基线为 Python 3.13、FastAPI、AgentScope 2.0.6、SQLAlchemy、SQLite、DiskCache 和 Zvec。Local 后端独立于 `back/` Spring Boot 工程，不使用 Spring Profile、JPA 或 Flyway。

## 当前实体

- `LearningProfile`：可切换、可重命名的学习画像，持有动态 JSON 维度和单个分类归档关系。
- `ProfileCategory`：内置或用户自定义分类。
- `LearningConversation` / `ConversationMessage`：每个画像独立的学习对话和消息序列。
- `ProfileSignal` / `ProfileSnapshot`：从自然对话抽取的画像信号，以及每次变更后的版本快照。
- `LearningPath` / `LearningPathNode`：画像专属学习路径和节点。
- `KnowledgeResource` / `ProfileResourceLink`：文档、图片、视频、文章和帖子索引及画像关联；网络资源默认只保存 URL，只有用户明确下载、导入或系统生成时才保存本地路径。
- `TutorSession` / `AssessmentReport`：辅导上下文和学习评估结果。
- `ThemeConfiguration`：自定义主题名称、颜色 Token 和背景显示参数；当前选中主题不写入 SQLite。
- `ChatConversation` / `ChatMessage` / `ChatRun`：通用聊天会话、持久化消息与单次 AgentScope 运行记录。
- `ChatToolInvocation` / `ChatContextSnapshot` / `ChatAttachment`：工具审计、上下文摘要和附件扩展表；首期只建立结构，具体工具随后接入。

## 持久化约定

SQLite 是业务事实的唯一来源；JSON 维度使用 TEXT 序列化。仅学习模块的画像、知识点和画像关联资源写入 Zvec，派生结果后续写入 DiskCache。启动时迁移执行器按编号应用 `app/infrastructure/persistence/migrations/`，并在 `schema_migrations` 保存版本与校验和。

依赖安装后可使用 `uv run python -m compileall -q app` 做语法检查。

## 开发命令

```powershell
uv sync
uv run python -m compileall -q app
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

后端绑定 `http://127.0.0.1:8000`。`/api/model-configurations` 支持同一 Adapter 保存多个模型，每个模型独占一条 API Key。Key 使用 `data/secrets/model-config.key` 执行 AES-256-GCM 加密，SQLite 与 API 响应均不包含明文。

向量数据库仅服务学习模块。普通聊天和通用资源库只使用 SQLite 关键词检索，不调用 Embedding、重排序或 Zvec。学习资源与画像关联后才进入 SQLite 索引任务队列，可使用 `uv run python -m app.commands.learning_index status` 查看状态，`rebuild` 将全部画像关联资源加入重建队列，`process --limit 50` 处理待执行或失败任务。学习业务写入不会因 Zvec 或模型调用失败而回滚。

通用聊天通过 `/api/chat/conversations` 管理本地会话，通过 `/api/chat/conversations/{id}/runs` 创建 AgentScope 运行，并从 `/api/chat/runs/{runId}/events` 接收 SSE 增量、完成、失败和取消事件。每次运行临时创建 `Agent`，不会持久化 Agent 对象。当前已接入 Anthropic、OpenAI Chat Completions、OpenAI Responses 和 Gemini 模型 runtime。允许联网时，主 Agent 自主判断是否搜索及委派 `1-3` 个搜索子 Agent；每个子 Agent 随机调用 3 个可用搜索 API，计算交集与符合度后交由主 Agent 汇总。Toolkit 同时注册 `search_local_resources`、`get_resource_metadata`、`read_resource` 和 `recognize_resource_text`，全部通过 application 服务读取资源；普通聊天本地检索固定使用 SQLite 关键词，不接入 Zvec。

插件与 Skill 接入规划见 `docs/插件与Skill接入规划-本地版.md`。当前 P1 采用 manifest-only Skill 和受控 application 工具，所有扩展必须通过 Registry、权限校验和 AgentScope Toolkit；不允许任意 shell、动态依赖安装、直接访问数据库/文件/密钥或未经审核的远程插件市场。
迁移 `0014_plugin_registry.sql` 已建立插件、Skill、权限和运行审计基础表。当前已实现 `GET/POST /api/plugins`、`POST /api/plugins/validate`、`POST /api/plugins/install`、`GET /api/plugins/{id}/skills`、`PATCH/DELETE /api/plugins/{id}` 及 `GET /api/skill-runs`。安装接口只接受 `manifest-only` JSON，插件以禁用状态写入 SQLite；高风险 `process`、`mcp` 权限和未声明工具引用会被拒绝。系统启动时会注册内置只读 `local-resource-tools:resource-reader` Skill。通用聊天请求可传 `skillIds` 与 `skillConfirmationAccepted`（格式为 `plugin-id:skill-id`），前端聊天底部提供 Skill 选择器，涉及写入、网络或模型调用权限的 Skill 发送前需要用户确认；后端通过 `PermissionPolicy` 再次校验权限，仅为已启用且获授权的 Skill 构建 AgentScope 工具白名单，并持久化 `skill_runs` 状态。运行期间通过 `skill.started`、`skill.completed`、`skill.failed` SSE 事件反馈；等待确认的 Run 可通过确认接口恢复或拒绝，工具由统一 `ToolkitFactory` 按白名单装配；ZIP/目录安装和插件管理页将在后续迭代完成。

模型职责约定：前端只允许配置大语言模型协议与模型实例。学习模块向量模型固定为 BAAI/bge-m3（1024 维），重排序固定为 BAAI/bge-reranker-v2-m3；OCR 固定优先使用 PaddlePaddle/PaddleOCR-VL-1.5，调用失败自动降级到 deepseek-ai/DeepSeek-OCR。这些固定模型不在前端配置列表中，统一读取“其它配置”保存的硅基流动 API Key。模型与硅基流动密钥通过 SQLite 加密保存，搜索服务商通过 `/api/system-settings/search` 持久化，每个服务商支持多个 API Key，读取接口只返回掩码、启用状态和标签。资源库基础能力已完成；上下文压缩、动态画像、学习路径、辅导和评估仍待实现。

网络搜索服务商固定为 AnySearch、Tavily、Exa、Querit、Firecrawl、豆包、百度和本地 SearXNG。百度采用“百度 -> 四种搜索服务 -> 多个 API Key”的三级配置：智能搜索生成、智能搜索生成（高性能版）、百度搜索和相似图搜索分别维护启用状态及独立 Key 列表。相似图搜索仅接受不超过 4 MB 的 JPG/PNG 图片。
