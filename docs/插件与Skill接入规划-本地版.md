# 插件与 Skill 接入规划 - Local 版

> 版本：v1.1
> 日期：2026-08-27
> 状态：P1 基线已落地，P2 权限审计与确认恢复已完成首批，继续实现本地安装与管理工作区

## 1. 目标与边界

Local 版增加可启停、可配置的插件与 Skill 扩展能力，让通用聊天和学习模块按需获得新的工作流、工具和资源处理能力。当前已落地 manifest-only 注册链路与 ZIP 安全导入；项目内扩展必须通过 Local Registry 注册并经过权限校验，不直接复用 Codex 的 `.codex/skills` 或其它开发工具目录。

- **Skill** 是任务说明、提示词模板、输入输出约束和工作流编排，不默认包含任意 Python 代码。
- **插件** 是 Skill、工具适配器、配置 schema 和静态资源的可安装包；插件不能绕过端口直接访问 SQLite、Zvec、DiskCache、本地文件或 API Key。
- 普通聊天仍不访问 Zvec；插件只有在学习模块的 application 用例授权后才可使用学习向量能力。
- 写文件、下载资源、修改资源、发送外部请求和执行外部进程默认关闭，需要用户确认。
- API Key 只能由后端 provider/application 端口按引用读取，插件和 Skill 永远拿不到明文密钥。

## 2. 术语与组成

| 概念 | 说明 |
| --- | --- |
| Plugin Package | 带 manifest、版本、校验和和权限声明的扩展包，可包含多个 Skill 和工具 |
| Skill | 面向 Agent 的任务能力，包含说明、输入输出 schema、提示词和工具白名单 |
| Tool | 经 `ToolPolicy` 包装的 application 用例，最终注册为 AgentScope `FunctionTool` |
| Provider Adapter | 外部模型、搜索服务或 MCP 的基础设施适配器，不由 Skill 直接创建 |
| Skill Run | 一次 Skill 解析、授权、工具调用和结果回写的审计记录 |

## 3. 包格式

目标包格式统一使用 `plugin.json`。当前 P1 仅接受 manifest JSON，校验 `id`、`version`、`apiVersion`、Skill 输入输出 schema、工具白名单和权限枚举，并以禁用状态写入 SQLite；不执行插件代码。P2 才支持本地目录和 ZIP，届时增加文件校验和、路径穿越、压缩包大小/炸弹、重复 ID、版本兼容和 staging 原子安装校验。工具描述只引用已注册的 application 能力，不允许嵌入 SQL、Python 表达式或 shell 命令。

```json
{
  "id": "study-note-helper",
  "name": "学习笔记助手",
  "version": "1.0.0",
  "apiVersion": "local.plugin/v1",
  "entrypoint": "manifest-only",
  "skills": ["skills/note-builder/SKILL.md"],
  "tools": ["tools/create_note.json"],
  "permissions": {
    "network": [],
    "resourceRead": true,
    "resourceWrite": false,
    "localFileRead": false,
    "localFileWrite": true,
    "modelCall": true,
    "process": false
  },
  "configSchema": "config.schema.json"
}
```

## 4. 分层架构

```text
Plugin API -> PluginService -> Registry / ManifestValidator
  -> SkillResolver -> AgentScope Toolkit (受控工具白名单)
  -> application ports -> infrastructure adapters

P2 已追加 `PermissionPolicy`、`ToolkitFactory` 和 `SkillRun` 审计写入；当前确认提示由聊天前端完成，后端执行 Skill 权限与工具映射校验，并支持等待确认后的同一 Run 恢复。
```

建议新增模块：`domain/entities/plugin.py`、`domain/ports/plugin_registry.py`、`domain/ports/skill_registry.py`、`application/plugin_service.py`、`application/skill_service.py`、`infrastructure/plugins/package_store.py`、`infrastructure/plugins/manifest_validator.py`、`infrastructure/plugins/skill_loader.py`、`api/plugin_routes.py`、`agents/skill_resolver.py` 和 `agents/plugin_toolkit.py`。

