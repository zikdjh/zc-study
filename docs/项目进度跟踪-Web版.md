# 个性化学习资源多智能体系统 - Web 版进度跟踪文档（独立维护）

> 版本：v1.1-web-progress  
> 日期：2026-08-08  
> 配套实施文档：[项目实施文档-Web版.md](file:///e:/JAVA/work/web/zc/agent/docs/项目实施文档-Web版.md)  
> 适用范围：Web 部署版（profile=dev/prod），第 1–12 周全链路开发进度实时跟踪  
> 状态标记：⬜ 未开始 | 🔄 进行中 | ✅ 已完成 | ⚠️ 有阻塞 | ❌ 已取消/延后

---

## 一、总体进度概览

| 维度 | 计划值 | 当前值 | 完成率 | 状态 |
|-----|-------|-------|-------|-----|
| **总工期** | 12 周（~81.5 PD） | — | — | 🔄 |
| **总里程碑数** | 4（M1-M4）+ 4 Gate 门 | 0 | 0% | ⬜ |
| **总任务数** | ~72 子任务 | 6 完成 | ~8.3% | 🔄 |
| **后端代码交付** | ~300 Java 文件 | 2 配置 yaml + 1 pom + 5 Properties 类 + 1 BackApplication + 2 SPI 接口 + 6 DTO + 3 Entity + 3 Repository + 1 RustfsTemplate + 2 Web Impl + 1 AutoConfiguration + 1 Verifier + 1 Flyway(V1) + 1 Test(23 用例) | — | 🔄 |
| **前端代码交付** | front-nuxt ~110 文件 + front-react ~110 文件 | front-nuxt：1 nuxt.config + 1 login(修复TDesign图标导入) + 1 types(14 接口/9 枚举) + 3 stores(user/permission/admin) + 8 composables + 2 plugins + 1 middleware + 5 admin布局组件 + 1 通用组件(HealthDot) + 19 pages(1 admin dashboard + 17 admin 骨架 + 1 student 兜底) | 约 40 文件 | 🔄 |
| **单测覆盖率目标** | ≥70% | 单元测试 23/23 PASS（RustfsTemplateTest） | — | 🔄 |
| **E2E 测试目标** | 10 学生场景 + 15 管理端场景 100% PASS | — | — | ⬜ |
| **基础设施配置** | 4 设施（PG/Redis/Milvus/RustFS）+ 搜索配置 | 4 设施完成 + RustFS 工具类 23 单测 + 搜索配置迁移DB完成 | 100% | ✅ |

### 1.1 关键里程碑甘特（第 1–12 周）

```
周次    | 1  2  3  4  5  6  7  8  9  10 11 12
--------|---------------------------------------
M1 骨架 | ████████
M2 Agent|    ████████████████
M3 UI   |            ████████████████
M4 验收 |                        ████████████████
Gate 1  |    ✅ (第2周末)
Gate 2  |          ✅ (第4周末)
Gate 3  |                ✅ (第6周末)
Gate 4  |                        ✅ (第8周末)
Gate Web-Done |                                      ✅ (第12周末)
```

### 1.2 里程碑 Gate 门状态

| Gate 门 | 计划达成 | 实际达成 | 状态 | 签发人 | 备注 |
|---------|---------|---------|-----|-------|-----|
| **Gate 1（第 2 周末）** | A0 + A1 完成 + 网关 P0-P4 打通 → 渠道 CRUD 可用 + LLM 单渠道直连通 | — | ⬜ | — | 放行：M1 SPI 骨架 + M2 AgentOrchestrator + ProfileAgent 骨架 |
| **Gate 2（第 4 周末）** | A2 完成 + 网关 P7 亲和性 → 多 Key 切换 + 渠道粘滞生效 | — | ⬜ | — | 放行：M2 DocAgent / MindAgent / QuizAgent |
| **Gate 3（第 6 周末）** | A3 + A4 完成 → 5 类测试工作台 + 自动禁用/恢复 | — | ⬜ | — | 放行：M2 路径规划 + M3 TutorAgent |
| **Gate 4（第 8 周末）** | A5 完成 + 网关 P6 搜索整合 → CrossValidator 双引擎交叉验证 | — | ⬜ | — | 放行：M4 防幻觉三级校验接入 |
| **Gate Web-Done（第 12 周末）** | ① E2E 100% PASS ② 单测 ≥70% ③ tag v1.0.0-web-baseline ④ A8 联调通过 | — | ⬜ | — | **移交本地版适配的唯一凭证，4 项缺一不可** |

---

## 二、统一 API 网关进度跟踪（P0–P9 共 10 阶段 ~33 PD）

> 关键路径：`P0.1 → P0.2 → P0.3 → P3.1 → P4.1 → P4.2 → P5.2 → P5.4 → P6.1 → P7.3`

### 2.1 P0 前置准备（合计 3 PD）

| 任务号 | 工作内容 | 预计 PD | 负责人 | 状态 | 计划周 | 实际完成 | 交付物 | 备注 |
|-------|---------|--------|-------|-----|-------|---------|-------|-----|
| P0.1 | 包结构创建：`com.back.gateway.{adaptor,channel,controller,filter,retry,model}` | 0.5 | 架构师/TL | ⬜ | 第1周 | — | Maven 模块骨架 | — |
| P0.2 | 枚举定义：RelayFormat、ApiType、ServiceGroup、PriorityLevel、KeyStrategy、ChannelStatus、ErrorType（**禁用@Data**） | 1 | 架构师/TL | ⬜ | 第1周 | — | 7 个枚举文件 + 单元测试 | — |
| P0.3 | 数据模型骨架：RelayInfo（请求上下文）、ModelService、ModelKey、ModelAbility、ChannelHealth | 1.5 | 架构师/TL | ⬜ | 第1周 | — | 5 个 DTO/Entity | — |
| **P0 合计** | | **3 PD** | | ⬜ | | | | |

### 2.2 P2 适配器接口（合计 3 PD，P1 转换引擎已删除）

| 任务号 | 工作内容 | 预计 PD | 负责人 | 状态 | 计划周 | 实际完成 | 交付物 | 备注 |
|-------|---------|--------|-------|-----|-------|---------|-------|-----|
| P2.1 | `LlmAdaptor` 接口 + `DefaultOpenAiAdaptor` 默认直传实现 | 1 | 架构师/TL | ⬜ | 第2周 | — | LlmAdaptor.java + DefaultOpenAiAdaptor.java | — |
| P2.2 | Anthropic + Gemini 非 OpenAI 系适配器 | 1.5 | 后端工程师 A | ⬜ | 第2-3周 | — | AnthropicAdaptor.java + GeminiAdaptor.java | — |
| P2.3 | `SearchAdaptor` 接口定义（请求/响应标准化，供交叉验证用） | 0.5 | 架构师/TL | ⬜ | 第2周 | — | SearchAdaptor.java | — |
| **P2 合计** | | **3 PD** | | ⬜ | | | | |

### 2.3 P3 字典表扩展（合计 3 PD）

| 任务号 | 工作内容 | 预计 PD | 负责人 | 状态 | 计划周 | 实际完成 | 交付物 | 备注 |
|-------|---------|--------|-------|-----|-------|---------|-------|-----|
| P3.1 | 渠道选择器 ChannelSelector：优先级分层 + 同层加权随机 + 亲和性跳过；Yaml/Db 双版本实现 | 2 | 架构师/TL | ⬜ | 第2周 | — | ChannelSelector.java + DbChannelSelector | 关键路径节点 |
| P3.2 | `t_model_ability` DDL + Repository + Service 层 | 1 | 后端工程师 A | ⬜ | 第3周 | — | ModelAbility.java + Repository + Service | — |
| **P3 合计** | | **3 PD** | | ⬜ | | | | |

### 2.4 P4 控制器路由（合计 4.5 PD）

| 任务号 | 工作内容 | 预计 PD | 负责人 | 状态 | 计划周 | 实际完成 | 交付物 | 备注 |
|-------|---------|--------|-------|-----|-------|---------|-------|-----|
| P4.1 | FilterChain：DistributeFilter（选渠道）+ TraceFilter（链路追踪）+ 限流 Filter | 1.5 | 架构师/TL | ⬜ | 第2周 | — | 3 个 Filter 注册 | 关键路径节点 |
| P4.2 | GatewayController：统一端点 `/v1/chat/completions` + `/v1/embeddings`；请求组装 → 选渠道 → 调用适配器 | 2 | 架构师/TL | ⬜ | 第2周 | — | GatewayController.java 单测 ≥80% | 关键路径节点；Gate 1 依赖 |
| P4.3 | RelayFormat 标签识别 + 路由分发（预留 OpenAI/Claude/Gemini 入口） | 0.5 | 后端工程师 A | ⬜ | 第3周 | — | RelayFormat 枚举 + 路由分支 | — |
| P4.4 | 统一异常处理 GatewayExceptionHandler：8 类 error_type 标准化映射 HTTP 状态 | 0.5 | 后端工程师 A | ⬜ | 第3周 | — | 全局异常处理器 | — |
| **P4 合计** | | **4.5 PD** | | ⬜ | | | | |

### 2.5 P5 重试与故障转移（合计 6.5 PD）

| 任务号 | 工作内容 | 预计 PD | 负责人 | 状态 | 计划周 | 实际完成 | 交付物 | 备注 |
|-------|---------|--------|-------|-----|-------|---------|-------|-----|
| P5.1 | RetryPolicy 配置类：L1 同层换渠道次数、L2 跨层降级阈值、L3 跨分组开关；指数退避 | 1 | 架构师/TL | ⬜ | 第3周 | — | RetryPolicy.java + 配置参数绑定 | — |
| P5.2 | GatewayController.relay() 改造：三级重试循环 + 失败渠道黑名单（本次请求内） | 2 | 架构师/TL | ⬜ | 第3周 | — | relay() 方法改造 + 20+ 用例单测 | 关键路径节点 |
| P5.3 | 错误分类器：区分 NETWORK/AUTH/RATE_LIMIT/UPSTREAM_ERROR/PROTOCOL_ERROR/TIMEOUT | 1 | 后端工程师 A | ⬜ | 第3-4周 | — | ErrorClassifier.java | — |
| P5.4 | ChannelBanService：连续 3 次失败 → 异步禁用（`DISABLED_AUTO`）+ 写审计 + 发通知；手动恢复 | 2.5 | 后端工程师 A | ⬜ | 第4周 | — | ChannelBanService.java + Scheduler | 关键路径节点 |
| P5.5 | L3 跨分组切换（延后至 P7 后，依赖亲和性成熟） | — | — | ❌ | — | — | 暂不实现 | 预留分支 |
| **P5 合计** | | **6.5 PD** | | ⬜ | | | | |

### 2.6 P6 搜索整合（合计 5.5 PD，**可与 P4 并行**）

| 任务号 | 工作内容 | 预计 PD | 负责人 | 状态 | 计划周 | 实际完成 | 交付物 | 备注 |
|-------|---------|--------|-------|-----|-------|---------|-------|-----|
| P6.1 | 固定搜索供应商目录：AnySearch、Tavily、Exa、Querit、Firecrawl、Doubao、SearXNG；统一 SearchProvider 适配器 | 2.5 | 后端工程师 B | ✅ | 2026-08-18 | 2026-08-18 | `SearchProviderCatalog` + 7 个 Provider | 云供应商使用加密多 Key；SearXNG 为 `http://localhost:8180` 免 Key 服务 |
| P6.2 | 搜索测试复用生产 Provider 链路，输入关键词获取并展示完整结果；统一健康错误分类 | 2 | 后端工程师 B | ✅ | 2026-08-18 | 2026-08-18 | `HealthCheckService` + 管理端 Markdown 结果展示 | 不再使用端口/HEAD 探活 |
| P6.3 | 搜索网关接入统一 GatewayController + SearchApiProperties AGENT_DIRECTED 策略保留 | 1 | 架构师/TL | ⬜ | 第6周 | — | /search 端点 + 路由策略 | Gate 4 依赖 |
| **P6 合计** | | **5.5 PD** | | ⬜ | | | | |

### 2.7 P7 亲和性缓存（合计 4 PD）

| 任务号 | 工作内容 | 预计 PD | 负责人 | 状态 | 计划周 | 实际完成 | 交付物 | 备注 |
|-------|---------|--------|-------|-----|-------|---------|-------|-----|
| P7.1 | AffinityCache 接口 + RedisAffinityCache 实现（Web 版）；key=sessionId → service_code，TTL=affinity_ttl | 1.5 | 架构师/TL | ⬜ | 第4周 | — | AffinityCache.java + RedisAffinityCache | Gate 2 依赖（A2 多 Key） |
| P7.2 | ChannelSelector 改造：命中亲和性则直接返回，未命中才走权重选择；写入缓存时机=首次成功响应 | 1 | 架构师/TL | ⬜ | 第5周 | — | ChannelSelector 增加 affinity 分支 | — |
| P7.3 | 会话/用户双维度 key；失效策略=渠道被禁用时主动 evict；缓存一致性验证 | 1.5 | 架构师/TL | ⬜ | 第5-6周 | — | 集成测试：粘滞验证 + 禁用后 evict 验证 | 关键路径节点 |
| **P7 合计** | | **4 PD** | | ⬜ | | | | |

### 2.8 P8 多 Key 模式（合计 3.5 PD，**可与 P7 并行**）

| 任务号 | 工作内容 | 预计 PD | 负责人 | 状态 | 计划周 | 实际完成 | 交付物 | 备注 |
|-------|---------|--------|-------|-----|-------|---------|-------|-----|
| P8.1 | KeyDispatcher：RANDOM / POLLING 策略；并发安全；单 Key 状态过滤（禁用/配额） | 1.5 | 后端工程师 A | ⬜ | 第5周 | — | KeyDispatcher.java + 单测（3Key×100Req 分布） | — |
| P8.2 | 单 Key fail_count 统计 + 单 Key 自动禁用（不影响同渠道其他 Key） | 1 | 后端工程师 A | ⬜ | 第5-6周 | — | ChannelBanService 增加单 Key 分支 | — |
| P8.3 | 多 Key 接入 GatewayController：选渠道 → 选 Key → 调用 → 失败重试换下一个 Key | 1 | 架构师/TL | ⬜ | 第6周 | — | GatewayController 集成 KeyDispatcher | — |
| **P8 合计** | | **3.5 PD** | | ⬜ | | | | |

### 2.9 P9 剩余适配器（合计 3 PD，**按需接入不阻塞主路径**）

| 任务号 | 工作内容 | 预计 PD | 负责人 | 状态 | 计划周 | 实际完成 | 交付物 | 备注 |
|-------|---------|--------|-------|-----|-------|---------|-------|-----|
| P9.1 | 通义千问/智谱/零一万物/Ollama 按需适配；90% 复用 DefaultOpenAiAdaptor | 2 | 后端工程师 B | ⬜ | 第7-10周 | — | 按需 1~4 个 Adaptor 文件 | 非关键路径 |
| P9.2 | embedding/image/rerank 分组 Adaptor（如果接入） | 1 | 后端工程师 B | ⬜ | 第9-10周 | — | 对应分组 Adaptor | 按需接入 |
| **P9 合计** | | **3 PD** | | ⬜ | | | | |

### 2.10 网关模块整体进度

| 阶段 | 计划 PD | 完成 PD | 进度 | 状态 |
|-----|---------|---------|-----|-----|
| P0 前置准备 | 3 | 0 | 0% | ⬜ |
| P2 适配器接口 | 3 | 0 | 0% | ⬜ |
| P3 字典表扩展 | 3 | 0 | 0% | ⬜ |
| P4 控制器路由 | 4.5 | 0 | 0% | ⬜ |
| P5 重试与故障转移 | 6.5 | 0 | 0% | ⬜ |
| P6 搜索整合 | 5.5 | 0 | 0% | ⬜ |
| P7 亲和性缓存 | 4 | 0 | 0% | ⬜ |
| P8 多 Key 模式 | 3.5 | 0 | 0% | ⬜ |
| P9 剩余适配器 | 3 | 0 | 0% | ⬜ |
| **网关合计** | **~33 PD** | **0 PD** | **0%** | **⬜** |

---

## 三、管理端实施进度跟踪（A0–A8 共 9 阶段 ~26 PD，**优先实施**）

> 关键路径：`A0 → A1 → A2 → A3 → A4 → A6 → A7 → A8`（~20 PD）

### 3.1 A0 前置准备（3 PD，依赖网关 P0.3）

| 任务号 | 工作内容 | 预计 PD | 负责人 | 状态 | 计划周 | 实际完成 | 交付物 | 备注 |
|-------|---------|--------|-------|-----|-------|---------|-------|-----|
| A0-1 | 权限架构：前端 router.beforeEach + v-perm；后端 FilterChain + @PreAuthorize | 1 | 后端工程师 A + 前端 A | 🔄 | 第1周 | 2026-08-08 (前端部分 ✅；后端 A0-A1 宽松配置已就绪) | 前端：auth.global.ts 路由守卫 + v-perm 指令插件 + usePermission composable + PermissionGuard 组件（3 层权限 前端齐活）；后端：SecurityConfig 已启用 Method Security，当前 `/api/**` 临时放行，A7 收紧为 JWT + 14 权限码 | 前端 4 权限控制物 100% 落地 |
| A0-2 | 管理端 9 张表 DDL（T-10/11/13/14/15 + T-01/16/18/19）Flyway PG 脚本 | 1 | 后端工程师 A | 🔄 | 第1周 | 2026-08-18（V1-V6 已存在） | 已迁移：搜索配置基础表（V1）、健康与审计表（V2）、Provider 元数据与清理（V3-V5）、本地 SearXNG（V6）。其余计划表待补齐 | 当前 schema 以 V1-V6 为准 |
| A0-3 | Admin 登录 + JWT；通用 Layout 组件（AdminLayout/Sidebar/Header/PermissionGuard） | 1 | 前端 A + 后端 A | 🔄 | 第1-2周 | 2026-08-08 (前端部分 ✅) | 前端：4 布局组件 + 登录页(修复TDesign图标导入路径) + 7 模块 18 页面骨架 + 1 仪表盘 Mock + 3 Pinia Store + 8 composable + 8 类错误自诊断；后端 JWT 登录接口待开工 | 前端 A0 骨架 100% 可运行；登录页图标 500 错误已修复 |
| **A0 合计** | | **3 PD** | | 🔄 | | | ~2 PD 完成（前端侧 1.5 PD + 建表 0.5 PD） | Gate 1 基础

### 3.2 A1 模型接入 CRUD（4 PD，依赖 A0 + 网关 P4.2）

| 任务号 | 工作内容 | 预计 PD | 负责人 | 状态 | 计划周 | 实际完成 | 交付物 | 备注 |
|-------|---------|--------|-------|-----|-------|---------|-------|-----|
| A1-1 | 后端：ModelServiceController 6 个 REST（list/read/create/update/delete/toggle） | 1 | 后端工程师 A | ⬜ | 第2周 | — | Controller + Service + Repository | — |
| A1-2 | api_key AES-256-GCM 加密工具类；列表/详情脱敏 `sk-****1234`；编辑空值不修改 | 1 | 后端工程师 A | ⬜ | 第2周 | — | EncryptUtil + 脱敏序列化器 | 抓包无明文 Key |
| A1-3 | 删除二次确认 + 审计切面；唯一性/URL 正则校验 | 0.5 | 后端工程师 A | ⬜ | 第2周 | — | 审计切面 + Validator | — |
| A1-4 | 前端：ModelServiceForm + ModelServiceTable + ModelServiceDetailTabs（4 Tab） | 1 | 前端 A（Vue）+ 前端 B（React） | ⬜ | 第2周 | — | 4 页面 + 3 专用组件 | — |
| A1-5 | 前端：新增/编辑/列表/详情页联调 | 0.5 | 前端 A/B | ⬜ | 第2周 | — | 联调通过 | Gate 1 放行学生端单渠道 |
| **A1 合计** | | **4 PD** | | ⬜ | | | | Gate 1 达成 ✅ 学生端可单渠道直连 LLM |

### 3.3 A2 多 Key 管理（3 PD，依赖 A1 + 网关 P7.1 可并行）

| 任务号 | 工作内容 | 预计 PD | 负责人 | 状态 | 计划周 | 实际完成 | 交付物 | 备注 |
|-------|---------|--------|-------|-----|-------|---------|-------|-----|
| A2-1 | 后端：ModelKeyService（列表/追加/删除/启停/策略 PUT）；单 Key fail_count | 1 | 后端工程师 A | ⬜ | 第3周 | — | ModelKey 相关 5 文件 | — |
| A2-2 | 删除 Key 二次确认；KeyDispatcher 接入 ChannelSelector | 0.5 | 后端工程师 A | ⬜ | 第3周 | — | — | — |
| A2-3 | 前端：KeyManagerModal 弹窗 + KeyListCard 脱敏卡（配额进度条） | 1 | 前端 A/B | ⬜ | 第3-4周 | — | 2 专用组件 | — |
| A2-4 | 策略切换 RANDOM/POLLING 单选项；追加 Key 多行粘贴逐行去重 | 0.5 | 前端 A/B | ⬜ | 第4周 | — | — | 验证：3Key×100Req 分布符合策略 |
| **A2 合计** | | **3 PD** | | ⬜ | | | | Gate 2 达成 ✅ 学生端多 Key 高可用生效 |

### 3.4 A3 测试工作台（5 PD，依赖 A2，**与 A4 并行启动**）

| 任务号 | 工作内容 | 预计 PD | 负责人 | 状态 | 计划周 | 实际完成 | 交付物 | 备注 |
|-------|---------|--------|-------|-----|-------|---------|-------|-----|
| A3-1 | 后端：TestController 8 接口（T1连通性/T2鉴权/T3模型/T4协议/T5多Key/批量/任务进度/历史） | 2 | 后端工程师 A | ⬜ | 第5周 | — | 8 接口 + TestTask 异步 Service | T3 LLM max_tokens=1 配额保护 |
| A3-2 | 后端：T4 协议兼容测试（入口O→上游A/G schema校验）；批量测试异步线程池 | 1 | 后端工程师 A | ⬜ | 第5周 | — | — | Search num=1 测试 |
| A3-3 | 前端：TestWorkbench 主组件 + TestResultCard（T1~T5 PASS/FAIL卡片） | 1 | 前端 A/B | ⬜ | 第5-6周 | — | 工作台 + 批量 + 任务详情 + 历史 4 页面 | — |
| A3-4 | 前端：BatchTestPanel（并发度 1-10 滑块）+ ProgressSteps + LogViewer | 1 | 前端 A/B | ⬜ | 第6周 | — | — | — |
| **A3 合计** | | **5 PD** | | ⬜ | | | | ✅ 学生端 Agent 上线前可一键自检渠道可用性 |

### 3.5 A4 健康监控（3 PD，**与 A3 并行启动**，依赖 A1 完成）

| 任务号 | 工作内容 | 预计 PD | 负责人 | 状态 | 计划周 | 实际完成 | 交付物 | 备注 |
|-------|---------|--------|-------|-----|-------|---------|-------|-----|
| A4-1 | 后端：ChannelHealthScheduler（每10分钟、线程池=5并发） | 0.5 | 后端工程师 A | ⬜ | 第5周 | — | Scheduler 定时任务 | 独立表 t_channel_health |
| A4-2 | 后端：ChannelBanService 异步禁用（连续3次FAIL→DISABLED_AUTO+审计+通知）；手动恢复 | 1.5 | 后端工程师 A | ⬜ | 第5-6周 | — | BanService + 3 Health 接口 | mock 3 次失败→自动禁用 |
| A4-3 | 前端：HealthDashboard 状态灯矩阵 + 折线图/饼图；HealthTimeline 最近 5 次时间轴 | 0.7 | 前端 A/B | ⬜ | 第6周 | — | 看板 + 详情页 | — |
| A4-4 | 前端：健康详情页（失败请求展开 Headers+Body前2KB + 手动恢复按钮） | 0.3 | 前端 A/B | ⬜ | 第6周 | — | — | — |
| **A4 合计** | | **3 PD** | | ⬜ | | | | Gate 3 达成 ✅ 学生端生产级稳定运行 |

### 3.6 A5 搜索网关配置（2 PD，依赖 A3/A4 + 网关 P6.3）

| 任务号 | 工作内容 | 预计 PD | 负责人 | 状态 | 计划周 | 实际完成 | 交付物 | 备注 |
|-------|---------|--------|-------|-----|-------|---------|-------|-----|
| A5-1 | 后端：固定 7 供应商目录与配置读取；AGENT_DIRECTED 路由策略说明；交叉验证参数 | 1 | 后端工程师 B | ✅ | 2026-08-18 | 2026-08-18 | `SearchProviderCatalog` + `SearchAdminController` | 云供应商多 Key 加密；SearXNG 免 Key |
| A5-2 | 前端：SearchEngineCard 4 卡片 + CrossValidateSettings 参数表单；测试按钮 | 1 | 前端 A/B | ⬜ | 第7-8周 | — | 2 专用组件 | Gate 4 依赖 |
| **A5 合计** | | **2 PD** | | ⬜ | | | | Gate 4 达成 ✅ 学生端防幻觉交叉验证生效 |

### 3.7 A6 系统管理（3 PD，**A1 后全程并行独立模块**）

| 任务号 | 工作内容 | 预计 PD | 负责人 | 状态 | 计划周 | 实际完成 | 交付物 | 备注 |
|-------|---------|--------|-------|-----|-------|---------|-------|-----|
| A6-1 | 后端：UserController（list/role 调整）；AuditLogController（list/详情） | 1 | 后端工程师 A | ⬜ | 第3-6周（任意时间） | — | 2 Controller | 独立模块，无业务依赖 |
| A6-2 | 后端：before/after_snapshot JSON 脱敏序列化器 | 0.5 | 后端工程师 A | ⬜ | 第3-6周 | — | 1 序列化器 | — |
| A6-3 | 前端：UserRoleTable + AuditLogTable + JsonDiffViewer + PermissionMatrix + ConfirmDialog | 1.5 | 前端 A/B | ⬜ | 第4-8周 | — | 5 通用/专用组件 | — |
| **A6 合计** | | **3 PD** | | ⬜ | | | | — |

### 3.8 A7 权限落地（Web 版专用，1.5 PD，依赖 A6 完成后）

| 任务号 | 工作内容 | 预计 PD | 负责人 | 状态 | 计划周 | 实际完成 | 交付物 | 备注 |
|-------|---------|--------|-------|-----|-------|---------|-------|-----|
| A7-1 | 后端：14 三段式权限码 + t_role_permission 初始化 SQL；`@PreAuthorize` 贴齐 30+ 管理端端点 | 1 | 后端工程师 A | ⬜ | 第9周 | — | 初始化 SQL + 注解全贴 | 移除权限码→后端 403 |
| A7-2 | 前端：Nuxt 版 `v-perm` 指令 + usePermission composable；React 版 `<PermGuard>` HOC + 同名 Hook | 0.5 | 前端 A/B | ⬜ | 第9周 | — | v-perm/PermGuard + Web 版路由守卫 | 入口菜单按 role 动态隐藏 |
| **A7 合计** | | **1.5 PD** | | ⬜ | | | | ✅ 管理端交付验收（Web 版 FR-6 权限 100%） |

### 3.9 A8 联调 + 文档（Web 版专用，3 PD，收尾阶段）

| 任务号 | 工作内容 | 预计 PD | 负责人 | 状态 | 计划周 | 实际完成 | 交付物 | 备注 |
|-------|---------|--------|-------|-----|-------|---------|-------|-----|
| A8-1 | Web 版全链路联调：新增渠道→T1~T5 一键测试→启用→健康检测→mock 3 次失败→自动禁用→告警→手动恢复 | 1 | 后端工程师 A + 测试 | ⬜ | 第11-12周 | — | Web 版联调测试报告 | Gate Web-Done 条件 ④ |
| A8-2 | 8 类错误自诊断 useErrorDiagnosis → 排障建议卡片 | 0.5 | 前端 A/B | ⬜ | 第11周 | — | 8 类错误→对应建议卡 | — |
| A8-3 | 管理端 Web 版用户手册；5 类测试用例文档 | 1 | 后端工程师 A | ⬜ | 第12周 | — | 操作手册 PDF + 测试用例文档 | — |
| A8-4 | 3min 管理端演示视频（Web 版） | 0.5 | 前端 A + 后端 A | ⬜ | 第12周 | — | 3min 演示视频 | — |
| **A8 合计** | | **3 PD** | | ⬜ | | | | ✅ 管理端 FR-6 整体验收（配合 M4 打 Gate Web-Done） |

### 3.10 管理端整体进度与验收指标

| 阶段 | 计划 PD | 完成 PD | 进度 | 状态 |
|-----|---------|---------|-----|-----|
| A0 前置准备 | 3 | 2 | ~67% | 🔄 |
| A1 模型接入 CRUD | 4 | 0 | 0% | ⬜ |
| A2 多 Key 管理 | 3 | 0 | 0% | ⬜ |
| A3 测试工作台 | 5 | 0 | 0% | ⬜ |
| A4 健康监控 | 3 | 0 | 0% | ⬜ |
| A5 搜索网关配置 | 2 | 0 | 0% | ⬜ |
| A6 系统管理 | 3 | 0 | 0% | ⬜ |
| A7 权限落地（Web） | 1.5 | 0.5 | 33% | 🔄 |
| A8 联调+文档（Web） | 3 | 0 | 0% | ⬜ |
| **管理端合计** | **~26 PD** | **2.5 PD** | **~9.6%** | **🔄** |

| 关键交付指标 | 验收值 | 当前状态 | 验证方法 |
|-------------|-------|---------|---------|
| 后端 API 数 | 30+ 专用端点 | ⬜ | 对照 §8.2 逐项核对 |
| 前端页面数 | 18 页面 + 27 组件 | 19/18 页面（7骨架+1仪表盘+1学生兜底）+ 6/27 组件（4布局+PageSkeleton+HealthDot） | 对照 §7.2/§7.3 逐项 |
| 权限码覆盖率 | 14/14 三段式 100% | Mock 按角色分配已接入，接口联调待后端完成 | 移除权限→接口 403 |
| 5 类测试单测 | 100% 通过 | ⬜ | T1~T5 各 5+ 用例 |
| Key 加密强度 | AES-256-GCM；返回脱敏 sk-****1234 | 前端 useDesensitize 脱敏工具已就位（maskKey/isUnchanged） | DB 验证 ENC: 前缀；抓包无明文 |
| 自动禁用触发 | 连续 3 次 FAIL→DISABLED_AUTO | ⬜ | mock 3 次→验证状态+审计 |
| 错误自诊断 | 8 类错误→对应排障卡片 | ✅ 8 类全部映射完成（useErrorDiagnosis） | mock 各错误码→诊断信息+建议 |

---

## 四、学生端业务模块进度跟踪（M1–M4 共 4 里程碑）

### 4.1 M1 基础骨架（~6.5 PD，第 1–2 周，与管理端 A0/A1 并行）

| 任务号 | 工作内容 | 预计 PD | 负责人 | 状态 | 计划周 | 实际完成 | 交付物 | 备注 |
|-------|---------|--------|-------|-----|-------|---------|-------|-----|
| M1-01 | Maven 多模块搭建：back/{common,gateway,profile,resource,path,tutor,assessment,admin,infra} + `@Profile` 切换骨架 | 1 | 架构师/TL | ⬜ | 第1周 | — | pom.xml 多模块继承 | — |
| M1-02 | 6 个 SPI 接口定义 + **Web 版 Impl 完成**（Milvus/RustFS/Redis/DbModelConfig/DbSearchConfig/JWT）；本地版 Impl 延后至 M5（已从本阶段移除） | 2 | 架构师/TL + 后端 B | 🔄 | 第1-2周 | — | 6 个 SPI 接口 + 6 Web Impl | **FileStorageService 子任务完成**（1 SPI+4 DTO+1 Template+1 Web Impl+1 AutoConfig+23 UT ✅）；**SearchConfigService 子任务完成**（1 SPI+2 DTO+3 Entity+3 Repository+1 Web Impl+1 Verifier+1 Flyway V1 ✅）；剩余 Milvus/Redis/DbModelConfig/JWT 4 个子任务待启动 |
| M1-03 | 配置文件：application.yaml（公共）+ application-dev.yaml（PG/Redis/Milvus/DB/JWT 完整）；**5 个 @ConfigurationProperties 配置类 + @ConfigurationPropertiesScan 激活**（SearchProperties 已删除，搜索配置迁移 DB） | 1.5 | 架构师/TL | ✅ | 第2周 | 2026-08-08 | 2 yaml + pom.xml Milvus SDK + 5 Properties.java + BackApplication 增强（移除 WebJpaConfig @Profile 条件） | **硬约束 6/6 合规，Maven BUILD SUCCESS，配置类编译 0 错误；搜索 YAML→DB 迁移完成；application-local.yaml 已删除** |
| M1-04 | 数据库初始化：Flyway **PG 版**脚本（T-01~T-09 业务表 + T-17 t_task 长任务表）+ schema=agent-study 配置 | 1.5 | 后端工程师 B | 🔄 | 第2周 | 2026-08-18（V1-V6 已存在） | 当前迁移已覆盖搜索配置、健康与审计表以及固定供应商目录；业务表及 `t_task` 仍待创建 | 仅 PostgreSQL 方言；当前 schema 以 V1-V6 为准 |
| M1-05 | 后端 profile=dev 启动冒烟；网关可透传 LLM 请求 | 0.5 | 架构师/TL | ⬜ | 第2周末 | — | 启动日志无报错；LLM 透传成功 | Gate 1 配合项 |
| **M1 合计** | | **~6.5 PD** | | 🔄 | | | | ~3.5 PD 完成（M1-03 ✅ + M1-02 RustFS+SearchConfig 2 子任务 ✅ + M1-04 V1 ✅） |

### 4.2 M2 核心 Agent（~36 PD，第 3–6 周，按 Gate 1 / Gate 2 分批次启动）

| 任务号 | 工作内容 | 预计 PD | 前置 Gate | 负责人 | 状态 | 计划周 | 实际完成 | 交付物 | 备注 |
|-------|---------|--------|---------|-------|-----|-------|---------|-------|-----|
| M2-01 | AgentScope 集成：AgentOrchestrator 编排引擎；任务分解/分派/汇总/上下文传递 | 3 | Gate 1 | 后端工程师 B | ⬜ | 第3周 | — | AgentOrchestrator.java | Gate 1 放行后启动 |
| M2-02 | 画像 Agent（ProfileAgent）：8 维度槽位填充 Prompt；画像冲突检测；画像版本化快照 | 4 | Gate 1 | 后端工程师 B | ⬜ | 第3-4周 | — | ProfileAgent.java + 8 维度单测 | — |
| M2-03 | t_student_profile 表 + Repository + Service；画像向量写入 student_profile_vec（Milvus，1024 维） | 2 | Gate 1 | 后端工程师 B | ⬜ | 第3周 | — | StudentProfile 相关 5 文件 | — |
| M2-04 | DocAgent：大纲生成 → 搜索素材（Gate 1 单引擎，Gate 4 升级交叉验证）→ 流式 SSE 内容生成 → 事实一致性自检 → 敏感过滤 | 3.5 | Gate 1 | 后端工程师 B | ⬜ | 第3-4周 | — | DocAgent.java + 防幻觉管道（Gate 4 升级） | — |
| M2-05 | MindAgent + QuizAgent + ReadingAgent + CodeAgent（**4 个可并行开发，省 ~6 PD**） | 各 3 PD = 12 | Gate 2 | 后端工程师 B + 临时支援 | ⬜ | 第4-5周 | — | 4 个 Agent 类 + 资源表写入 | 4 人并行最佳 |
| M2-06 | t_resource 表 + ResourceService；hallucination_score 字段预留；文件 SPI 落 RustFS | 2 | Gate 1 | 后端工程师 B | ⬜ | 第3周 | — | Resource 相关 5 文件 | — |
| M2-07 | 知识图谱构建：先修关系边；知识节点嵌入 knowledge_point_vec | 2 | Gate 1 | 后端工程师 B | ⬜ | 第4周 | — | KnowledgeGraphService.java | — |
| M2-08 | 路径规划算法三层：Layer1 图谱约束 → Layer2 画像相似学生匹配 → Layer3 DQN 精排（简化版：规则+启发式） | 4 | Gate 2 | 后端工程师 B | ⬜ | 第5-6周 | — | PathPlannerService.java | Gate 2 放行后启动 |
| M2-09 | t_learning_path + t_path_node 表；学习路径 Service；资源推送触发条件表实现（4 种事件） | 2 | Gate 2 | 后端工程师 B | ⬜ | 第5-6周 | — | LearningPath 相关 6 文件 | — |
| M2-10 | t_quiz_question 表 + QuizService（题库 CRUD + 组卷） | 1.5 | Gate 2 | 后端工程师 B | ⬜ | 第6周 | — | Quiz 相关 4 文件 | — |
| **M2 合计** | | **~36 PD** | | | ⬜ | | | | 5 Agent 并行省 ~6 PD |

### 4.3 M3 加分项 + 全量 UI（~29 PD，第 7–10 周，Gate 3 后全面启动）

| 任务号 | 工作内容 | 预计 PD | 前置 Gate | 负责人 | 状态 | 计划周 | 实际完成 | 交付物 | 备注 |
|-------|---------|--------|---------|-------|-----|-------|---------|-------|-----|
| M3-01 | TutorAgent：4 类问题策略（概念/计算/代码/解题）；苏格拉底式引导（提示→分步→解析） | 4 | Gate 3 | 后端工程师 B | ⬜ | 第7周 | — | TutorAgent.java | — |
| M3-02 | 图解生成：SVG 流程图/对比图生成（LLM 输出 Mermaid → 渲染 SVG） | 2 | Gate 3 | 后端工程师 B | ⬜ | 第7-8周 | — | DiagramGenerator.java | — |
| M3-03 | t_tutor_session 表 + TutorService；辅导对话持久化（PG） | 1 | Gate 3 | 后端工程师 B | ⬜ | 第7周 | — | Tutor 相关 4 文件 | — |
| M3-04 | AssessmentEngine：5 维度加权评分（知识掌握35%+行为25%+资源利用15%+能力迁移20%+情感5%） | 3.5 | Gate 3 | 后端工程师 B | ⬜ | 第8-9周 | — | AssessmentEngine.java | — |
| M3-05 | 薄弱点识别 + 学习方案优化器（3 种调整：路径插入补强节点/资源比例调整/节奏调整） | 2 | Gate 3 | 后端工程师 B | ⬜ | 第9周 | — | LearningOptimizer.java | — |
| M3-06 | t_assessment_report + t_quiz_submission 表；评估报告 Service（PG） | 1.5 | Gate 3 | 后端工程师 B | ⬜ | 第8周 | — | Assessment 相关 5 文件 | — |
| M3-07 | **学生端 Nuxt + React 各 19 页面**：画像对话+展示(2)、资源生成+详情+列表(3)、路径+节点(2)、辅导(1)、评估+答题(2) + 9 辅助页 | 15 | M2 Agent 类完成即可并行 UI | 前端 A（Nuxt 19页）+ 前端 B（React 19页） | ⬜ | 第7-10周 | — | 见 §7.1 清单 | **仅 Web 版联调** |
| **M3 合计** | | **~29 PD** | | | ⬜ | | | | — |

### 4.4 M4 Web 版端到端验收（~23.5 PD，第 11–12 周，Gate 4 后启动，**仅 profile=dev/prod**）

> **铁律**：本阶段严禁启动任何本地版工作。

| 任务号 | 工作内容 | 预计 PD | 前置 Gate | 负责人 | 状态 | 计划周 | 实际完成 | 交付物 | 备注 |
|-------|---------|--------|---------|-------|-----|-------|---------|-------|-----|
| M4-01 | 防幻觉第一关：CrossValidator 双引擎交叉验证接入 DocAgent/ReadingAgent 流水线 | 2 | Gate 4 | 后端工程师 A | ⬜ | 第11周 | — | DocAgent/ReadingAgent 改造接入交叉验证 | — |
| M4-02 | 防幻觉第二关：LLM 事实一致性自检 Prompt；置信度 0.9 阈值；<0.7 段落丢弃；0.7-0.9 重生成 | 2 | Gate 4 | 后端工程师 A | ⬜ | 第11周 | — | HallucinationChecker.java | — |
| M4-03 | 防幻觉第三关：学生端「内容有误」举报按钮 → 管理端审核 → SFT 样本入库 | 1.5 | A6 审计日志 | 后端工程师 A | ⬜ | 第11周 | — | ReportController + Audit | — |
| M4-04 | 内容安全过滤管道：AC 自动机敏感词（三级策略：提示/替换/拦截）+ 安全分类器阈值 0.85 | 2.5 | Gate 1 | 后端工程师 A | ⬜ | 第11周 | — | ContentSafetyPipeline.java | — |
| M4-05 | 性能优化：亲和性缓存命中调优；流式 SSE 首 Token 优化；预计算热门评估维度；长任务断点续传 t_task 表 | 4 | P7/P8 网关完成 | 后端工程师 B | ⬜ | 第11-12周 | — | 性能测试报告 + t_task 实现 | — |
| M4-06 | **Web 版端到端测试**：学生端全链路（画像→5资源→路径→辅导→评估）；管理端全链路；8 类错误自诊断验证 | 6 | A8 联调完成 | 测试工程师 + 全员 | ⬜ | 第12周 | — | **Web 版 E2E 测试报告（全部 PASS 才可进入本地版阶段）** | Gate Web-Done 条件 ① |
| M4-07 | 代码质量：单测覆盖率 ≥70%；Checkstyle/SpotBugs；GitFlow release 分支打基线 tag `v1.0.0-web-baseline` | 3 | M4-06 全部通过 | 架构师/TL + 测试 | ⬜ | 第12周末 | — | 覆盖率报告 + release 分支 + 基线 tag（**本地版阶段启动唯一凭证**） | Gate Web-Done 条件 ②③ |
| M4-08 | Web 版文档：README + Web 部署手册 + 管理端操作手册 + 5min 演示视频 | 2.5 | M4-06 全部通过 | 后端工程师 A + 前端 A | ⬜ | 第12周 | — | docs/ 目录 Web 版文档 | — |
| **M4 合计（到达 Gate Web-Done ✅）** | | **~23.5 PD** | | | ⬜ | | | | — |

### 4.5 学生端整体进度

| 里程碑 | 计划 PD | 完成 PD | 进度 | 状态 |
|-------|---------|---------|-----|-----|
| M1 基础骨架 | 6.5 | 3.5 | ~54% | 🔄 |
| M2 核心 Agent | 36 | 0 | 0% | ⬜ |
| M3 加分项 + 全量 UI | 29 | 0 | 0% | ⬜ |
| M4 Web 版验收 | 23.5 | 0 | 0% | ⬜ |
| **学生端合计** | **~95 PD** | **3.5 PD** | **~3.7%** | **🔄** |

---

## 四点五、基础设施配置专项进度跟踪（独立任务，M1-03 已并入 M1 骨架统计）

> **完成时间**：2026-08-07  
> **配置文件路径**：[application.yaml](file:///e:/JAVA/work/web/zc/agent/back/src/main/resources/application.yaml) + [application-dev.yaml](file:///e:/JAVA/work/web/zc/agent/back/src/main/resources/application-dev.yaml)  
> **代码变更**：[pom.xml](file:///e:/JAVA/work/web/zc/agent/back/pom.xml#L84-L89)（新增 Milvus SDK 2.5.4 依赖）

### 4.5.1 各设施配置状态

| 设施 | 版本 | 配置项 | 配置文件位置 | 状态 | 实际完成 | 验证结果 |
|-----|------|-------|------------|-----|---------|---------|
| **PostgreSQL 18** | 18 | 数据库=zc，schema=agent-study，账号=zc0501，Hikari 池，`spring.jpa.properties.hibernate.default_schema` | application-dev.yaml `spring.datasource.*` + `spring.jpa.properties.hibernate.*` | ✅ | 2026-08-07 | 硬约束合规 ✓ |
| **Redis (Lettuce)** | Latest | host=localhost，port=6379，无账密，DB=0，`spring.data.redis.lettuce.shutdown-timeout=200ms` | application-dev.yaml `spring.data.redis.*` | ✅ | 2026-08-07 | 硬约束合规 ✓ |
| **Milvus 向量库** | 3.x | 宿主机 `localhost:19612` → 容器 `19530`，3 Collection，IVF_FLAT+COSINE，nlist=1024，nprobe=16，dim=1024 | application-dev.yaml `app.milvus.*` | ✅ | 2026-08-08 | 当前容器映射已核对；pom 依赖已加 ✓ |
| **RustFS (S3 兼容)** | Latest | S3 宿主机 `localhost:9100` → 容器 `9000`，控制台 `localhost:9101` → `9001`，账号/密码不变，path-style=true，7 Bucket 预分配 | application-dev.yaml `app.storage.rustfs.*` | ✅ | 2026-08-08 | 当前容器映射已核对；工具类交付完成 ✓ |
| **JWT / Jackson 3** | — | JWT 密钥环境变量注入；Jackson 3 不配置 WRITE_DATES_AS_TIMESTAMPS；server.port=8080，context-path=/api | application.yaml 公共部分 | ✅ | 2026-08-07 | 硬约束合规 ✓ |
| **搜索 API / 健康检查** | — | AGENT_DIRECTED 路由，CrossValidator 阈值 0.92；10min/并发5/3次失败自动禁用；LLM ping max_tokens=1，Search num=1 | application-dev.yaml `app.search.*` + `app.health.*` | ✅ | 2026-08-07 | 配额保护硬约束 ✓ |

### 4.5.2 硬约束合规检查清单（全通过 ✅ 6/6）

| 编号 | 硬约束项 | 要求 | 实际配置 | 状态 |
|-----|--------|------|---------|-----|
| 1 | Hibernate Schema 配置方式 | `spring.jpa.properties.hibernate.default_schema` | `default_schema: agent-study`（在 `spring.jpa.properties.hibernate` 下） | ✅ |
| 2 | Redis Lettuce 关闭超时 | `spring.data.redis.lettuce.shutdown-timeout` 顶层属性 | `shutdown-timeout: 200ms`（非嵌套 `shutdown.timeout`） | ✅ |
| 3 | Jackson 3 兼容性 | 不配置 `WRITE_DATES_AS_TIMESTAMPS`（Jackson 3 已删除） | 仅保留 `default-property-inclusion` + `time-zone` | ✅ |
| 4 | API Key 注入方式 | 全部通过环境变量，严禁硬编码 | 所有敏感字段均 `${ENV_VAR:default-dev-value}` 形式，生产可覆盖 | ✅ |
| 5 | 向量维度统一 | 统一 1024 维 | `app.milvus.vector-dim: 1024` + `app.common.vector-dim: 1024` | ✅ |
| 6 | 测试配额保护 | LLM ping max_tokens=1，Search test num=1 | `app.health.llm-ping-max-tokens: 1` + `app.health.search-test-num: 1` | ✅ |

### 4.5.3 环境变量注入参考（本地开发可直接用默认值，生产必须覆盖）

```powershell
# PowerShell 生产环境设置示例（严禁写入 Git）
$env:PG_PASSWORD="your-prod-password"
$env:APP_JWT_SECRET="32+bytes-random-secret-here"
$env:RUSTFS_SECRET_KEY="your-prod-secret-key"
$env:ANYSEARCH_API_KEY="sk-prod-xxx"
# ... 其他搜索引擎密钥按需设置
```

### 4.5.4 编译与基础验证结果

```
执行命令：cd back; .\mvnw.cmd clean compile -DskipTests -U
结果：BUILD SUCCESS（exit code 0，约 14.9s 完成依赖下载与编译）
依赖验证：Milvus SDK 2.5.4 / AWS SDK S3 v2.47.5 / java-jwt 4.6.0 / AgentScope 2.0.0 全部解析成功
源文件：编译 7 个 Java 源文件（BackApplication + 6 个 Properties 配置类），全部 0 error 0 warning（除 Lombok Unsafe 已知警告）
YAML 语法：Spring Boot 配置文件由 Spring Boot 自身解析，无 SnakeYAML 语法错误
下一步验证：启动冒烟测试（M1-05），连接实际 PG/Redis/Milvus/RustFS 实例联通性验证
```

### 4.5.5 RustFS 工具类专项验证（2026-08-07，M1-02 子任务）

> **代码路径**：
> - SPI 接口：[FileStorageService.java](file:///e:/JAVA/work/web/zc/agent/back/src/main/java/com/back/storage/domain/port/FileStorageService.java)
> - 4 DTO：[dto 目录](file:///e:/JAVA/work/web/zc/agent/back/src/main/java/com/back/storage/domain/model)
> - 核心 Template：[RustfsTemplate.java](file:///e:/JAVA/work/web/zc/agent/back/src/main/java/com/back/storage/infrastructure/rustfs/RustfsTemplate.java)（~420 行）
> - Web Impl：[RustFSFileStorageServiceImpl.java](file:///e:/JAVA/work/web/zc/agent/back/src/main/java/com/back/storage/infrastructure/rustfs/RustFSFileStorageServiceImpl.java)
> - 自动配置：[RustfsAutoConfiguration.java](file:///e:/JAVA/work/web/zc/agent/back/src/main/java/com/back/storage/infrastructure/config/RustfsAutoConfiguration.java)
> - 单元测试：[RustfsTemplateTest.java](file:///e:/JAVA/work/web/zc/agent/back/src/test/java/com/back/infra/storage/rustfs/RustfsTemplateTest.java)（23 用例）

```
✅ Maven 依赖新增（pom.xml，同版本 2.47.5，避免 SDK 内部冲突）：
   - software.amazon.awssdk:s3-transfer-manager:2.47.5
   - software.amazon.awssdk:url-connection-client:2.47.5
   - software.amazon.awssdk:apache-client:2.47.5

✅ 编译验证：
   命令：mvnw clean compile -DskipTests
   结果：BUILD SUCCESS（编译 15 个源文件，0 错误）
   Maven 编译目标：Java 21（pom.xml `java.version=21`）

✅ 单元测试（Mockito 模拟 S3Client，零依赖真实 RustFS，离线可跑）：
   命令：mvnw test -Dtest=RustfsTemplateTest -DfailIfNoTests=false
   结果：Tests run: 23, Failures: 0, Errors: 0, Skipped: 0
   覆盖矩阵（23 用例 = 桶 5 + 简单上传下载 8 + 分片上传 6 + 预签名 2 + fileUrl 1 + 分页 listParts 合并）：
     · 桶：bucketExists(T/F)/createBucket(新建+冲突)/deleteBucket/listBuckets
     · 简单：uploadBytes/uploadStream/download(命中+NoSuchKey→null)/downloadRange(断点续下载)
     · 分片：init/uploadPart/complete(2 parts, 自动排序)/abort/listParts(无分页+分页续取)
     · 预签名：generatePresignedUploadUrl / generatePresignedDownloadUrl（返回合法 URL 字符串）
     · 兼容：path-style-access=true 时 fileUrl 格式 = http://endpoint/bucket/key

✅ 双版本隔离验证：
   · RustfsAutoConfiguration：@ConditionalOnProperty(type=rustfs) + @ConditionalOnExpression(!local)
   · RustFSFileStorageServiceImpl：@Service @Primary @Profile("!local")
   · profile=local 时 Spring Context 不会实例化上述 Bean，完全不污染本地版

✅ 4 项硬约束专项核对：
   1. @Profile("!local") 隔离 ✓（本地版阶段此实现类不加载）
   2. 密钥零硬编码 ✓（全部经 StorageProperties 读 YAML + 环境变量注入）
   3. 7 Bucket 自动创建 ✓（启动时遍历 storage.rustfs.buckets，排除 resource-video 视频桶）
   4. InputStream 用完关闭提示 ✓（StorageDownloadResult 类注释明确标注，避免连接泄漏）

✅ 下一步联通性冒烟（需本地 RustFS 实例启动，M1-05 任务覆盖）：
   · 真实 RustFS 启动后，调 bucketExists("resource-doc") 验证联通
   · 上传 1MB 小文件（简单上传）+ 下载（完整 + Range 两种）
   · 10MB 文件分片上传（3 个分片，每个 5MB，8MB align 最佳实践）后 complete 后 verify
   · 断点续传：模拟上传 2 分片后中断，listUploadedParts 取回 [1,2]，跳过传 part3，验证最终 eTag
   · 生成预签名 URL，用 curl 直接 PUT/GET 验证 RustFS 侧接受
```

### 4.5.6 配置类交付清单（@ConfigurationProperties，2026-08-08 更新 ✅）

| 类名 | 文件路径 | prefix | 内嵌静态类 | 工程约束合规 |
|-----|---------|--------|----------|------------|
| JwtProperties | [JwtProperties.java](file:///e:/JAVA/work/web/zc/agent/back/src/main/java/com/back/config/properties/JwtProperties.java) | `app.jwt` | — | 包装类型 ✓ / @Data ✓ |
| CommonProperties | [CommonProperties.java](file:///e:/JAVA/work/web/zc/agent/back/src/main/java/com/back/config/properties/CommonProperties.java) | `app.common` | — | 包装类型 ✓ / @Data ✓ |
| MilvusProperties | [MilvusProperties.java](file:///e:/JAVA/work/web/zc/agent/back/src/main/java/com/back/config/properties/MilvusProperties.java) | `app.milvus` | `Collection`（3 字段） | 包装类型 ✓ / @Data ✓ |
| StorageProperties | [StorageProperties.java](file:///e:/JAVA/work/web/zc/agent/back/src/main/java/com/back/config/properties/StorageProperties.java) | `app.storage` | `Rustfs`（6 字段，含 buckets Map） | 包装类型 ✓ / @Data ✓ |
| HealthProperties | [HealthProperties.java](file:///e:/JAVA/work/web/zc/agent/back/src/main/java/com/back/config/properties/HealthProperties.java) | `app.health` | — | 包装类型 ✓ / @Data ✓ |
| 激活注解 | [BackApplication.java](file:///e:/JAVA/work/web/zc/agent/back/src/main/java/com/back/BackApplication.java) | `@ConfigurationPropertiesScan` + `@EnableJpaRepositories` + `@EnableJpaAuditing` | 扫描包 `com.back.config.properties`；JPA 注解已移除 @Profile 条件，无条件激活 | — |
| **变更记录** | **2026-08-08：SearchProperties 已删除**（搜索配置迁移至 t_model_service + t_search_global_config 数据字典）；WebJpaConfig 内部类合并到主类，移除 `@Profile("!local")` 条件 |

### 4.5.7 搜索配置迁移到数据字典专项（2026-08-08 完成 ✅，M1-02 子任务）

> **核心原则**：Web 版 profile=dev/prod 唯一真相源 = PostgreSQL 数据字典；搜索配置不写入 YAML，不由管理员改文件，统一通过管理端 CRUD。
> **代码路径**：
> - SPI 接口：[SearchConfigService.java](file:///e:/JAVA/work/web/zc/agent/back/src/main/java/com/back/search/domain/port/SearchConfigService.java)
> - 2 DTO：[SearchEngineConfig.java](file:///e:/JAVA/work/web/zc/agent/back/src/main/java/com/back/search/domain/model/SearchEngineConfig.java) + [SearchGlobalSettings.java](file:///e:/JAVA/work/web/zc/agent/back/src/main/java/com/back/search/domain/model/SearchGlobalSettings.java)
> - 3 Entity：[ModelService.java](file:///e:/JAVA/work/web/zc/agent/back/src/main/java/com/back/search/domain/model/ModelService.java) + [ModelKey.java](file:///e:/JAVA/work/web/zc/agent/back/src/main/java/com/back/search/domain/model/ModelKey.java) + [SearchGlobalConfig.java](file:///e:/JAVA/work/web/zc/agent/back/src/main/java/com/back/search/domain/model/SearchGlobalConfig.java)
> - 3 Repository：[ModelServiceRepository.java](file:///e:/JAVA/work/web/zc/agent/back/src/main/java/com/back/search/infrastructure/persistence/repository/ModelServiceRepository.java) + [ModelKeyRepository.java](file:///e:/JAVA/work/web/zc/agent/back/src/main/java/com/back/search/infrastructure/persistence/repository/ModelKeyRepository.java) + [SearchGlobalConfigRepository.java](file:///e:/JAVA/work/web/zc/agent/back/src/main/java/com/back/search/infrastructure/persistence/repository/SearchGlobalConfigRepository.java)
> - Web Impl：[DbSearchConfigServiceImpl.java](file:///e:/JAVA/work/web/zc/agent/back/src/main/java/com/back/search/infrastructure/persistence/DbSearchConfigServiceImpl.java)（@Profile 条件已移除，默认实现）
> - 启动校验：[SearchConfigMigrationVerifier.java](file:///e:/JAVA/work/web/zc/agent/back/src/main/java/com/back/config/startup/SearchConfigMigrationVerifier.java)

#### 架构变更：从 YAML 双版本 → DB 单源

| 维度 | 迁移前（2026-08-07） | 迁移后（2026-08-08 ✅） |
|-----|---------------------|----------------------|
| **搜索配置源** | Web 版：app.search.*（YAML）；本地版：同 YAML | **唯一真相源 = DB 数据字典**：`t_model_service`（7 条固定渠道，service_group=SEARCH）+ `t_search_global_config`（单例 id=1，全局参数）+ `t_model_key`（云供应商 api_key_cipher 加密；SearXNG 无 Key） |
| **SearchConfigService 实现** | YamlSearchConfigServiceImpl（@Profile("local")）+ DbSearchConfigServiceImpl（@Profile("!local")） | **单一 DbSearchConfigServiceImpl**（无条件默认实现）；Yaml 实现类已删除 |
| **SearchProperties** | 存在，@ConfigurationProperties(prefix="app.search")，含 4 引擎 Map | **已删除**（搜索配置统一由 DB 数据字典管理，YAML 仅保留说明注释） |
| **@Profile 条件注解** | BackApplication.WebJpaConfig / RustfsAutoConfiguration / RustFSFileStorageServiceImpl / DbSearchConfigServiceImpl 四处使用 `@Profile("!local")` 或 `@Profile("local")` | **全部移除**：BackApplication 合并 WebJpaConfig 注解到主类；Storage 相关 + Search Impl 均无条件激活 |
| **application-local.yaml** | 存在（含搜索 YAML 配置段） | **已删除**（本地版整体延后至 M5，前 12 周不考虑） |

#### 数据模型（3 张表 Flyway V1 交付）

```sql
-- V1__A0_init_model_service_tables.sql
-- T-10 t_model_service：模型/搜索渠道表（21 字段，固定 7 个搜索供应商）
-- T-11 t_model_key：多 Key 明细表（含 api_key_cipher AES-256-GCM 加密字段，ENC: 前缀）
-- T-搜索全局 t_search_global_config：单例表（路由策略/主引擎/交叉验证阈值/投票权重 4 大类参数）
```
固定 7 条搜索渠道（service_group='SEARCH'，protocol=ANYSEARCH/TAVILY/EXA/QUERIT/FIRECRAWL/DOUBAO/SEARXNG）；管理员只为云供应商在管理端填入 Key，SearXNG 直接使用本地端点。

#### 删除文件清单（本地版相关）

| 文件 | 删除原因 |
|-----|---------|
| `back/src/main/resources/application-local.yaml` | 本地版整体延后至 M5，前 12 周不纳入 |
| `back/src/main/java/com/back/config/properties/SearchProperties.java` | 搜索配置迁移 DB，YAML 段废弃 |
| `back/src/main/java/com/back/infra/search/yaml/YamlSearchConfigServiceImpl.java` | YAML 搜索实现类，无存在意义 |

#### 编译与启动验证

```
✅ Maven 编译：mvn clean compile -DskipTests → BUILD SUCCESS（编译 25 个源文件，0 错误）
✅ Maven 编译目标：Java 21（pom.xml `java.version=21`）
✅ 启动校验 Verifier：ApplicationReadyEvent 触发，打印当前配置：
   Profile = dev/prod
   配置实现类 = DbSearchConfigServiceImpl（读 DB 数据字典 ✅）
   固定 7 搜索引擎渠道 = ANYSEARCH + TAVILY + EXA + QUERIT + FIRECRAWL + DOUBAO + SEARXNG
✅ 无遗留 @Profile("local") / @Profile("!local") 注解（grep 搜索 0 命中）
```

---

## 五、前端实施进度跟踪（Web 版先行，front-nuxt / front-react）

### 5.1 学生端 19 页面进度（**仅 Web 版开发联调**）

> Nuxt 版 front-nuxt 用 Vue SFC + Pinia 4；React 版 front-react 用 TSX + valtio 2

| 分类 | 页面路由 | 核心组件/功能 | 开发阶段 | Nuxt 状态 | React 状态 | 负责人 |
|-----|---------|-------------|---------|---------|----------|-------|
| **画像** | `/student/profile/chat` | @tdesign-vue-next/chat 组件；流式 SSE；槽位抽取进度 | M3-07 | ⬜ | ⬜ | 前端 A / B |
| | `/student/profile/view` | ECharts 雷达图（8 维度）；易错点标签云；版本回溯 | M3-07 | ⬜ | ⬜ | 前端 A / B |
| **资源** | `/student/resource/generate` | 类型多选；主题输入；百分比进度条；取消按钮 | M2 完成后即可联调 | ⬜ | ⬜ | 前端 A / B |
| | `/student/resource/:id` | Markdown + KaTeX + Shiki + Markmap + Monaco 运行 | M3-07 | ⬜ | ⬜ | 前端 A / B |
| | `/student/resource/list` | TDesign 卡片网格；筛选/排序/分页 | M3-07 | ⬜ | ⬜ | 前端 A / B |
| **路径** | `/student/path/current` | Mermaid Gantt 图/流程图；节点状态；进度百分比 | M2-08 后 | ⬜ | ⬜ | 前端 A / B |
| | `/student/path/node/:nodeId` | 资源聚合页（5 类型 Tab）+ 浮动 TutorChat + 后测入口 | M3-07 | ⬜ | ⬜ | 前端 A / B |
| **辅导** | `/student/tutor/session/:id` | @tdesign-vue-next/chat 多模态消息；苏格拉底按步骤解锁 | M3-01 后 | ⬜ | ⬜ | 前端 A / B |
| **评估** | `/student/assessment/report` | ECharts 雷达图（5 维度）；薄弱点 Top-N；优化建议卡 + 折线对比 | M3-04 后 | ⬜ | ⬜ | 前端 A / B |
| | `/student/assessment/quiz/:id` | 答题页（选择/填空/简答/编程 Monaco）；即时反馈；错题讲解卡 | M3-07 | ⬜ | ⬜ | 前端 A / B |
| 辅助页(9) | 登录/注册/仪表盘/设置/收藏夹/学习日历/搜索中心/帮助中心/通知中心 | TDesign 常规组件即可 | M3 中后期 | ⬜ | ⬜ | 前端 A / B |
| **学生端合计** | 19 页面 | | | **0/19** | **0/19** | |

### 5.2 前端 27 组件进度（4 布局 + 8 通用 + 15 专用）

| 分类 | 组件名 | 用途 | Nuxt 状态 | React 状态 | 交付阶段 |
|-----|-------|-----|---------|----------|---------|
| **布局(4)** | AdminLayout | 侧边栏+顶栏+内容三栏 | ⬜ | ⬜ | A0 |
| | AdminSidebar | 菜单树 + 折叠 + 权限动态渲染 | ⬜ | ⬜ | A0/A7 |
| | AdminHeader | 头像/通知/退出/版本/帮助 | ⬜ | ⬜ | A0 |
| | PermissionGuard | 路由/元素级权限守卫 | ⬜ | ⬜ | A0/A7 |
| **通用(8)** | DesensitizedInput | Key 脱敏输入（空值不修改） | ⬜ | ⬜ | A1 |
| | ConfirmDialog | 二次确认（删除/禁用，倒计时） | ⬜ | ⬜ | A6 |
| | HealthDot | 健康灯（绿/黄/红/灰） | ⬜ | ⬜ | A4 |
| | ProgressSteps | T1→T5 步骤条，PASS/FAIL | ⬜ | ⬜ | A3 |
| | LogViewer | 请求/响应日志 + 复制按钮 | ⬜ | ⬜ | A3 |
| | JsonDiffViewer | before/after JSON 差异高亮 | ⬜ | ⬜ | A6 |
| | StatusTag | ENABLED/DISABLED_AUTO 状态标签 | ⬜ | ⬜ | A1 |
| | BatchActionBar | 批量测试/启用/禁用操作条 | ⬜ | ⬜ | A3 |
| **专用(15)** | ModelServiceForm | 渠道接入表单（协议→base_url 联动） | ⬜ | ⬜ | A1 |
| | ModelServiceTable | 渠道列表 + 行操作 | ⬜ | ⬜ | A1 |
| | ModelServiceDetailTabs | 4 Tab：基本/Key/健康历史/测试历史 | ⬜ | ⬜ | A1 |
| | KeyManagerModal | 多 Key 管理弹窗 | ⬜ | ⬜ | A2 |
| | KeyListCard | Key 脱敏卡片 + 配额进度条 + 启停开关 | ⬜ | ⬜ | A2 |
| | TestWorkbench | 5 测试工作台主组件 | ⬜ | ⬜ | A3 |
| | TestResultCard | T1~T5 单测试 PASS/FAIL 结果卡 | ⬜ | ⬜ | A3 |
| | BatchTestPanel | 批量测试 + 并发度滑块 + 总进度条 | ⬜ | ⬜ | A3 |
| | HealthDashboard | 状态灯矩阵 + ECharts 趋势图 + Top5 失败 | ⬜ | ⬜ | A4 |
| | HealthTimeline | 最近 5 次健康检测时间轴 | ⬜ | ⬜ | A4 |
| | AuditLogTable | 审计日志表格 + 详情抽屉 JSON Diff | ⬜ | ⬜ | A6 |
| | UserRoleTable | 用户角色表格 + 角色切换二次确认 | ⬜ | ⬜ | A6 |
| | PermissionMatrix | 14 权限码矩阵复选框（预留） | ⬜ | ⬜ | A7 |
| | SearchEngineCard | 搜索引擎配置卡片 + 云供应商多 Key 加密 + SearXNG 免 Key + 真实关键词测试 | ✅ | ✅ | A5 |
| | CrossValidateSettings | 交叉验证参数表单 | ⬜ | ⬜ | A5 |
| **组件合计** | 27 组件 | | **0/27** | **0/27** | |

### 5.3 前端 8 个状态层进度（Vue Composable ↔ React Hooks 对应）

| 函数名 | 用途 | Composable 状态 | Hooks 状态 | 交付阶段 |
|-------|-----|---------------|-----------|---------|
| `usePermission` | 权限校验、按钮隐藏、菜单过滤 | ⬜ | ⬜ | A7 |
| `useDesensitize` | Key 脱敏 sk-****1234、空值不修改检测 | ⬜ | ⬜ | A1 |
| `useConfirm` | 二次确认，Promise resolve=确认 | ⬜ | ⬜ | A6 |
| `useHealthPolling` | 看板/测试结果轮询，SSE 优先降级轮询 | ⬜ | ⬜ | A4 |
| `useTestTask` | 触发测试 + 进度追踪 | ⬜ | ⬜ | A3 |
| `useAuditLog` | before/after JSON 生成用于审计 | ⬜ | ⬜ | A6 |
| `useErrorDiagnosis` | 错误自诊断：8 类错误→排障建议 | ⬜ | ⬜ | A8 |
| `useAdminProfile` | 双版本兼容：Web 版 isLocal=false | ⬜ | ⬜ | A0（本地版覆写在 M5-03） |
| **状态层合计** | 8 个 | **0/8** | **0/8** | |

---

## 六、风险管理与问题登记

### 6.1 高风险项跟踪（9 项 Web 版专用）

| 风险编号 | 风险项 | 概率 | 影响 | 当前缓解状态 | 触发应对记录 |
|---------|-------|-----|-----|------------|-----------|
| R-01 | LLM 生成幻觉率高（>10%） | 高 | 高 | ⬜ 缓解措施未启动：CrossValidator / LLM 自检 / 举报闭环 | — |
| R-02 | 多智能体耗时 >45s P99 | 中 | 高 | ⬜ 缓解措施未启动：5 Agent 并行 / 流式 SSE / 亲和性缓存 | — |
| R-03 | 外部 AI 服务不稳定/限流 | 中 | 高 | ⬜ 缓解措施未启动：P5 三级故障转移 / HealthScheduler / 多 Key | — |
| R-04 | **API Key 泄露或脱敏不严** | 中 | 高 | ⬜ 缓解措施未启动：AES-256-GCM / 100% 脱敏 / 写审计 / HTTPS | — |
| R-05 | **前端绕过按钮级权限** | 低 | 高 | ⬜ 缓解措施未启动：后端 @PreAuthorize 唯一可信源 / 前端 v-perm 仅体验 | — |
| R-06 | 自动禁用误封正常渠道 | 中 | 中 | ⬜ 缓解措施未启动：连续 3 次 / 429 不累加 / 手动恢复 / 通知 | — |
| R-07 | **Key 误删/渠道误禁用不可恢复** | 低 | 高 | ⬜ 缓解措施未启动：二次确认 + 倒计时 / 审计 JSON 快照 / 软删除 | — |
| R-08 | 8 类管理端错误识别不及时 | 中 | 中 | ⬜ 缓解措施未启动：error_type 标准化 / useErrorDiagnosis 映射 | — |
| R-09 | Jackson 3 / Spring Boot 4.x 兼容性问题 | 中 | 高 | ⬜ 缓解措施未启动：去掉 WRITE_DATES_AS_TIMESTAMPS / SSE MediaType / 枚举@Getter | — |

### 6.2 问题登记（Bug / 阻塞 / 变更）

| 日期 | 问题编号 | 问题描述 | 严重程度 | 负责人 | 状态 | 解决日期 | 解决方案/备注 |
|-----|---------|---------|---------|-------|-----|---------|------------|
| — | — | — | — | — | — | — | — |

---

## 七、交付物完成情况跟踪（Gate Web-Done 必达）

### 7.1 代码交付

| 模块 | 计划文件数 | 实际文件数 | 完成率 | 状态 |
|-----|----------|----------|-------|-----|
| 后端 back/ | ~300 Java 文件 | 0 | 0% | ⬜ |
| 前端 front-nuxt/ | ~80 .vue + ~30 .ts | 0 | 0% | ⬜ |
| 前端 front-react/ | ~80 .tsx + ~30 .ts | 0 | 0% | ⬜ |
| 配置文件 | ~10 | 0 | 0% | ⬜ |
| Git 里程碑 tag v1.0.0-web-baseline | 1 个 | 0 | 0% | ⬜ |

### 7.2 文档交付

| 文档 | 计划路径 | 状态 | 完成日期 |
|-----|---------|-----|---------|
| Web 版项目设计文档 | `docs/项目设计文档-Web版.md` | ✅（已存在） | 2026-08-07 |
| Web 版实施文档 | `docs/项目实施文档-Web版.md` | ✅（已存在） | 2026-08-07 |
| **Web 版进度跟踪文档（本文档）** | `docs/项目进度跟踪-Web版.md` | ✅（已创建） | 2026-08-07 |
| 本地版实施文档（配套） | `docs/项目实施文档-本地版.md` | ✅（已存在） | 2026-08-07 |
| 开源组件清单 | `docs/开源组件清单.md` | ⬜ | — |
| Web 版部署手册 | `docs/部署手册-Web版.md` | ⬜ | — |
| 管理端操作手册 | `docs/管理端操作手册.md` | ⬜ | — |
| API 文档（SpringDoc） | `docs/api.html` 或 Swagger UI | ⬜ | — |
| GitFlow 分支规范 | `docs/GITFLOW.md` | ⬜ | — |

### 7.3 测试交付

| 测试类型 | 计划数量 | 实际通过 | 通过率 | 状态 | 报告路径 |
|---------|---------|---------|-------|-----|---------|
| 网关单测（P0-P8） | 75+ | 0 | 0% | ⬜ | `back/target/site/jacoco/` |
| 管理端后端单测（A0-A8） | 100+ | 0 | 0% | ⬜ | 同上 |
| 业务模块单测（画像/资源/路径/辅导/评估） | 80+ | 0 | 0% | ⬜ | 同上 |
| E2E 学生端全链路 | 10 场景 | 0 | 0% | ⬜ | `docs/tests/E2E-Web-v1.0.pdf` |
| E2E 管理端全链路 | 15 场景 | 0 | 0% | ⬜ | 同上 |
| 性能压测报告 | 1 份 | 0 | 0% | ⬜ | `docs/tests/性能压测报告.pdf` |
| 安全测试报告 | 1 份 | 0 | 0% | ⬜ | `docs/tests/安全测试报告.pdf` |
| **Gate Web-Done 凭证** | 1 份 | 0 | 0% | ⬜ | 双签字版 E2E 全 PASS 报告 → 触发打 tag |

---

> **Web 版进度跟踪文档完**  
> 本文档为 **Web 部署版（profile=dev/prod）第 1–12 周** 独立维护的实时进度记录，与《项目实施文档-Web版.md》配套使用。  
> **严禁**在第 1–12 周越界处理本地版适配工作；Gate Web-Done 4 项条件全部满足后，移交《项目进度跟踪-本地版.md》启动第 13–14 周适配进度跟踪。  
>  
> **进度更新频率**：每日站会后更新当日任务状态；每周五下班前完成本周整体进度回顾与下周计划调整。
