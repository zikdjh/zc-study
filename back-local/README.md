# back-local

Local 版 FastAPI 后端的基础骨架。当前提交冻结了学习画像模块的实体边界和 SQLite 表结构，业务用例与 API 将在此基础上实现。

技术基线为 Python 3.13、FastAPI、AgentScope、SQLAlchemy、SQLite、DiskCache 和 Zvec。Local 后端独立于 `back/` Spring Boot 工程，不使用 Spring Profile、JPA 或 Flyway。

## 当前实体

- `LearningProfile`：可切换、可重命名的学习画像，持有动态 JSON 维度和单个分类归档关系。
- `ProfileCategory`：内置或用户自定义分类。
- `LearningConversation` / `ConversationMessage`：每个画像独立的学习对话和消息序列。
- `ProfileSignal` / `ProfileSnapshot`：从自然对话抽取的画像信号，以及每次变更后的版本快照。
- `LearningPath` / `LearningPathNode`：画像专属学习路径和节点。
- `KnowledgeResource` / `ProfileResourceLink`：文档、图片、视频资源元数据及画像关联；支持生成/导入来源、收藏和归档。
- `TutorSession` / `AssessmentReport`：辅导上下文和学习评估结果。
- `ThemeConfiguration`：自定义主题名称、颜色 Token 和背景显示参数；当前选中主题不写入 SQLite。

## 持久化约定

SQLite 是业务事实的唯一来源；JSON 维度使用 TEXT 序列化，向量写入 Zvec，派生结果写入 DiskCache。实体模型在 `app/infrastructure/persistence/models/`，纯领域对象在 `app/domain/entities/`。`0002_resource_library.sql` 扩展资源库字段，`0003_theme_configurations.sql` 创建自定义主题表。

依赖安装后可使用 `uv run python -m compileall -q app` 做语法检查。

## 开发命令

```powershell
uv sync
uv run python -m compileall -q app
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

后端绑定 `http://127.0.0.1:8000`。当前已提供 `/api/health` 和 `/api/themes`，其他画像、资源和 AgentScope 接口仍待实现；完整迁移执行器尚未落地，主题表启动时会幂等创建。