当前 P1 调用链为：

```text
ChatRunService -> SkillResolver -> AgentScope Toolkit (工具白名单)
  -> AgentScope Agent / FunctionTool -> application 用例
```

P2 目标调用链为：

```text
ChatRunService -> SkillResolver -> PermissionPolicy -> UserConfirmationPort
  -> ToolkitFactory -> AgentScope Agent / FunctionTool
  -> application 用例 -> SkillRun 审计
```

Skill 只能提供任务约束和工具白名单；真正的工具实现由后端注册表提供。Skill 解析失败、权限不足或工具超时必须回退为普通聊天回答，并在 SSE 中发送可读失败状态。

## 5. 权限模型

| 权限 | 默认值 | 说明 |
| --- | --- | --- |
| `resourceRead` | 允许 | 通过 `ResourceToolService` 读取元数据、正文或 OCR |
| `resourceWrite` | 禁止 | 创建、修改、归档、删除资源，必须用户确认 |
| `localFileRead` | 禁止 | 仅允许 `LocalFileStoragePort` 的安全路径 |
| `localFileWrite` | 禁止 | 仅允许写入 `data/resources/`、`data/exports/` 等白名单目录 |
| `network` | 禁止 | 只能调用已配置供应商或声明的 HTTPS 域名 |
| `modelCall` | 禁止 | 只能通过 `ModelRuntimeFactory` 使用当前会话模型 |
| `process` | 禁止且首期不支持 | 不开放 shell、任意子进程和动态安装依赖 |
| `mcp` | 禁止 | 后续通过受控 MCP adapter 接入，逐工具授权 |

工具调用需要同时满足：插件启用、Skill 启用、权限满足、参数通过 schema、额度未超限。网络请求必须经过统一超时、重定向、内网地址和响应大小校验。

## 6. SQLite 与文件布局

SQLite 当前保存 `plugin_packages`、`plugin_skills`、`plugin_permissions` 和预留的 `skill_runs` 审计表；`plugin_configs` 与插件包文件存储在 P2 实现。插件包文件规划放在以下目录：

```text
data/plugins/{pluginId}/{version}/
data/plugin-staging/
data/plugin-exports/
```

SQLite 是插件状态、权限和运行审计的唯一真源；manifest、schema 和调试快照可以使用 JSON；插件缓存或远程元数据只能进入 DiskCache。

## 7. API 与前端工作区

- `GET /api/plugins`：插件列表、状态、版本、权限摘要和错误状态。
- `POST /api/plugins/install`：接收 manifest-only JSON，校验后以禁用状态写入 SQLite。
- `POST /api/plugins/install-package`：接收 ZIP，完成 staging 安全校验后原子安装并以禁用状态写入 SQLite。
- `PATCH /api/plugins/{id}`：启用、禁用或切换版本。
- `DELETE /api/plugins/{id}`：卸载并保留已有运行审计。
- `GET /api/plugins/{id}/skills`：查看 Skill、输入输出约束和工具白名单。
- `POST /api/plugins/{id}/validate`：校验 manifest、schema、工具引用和权限。
- `GET /api/skill-runs`：查看运行审计和失败原因（详情字段仍在完善）。

React Local 当前在通用聊天底部提供已启用 Skill 多选入口，并在高风险权限 Skill 发送前提示确认；插件独立管理页、导入、升级、配置、卸载、回滚和运行审计属于 P2。学习模块只展示支持当前画像的 Skill，不跨画像共享隐私上下文。

## 8. 实施阶段

### P0：契约与安全基线

- 冻结 manifest v1、Skill front matter、工具 ID、权限枚举和版本兼容策略。
- 完成路径穿越、ZIP 炸弹、重复 ID、版本降级和未知权限拒绝策略。

### P1：内置 Skill Registry（已落地）

- 只支持随项目交付的 manifest-only Skill，不执行插件代码。
- 注册 `SkillResolver`、manifest 校验和 SQLite Registry；内置 `local-resource-tools:resource-reader` 默认启用。
- 通用聊天按 `skillIds` 解析已启用 Skill，并按工具白名单构建 AgentScope `Toolkit`；当前接入资源检索、元数据、正文读取和 OCR 工具。
- 前端支持 Skill 多选及网络/写入/模型调用权限确认提示；后端拒绝未授权权限和未注册工具引用。

### P2：本地插件安装与配置（进行中）

- **已完成首批**：`PermissionPolicy`、SkillRun 状态持久化、`WAITING_CONFIRMATION`、确认/拒绝接口、聊天确认字段和 `confirmation.*` / `skill.*` SSE 状态事件。
- **已完成第二批**：统一 `ToolkitFactory` 和 ZIP 安全导入（staging、路径穿越、文件数量/大小、解压总量、校验和、原子目录落盘）。
- **剩余工作**：插件升级回滚和更细粒度的审计筛选；配置 Schema 读取已完成，配置表单编辑仍待实现。
- 支持本地 ZIP/目录安装、校验、禁用安装、升级和卸载。
- 新增 SQLite 表、`data/plugins/` 包存储、配置 schema 和运行审计。
- 完成 React Local 插件管理工作区。

### P3：受控外部扩展

- 仅在明确授权后支持 Python entrypoint 或 MCP server。
- 外部扩展使用独立子进程、超时、资源配额和逐工具权限，不允许 in-process 动态导入。

### P4：学习 Skill 与生态

- 提供学习画像分析、笔记整理、资源卡片、路径复盘等内置 Skill。
- Skill 输出统一转换为结构化内容块、资源引用或学习事件。
- 提供开发模板、示例插件和兼容性检查命令，不提供自动联网安装第三方包。

## 9. 验收标准

1. 未安装或未启用插件时，通用聊天、学习对话、资源库和搜索功能行为不变。
2. 当前 P1/P2 会在前端对高风险 Skill 提示确认，并在后端拒绝未授权权限或工具；服务端已持久化确认与工具运行审计基础记录。
3. Skill 不能读取 API Key，不能直接访问 SQLite、Zvec、DiskCache 或任意文件路径。
4. P2 启用 ZIP/目录安装后，恶意 ZIP、路径穿越包、未知权限包和不兼容版本包不会写入正式目录。
5. 插件禁用或卸载后，聊天、学习画像、资源和审计数据仍可读取。
6. Skill 工具超时或崩溃只影响当前运行；SSE 返回明确失败事件。
7. 普通聊天不使用学习 Skill 的画像上下文；学习 Skill 只能访问当前画像授权数据。
8. P1 React Local 可完成 Skill 选择和权限确认提示；P2 再完成插件安装、授权、启停、配置、升级、卸载和运行审计查看。
9. 插件安装包、配置导出和日志中不得出现 API Key 明文。

## 10. 测试计划

- Manifest/schema 单元测试：必填字段、版本、权限和工具白名单。
- 安全测试：路径穿越、ZIP 炸弹、超大文件、恶意 URL、内网地址和权限越权。
- 契约测试：插件 API、Skill API、SSE 工具事件和结构化输出。
- AgentScope 测试：Skill 匹配、工具拒绝、确认中断、超时、重试和幂等审计。
- 恢复测试：插件升级回滚、禁用/卸载、服务重启和 staging 清理。
- 浏览器测试：桌面和横向平板尺寸下完成插件管理与聊天 Skill 选择；不设置手机端验收项。

## 11. 首期明确不做

- 不支持任意 shell/PowerShell、系统服务、驱动或后台常驻进程。
- 不支持插件自行安装 Python/npm 依赖或修改项目源代码。
- 不支持插件读取其它插件目录、其它画像的私密上下文或原始 API Key。
- 不提供未经审核的远程插件市场；首期只允许本地导入和随项目交付的内置 Skill。
