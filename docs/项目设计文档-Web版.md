# 个性化学习资源多智能体系统 - 项目设计文档（Web 部署版）

> 版本：v1.0-web  
> 日期：2026-08-07  
> 适用范围：第 1–12 周 Web 版主线开发（profile=dev/prod）  
> 关联文档：[项目实施文档-Web版.md](./项目实施文档-Web版.md) | [项目进度跟踪-Web版.md](./项目进度跟踪-Web版.md) | [项目设计文档-本地版.md](./项目设计文档-本地版.md)

---

## 一、项目概述

### 1.1 项目背景

在高等教育学习过程中，学生普遍面临以下核心痛点：

1. **资源繁杂无序**：面对海量课程资料、学术文献、学习辅助工具，难以快速筛选契合自身学习进度和能力的资源
2. **个性化缺失**：课堂集体讲授模式无法兼顾每位学生的学习节奏与特点，导致知识掌握和能力提升存在明显差距
3. **指导不足**：缺乏智能化、个性化的学习指导，学生自主学习效率低下
4. **技术支撑薄弱**：传统学习模式及基础智能辅助系统，缺乏多模态生成、多智能体协同等前沿AI技术支撑

本项目面向**人工智能/计算机专业**大学生，构建多智能体协同的个性化学习资源智能体系统，实现"因材施教"的数字化落地。

### 1.2 项目目标（Web 版）

| 目标维度 | 具体指标 |
|---------|---------|
| 画像维度 | 构建不少于 **6个维度** 的动态学生画像，支持对话式自主构建与随学随新 |
| 资源类型 | 多智能体协同生成 **5种及以上** 个性化学习资源（文档/思维导图/题库/拓展阅读/实操案例等） |
| 路径规划 | 基于画像与资源生成科学、动态的个性化学习路径，精准推送多类型内容 |
| 辅导能力 | 支持多模态答疑（文字+图解+短视频讲解），智能引导学习 |
| 评估能力 | 多维度精准评估学习效果，动态优化学习方案 |
| **管理能力** | **完整模型接入与测试管理（FR-6 Web版必需），支持多渠道故障转移 + 健康检测** |
| 响应效率 | 核心功能响应时间 ≤ 3s，多模态资源生成提供进度追踪/流式呈现 |
| 内容安全 | 建立"防幻觉"交叉验证机制，生成内容零事实性错误、零敏感违规信息 |

### 1.3 核心价值主张

```
┌─────────────────────────────────────────────────────────┐
│                    核心价值主张（Web 版）                 │
├─────────────────────────────────────────────────────────┤
│  ✦ 对话式画像 → 摒弃繁琐表单，自然语言交互即构建画像     │
│  ✦ 多智能体协作 → 专业分工，5+类型资源协同生成          │
│  ✦ 动态路径规划 → 千人千面，随学随新                    │
│  ✦ 多模态辅导 → 文字+图解+短视频，针对性答疑解惑        │
│  ✦ 闭环评估 → 行为跟踪+效果评估+方案优化的完整闭环     │
│  ✦ 管理端总控 → 模型接入/测试/健康监控一站式管理        │
│  ✦ 多渠道网关 → LLM/Search 多渠道故障转移 + 配额保护    │
└─────────────────────────────────────────────────────────┘
```

---

## 二、需求分析

### 2.1 功能需求映射

| 赛题需求编号 | 需求描述 | 系统模块映射 | 优先级 |
|------------|---------|-------------|-------|
| FR-1 | 对话式学习画像自主构建（≥6维度） | `student-profile` 模块 | P0 |
| FR-2 | 多智能体协同资源生成（≥5种类型） | `multi-agent` + `resource-gen` 模块 | P0 |
| FR-3 | 个性化学习路径规划与资源推送 | `learning-path` 模块 | P0 |
| FR-4 | 智能辅导（多模态答疑） | `tutor` 模块 | P1（加分项） |
| FR-5 | 学习效果评估与方案优化 | `assessment` 模块 | P1（加分项） |
| **FR-6** | **管理端：模型接入与测试管理** | **`admin-gateway` 模块** | **P0（Web版必需）** |
| FR-6.1 | 模型服务渠道 CRUD（协议/地址/密钥/优先级） | 管理端「模型接入」页面 | P0 |
| FR-6.2 | 多 Key 管理（RANDOM/POLLING、单 Key 禁用） | 管理端「多 Key 配置」弹窗 | P0 |
| FR-6.3 | 连通性/鉴权/模型可用性/协议兼容/多Key 五类测试 | 管理端「模型测试」页面 + 4 个测试接口 | P0 |
| FR-6.4 | 渠道健康看板 + 自动禁用/手动恢复 | 管理端「健康监控」仪表盘 | P0 |
| FR-6.5 | 测试历史记录 + 详情弹窗追溯 | 管理端「测试历史」列表 | P1 |
| FR-6.6 | 管理员角色/权限/审计日志管理 | 管理端「系统管理」模块 | P1 |

### 2.2 非功能需求

| 编号 | 需求描述 | 实现方案（Web 版） |
|-----|---------|-------------------|
| NFR-1 | 界面美观大方，符合现代AI产品交互规范 | Nuxt/React 双前端框架，**统一 TDesign 组件库**，流式输出 SSE + Markdown 渲染 + 多模态卡片化展示 |
| NFR-2 | 开源组件标注 | 文档 §10 开源组件清单章节显著标注 |
| NFR-3 | "防幻觉"与内容安全过滤 | ①搜索结果双引擎交叉验证 ②LLM事实一致性自检 ③敏感词三级过滤 |
| NFR-4 | 响应时间控制 + 进度追踪 | ①核心接口 P99 ≤ 3s ②长任务流式 SSE 输出 ③生成进度百分比回调 ④异步任务后台化 + 状态轮询 |
| **NFR-5** | **多用户并发与权限隔离** | **Spring Security + JWT；@PreAuthorize 方法级拦截；前后端 7 层权限校验** |
| **NFR-6** | **API Key 安全存储与传输** | **AES-256-GCM 加密存储；传输脱敏 `sk-****1234`；HTTPS 强制；审计日志强制写入** |
| **NFR-7** | **多渠道高可用（LLM/Search）** | **统一 API 网关 5 层架构；三级重试；每 10 分钟健康检测自动禁用；亲和性缓存** |

### 2.3 典型应用场景（以《人工智能导论》课程为例）

```
场景1：新生入学画像构建
  学生对话："我是计算机专业大一新生，高中没接触过编程，数学基础还行，
            想以后走AI方向，请问从哪开始？"
  → 系统自动抽取：专业=计算机，年级=大一，编程基础=薄弱，
                  数学基础=良好，目标方向=AI，学习阶段=入门
  → 生成6+维度画像 → 匹配入门级学习路径

场景2：知识点短板补强
  学生："神经网络反向传播我总是搞不懂梯度怎么算"
  → 画像更新：易错点=反向传播梯度计算
  → 触发：文档Agent生成详解文档 + 思维导图Agent梳理知识脉络 +
          题库Agent生成梯度计算专项练习 + 代码Agent提供Python实操案例

场景3：考前冲刺辅导
  学生："明天考AI，帮我出一套模拟卷，重点覆盖我的薄弱点"
  → 读取画像：易错点=[反向传播, SVM核函数, CNN池化]
  → 题库Agent：针对性组卷 → 作答后评估模块分析 → 生成错题讲解视频
```

### 2.4 管理端典型应用场景（管理员视角，Web 版专属）

```
场景A：新模型渠道接入
  管理员："接入一个新的 DeepSeek 接口（OpenAI 兼容协议）"
  → 进入「模型接入」→ 新增渠道：填写名称=DeepSeek-V3、协议=OPENAI、
     base_url=https://api.deepseek.com/v1、api_key=sk-xxx（加密存储）、
     优先级=P1、权重=50、模型映射={deepseek-chat→gpt-4o-mini}
  → 点击「一键测试」→ 依次执行：连通性测试 → 鉴权测试 → 模型可用性测试
  → 全部通过 → 渠道状态=启用 → 自动进入每 10 分钟健康检测循环

场景B：渠道故障排查
  健康监控仪表盘告警：「智谱 GLM-4」渠道连续 3 次检测失败
  → 管理员点击告警卡片 → 查看健康检测历史（最近 5 次失败详情：
     HTTP 429 Too Many Requests、响应体、耗时）
  → 切换到「模型测试」→ 手动触发 5 类测试，查看协议兼容日志
  → 定位：该 Key 限流阈值过低 → 进入「多 Key 配置」→ 追加第 2 个 Key
     → 选择 Key 分发策略=POLLING → 保存后再次测试，全部通过

场景C：审计追溯
  管理员："查询最近 7 天谁删除了 API Key"
  → 进入「审计日志」→ 筛选操作类型=DELETE、目标类型=MODEL_SERVICE
  → 返回 3 条记录：2026-08-05 14:23 张三删除 sk-****abcd，
     附带操作前快照（完整 JSON）、IP=192.168.1.100、UA=Chrome
  → 关键操作（Key 删除、渠道禁用）均有二次确认弹窗 + 邮件通知
```

---

## 三、总体架构设计

### 3.1 系统架构总览（Web 部署版分层架构）

```
┌──────────────────────────────────────────────────────────────────────┐
│                        前端展现层 (Presentation)                     │
│  ┌──────────────┐  ┌──────────────┐                                 │
│  │ Web 管理后台  │  │ H5 学生端    │                                 │
│  │ (React 19)   │  │ (Nuxt 4)     │                                 │
│  └──────┬───────┘  └──────┬───────┘                                 │
└─────────┼─────────────────┼─────────────────────────────────────────┘
          │                 │ HTTPS / WebSocket
┌─────────▼─────────────────▼─────────────────────────────────────────┐
│                      统一 API 网关层 (Gateway)                       │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │ ①路由层 → ②分发层(选渠道) → ③控制层(重试) → ④适配器层(协议)│    │
│  │ ⑤配置层：t_model_service 多渠道 + 故障转移 + 亲和性 + 多Key  │    │
│  └─────────────────────────────────────────────────────────────┘    │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────────────┐
│                    业务服务层 (Business Services)                    │
│                                                                      │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐   │
│  │  画像模块    │ │  资源生成    │ │  路径规划    │ │  智能辅导    │   │
│  │  Profile    │ │  Resource   │ │  PathPlan    │ │  Tutor      │   │
│  └──────┬──────┘ └──────┬──────┘ └──────┬──────┘ └──────┬──────┘   │
│         │               │               │               │           │
│  ┌──────▼───────────────▼───────────────▼───────────────▼──────┐    │
│  │                  多智能体编排引擎 (AgentOrchestrator)        │    │
│  │   ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐   │    │
│  │   │画像Agent│ │文档Agent│ │导图Agent│ │题库Agent│ │代码Agent│   │    │
│  │   └────────┘ └────────┘ └────────┘ └────────┘ └────────┘   │    │
│  │   ┌────────┐ ┌────────┐ ┌────────┐                        │    │
│  │   │阅读Agent│ │评估Agent│ │辅导Agent│  (可扩展...)          │    │
│  │   └────────┘ └────────┘ └────────┘                        │    │
│  └────────────────────────────────────────────────────────────┘    │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────────────┐
│                  基础设施层 (Infrastructure - Web 版)                │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌────────────┐       │
│  │  存储 SPI   │ │  缓存 SPI   │ │  向量 SPI   │ │  安全 SPI   │       │
│  │ FileStorage│ │   Cache    │ │VectorStore │ │ Security   │       │
│  └─────┬──────┘ └─────┬──────┘ └─────┬──────┘ └─────┬──────┘       │
│        │              │              │              │               │
│  ┌─────▼──────┐ ┌─────▼──────┐ ┌─────▼──────┐ ┌─────▼──────┐       │
│  │  RustFS    │ │  Redis 7   │ │ Milvus 3.0 │ │ JWT + SS   │       │
│  │ (S3 兼容)  │ │ (Lettuce)  │ │ (分布式向量)│ │ Spring Sec │       │
│  └────────────┘ └────────────┘ └────────────┘ └────────────┘       │
│  ┌────────────────────────────────────────────────────────────┐     │
│  │  数据库：PostgreSQL 18（schema: agent-study）              │     │
│  │  模型配置源：t_model_service 数据字典表（管理员后台配置）   │     │
│  └────────────────────────────────────────────────────────────┘     │
└──────────────────────────────────────────────────────────────────────┘
```

### 3.2 双版本架构设计（SPI 抽象 + Profile 切换）

> **Web 版开发原则（第 1–12 周）**：仅完成 Web 版 Impl、交付完整公共+dev yaml、编写 PG Flyway 脚本；
> 本地版 Impl 留空壳，功能推至第 13–14 周 M5 阶段。详见 [项目设计文档-本地版.md](./项目设计文档-本地版.md)。

| 维度 | Web 部署版 (`profile=dev/prod`) | 本地版（M5 阶段实现，不在本文档范围） |
|-----|-------------------------------|-------------------------------------|
| **数据库** | PostgreSQL 18（schema: agent-study） | SQLite（单文件 `./data/agent-study.db`） |
| **向量库** | Milvus 3.0（分布式向量检索） | zvec（进程内嵌入式） |
| **缓存** | Redis 7（Lettuce 客户端） | Caffeine 本地缓存 |
| **文件存储** | RustFS（S3 兼容，预签名 URL） | 本地文件系统 |
| **模型配置** | `t_model_service` 数据字典表（管理端 CRUD） | `application-local.yaml` → `app.model.services` |
| **鉴权** | Spring Security + JWT，7 层权限校验 | 无鉴权，`NoopSecurityFacade` 直接放行 |
| **适用场景** | 多用户部署、教学平台、生产环境 | 单机离线使用、竞赛演示（M5 阶段） |

**SPI 接口定义**（业务层通用，Web 版先落地 Impl）：
```java
public interface VectorStoreService { ... }    // 向量存储 SPI：Web 版=MilvusImpl
public interface FileStorageService { ... }     // 文件存储 SPI：Web 版=RustFsImpl
public interface CacheService { ... }           // 缓存 SPI：Web 版=RedisCacheImpl
public interface ModelConfigService { ... }     // 模型配置 SPI：Web 版=DbModelConfigImpl
public interface SecurityFacade { ... }         // 安全门面 SPI：Web 版=JwtSecurityFacade
```

> **硬约束**：前 12 周不得创建 local 子项目或编写本地版专用代码；所有 SPI 接口在 Web 版冻结后，本地版 M5 再追加 Impl。

### 3.3 多智能体架构

基于 **AgentScope 2.0.0** 框架构建多智能体协同系统，采用**专家分工 + 编排引擎**模式：

```
                        ┌─────────────────────┐
                        │  学生对话 / 需求输入  │
                        └──────────┬──────────┘
                                   │
                        ┌──────────▼──────────┐
                        │ AgentOrchestrator   │
                        │  (智能体编排引擎)    │
                        │  · 任务分解         │
                        │  · 角色分派         │
                        │  · 结果聚合         │
                        │  · 上下文传递       │
                        └──┬─────┬─────┬───┬──┘
                           │     │     │   │
            ┌──────────────┘     │     │   └──────────────┐
            │                    │     │                  │
   ┌────────▼───────┐  ┌────────▼─┐ ┌─▼────────┐  ┌──────▼───────┐
   │  画像 Agent     │  │ 文档Agent│ │导图Agent │  │  题库 Agent   │
   │ ProfileAgent    │  │ DocAgent │ │MindAgent │  │  QuizAgent   │
   │ · 特征抽取      │  │ · 课程讲义│ │ · Markmap│ │ · 选择/填空  │
   │ · 画像更新      │  │ · 知识点  │ │ · SVG导出│ │ · 简答/编程  │
   │ · 维度计算      │  │ · 案例解析│ │ · 交互图 │ │ · 答案+解析  │
   └────────────────┘  └──────────┘ └──────────┘  └──────────────┘
            │                    │     │                  │
   ┌────────▼───────┐  ┌────────▼─┐ ┌─▼────────┐  ┌──────▼───────┐
   │  拓展阅读 Agent │  │ 代码Agent│ │评估Agent │  │  辅导 Agent   │
   │  ReadingAgent   │  │CodeAgent │ │EvalAgent │  │  TutorAgent  │
   │  · 论文检索     │  │ · LeetCode│ │ · 多维评分│ │ · 文字答疑   │
   │  · 博客推荐     │  │ · 项目案例│ │ · 薄弱点 │ │ · 图解生成   │
   │  · 教材章节     │  │ · 运行演示│ │ · 方案建议│ │ · 视频脚本   │
   └────────────────┘  └──────────┘ └──────────┘  └──────────────┘
```

**智能体协作流程示例（资源生成任务）：**
1. 学生输入："帮我生成一份关于『卷积神经网络』的学习资料"
2. **编排引擎** 分解任务为 5 个子任务，分派给 5 个 Agent：
   - DocAgent → 生成 CNN 基础讲义文档
   - MindAgent → 生成 CNN 知识点思维导图
   - QuizAgent → 配套 10 道练习题（选择+简答）
   - ReadingAgent → 推荐 3 篇拓展阅读论文
   - CodeAgent → 提供 PyTorch 实现 CNN 的实操代码
3. 5 个 Agent 并行执行，结果汇总后由编排引擎做一致性校验
4. 输出结构化的 5 种类型个性化资源包

---

## 四、核心模块详细设计

### 4.1 模块一：对话式学习画像（Profile）

#### 4.1.1 画像维度设计（≥6 维度）

| 维度编号 | 维度名称 | 说明 | 数据类型 | 取值示例 |
|---------|---------|------|---------|---------|
| D-1 | **知识基础** | 学生已掌握的知识点掌握程度 | Map<String, Score> | `{python: 0.75, 微积分: 0.82}` |
| D-2 | **认知风格** | 学习偏好类型（视觉型/听觉型/动手型/阅读型） | Enum | `VISUAL / KINESTHETIC` |
| D-3 | **易错点偏好** | 高频出错的知识点集合 | List<ErrorPoint> | `[反向传播, SVM核函数]` |
| D-4 | **学习目标** | 短期/长期目标及期望达成程度 | Goal | `{方向: CV算法岗, 时限: 6个月}` |
| D-5 | **学习节奏** | 每日学习时长、周期频率偏好 | Rhythm | `{日均: 2h, 节奏: 周末集中}` |
| D-6 | **专业背景** | 专业、年级、先修课程完成情况 | Background | `{计算机, 大二, 修过数据结构}` |
| D-7 | **资源偏好**（扩展） | 偏好的资源类型与呈现形式 | Preference | `{优先文档, 喜欢案例}` |
| D-8 | **情绪状态**（扩展） | 学习积极性、焦虑程度动态值 | Sentiment | `{积极性: 0.8, 焦虑: 0.2}` |

#### 4.1.2 对话式构建流程

```
学生自然语言输入
       │
       ▼
┌─────────────────┐
│ 画像 Agent NLP  │  调用 LLM 做槽位填充（Slot Filling）
│  特征抽取器     │  Prompt: "从以下对话中抽取8个画像维度..."
└────────┬────────┘
         │ 结构化特征 JSON
         ▼
┌─────────────────┐
│ 画像冲突检测    │  新值 vs 旧值 → 冲突处理（取新/加权/询问）
│ & 增量更新引擎  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ 画像持久化      │  写入 t_student_profile（PostgreSQL）
│ & 向量嵌入      │  画像向量存入 Milvus student_profile_vec
└────────┬────────┘
         │
         ▼
   画像版本化（每变更一次记录快照，支持回溯）
```

#### 4.1.3 数据模型（PostgreSQL）

```sql
CREATE TABLE t_student_profile (
    id              BIGSERIAL PRIMARY KEY,          -- 主键
    profile_id      UUID NOT NULL UNIQUE,          -- 业务ID（UUID）
    user_id         UUID NOT NULL,                 -- 关联用户ID
    knowledge_base  JSONB NOT NULL,                -- D-1 知识基础
    cognitive_style VARCHAR(32) NOT NULL,          -- D-2 认知风格
    error_points    JSONB NOT NULL,                -- D-3 易错点
    learning_goal   JSONB NOT NULL,                -- D-4 学习目标
    learning_rhythm JSONB NOT NULL,                -- D-5 学习节奏
    background      JSONB NOT NULL,                -- D-6 专业背景
    resource_pref   JSONB,                         -- D-7 资源偏好
    sentiment       JSONB,                         -- D-8 情绪状态
    profile_version INTEGER NOT NULL DEFAULT 1,    -- 画像版本号
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
-- 索引
CREATE INDEX idx_profile_user_id ON t_student_profile(user_id);
CREATE INDEX idx_profile_version ON t_student_profile(profile_version);
```

### 4.2 模块二：多智能体协同资源生成（Resource Gen）

#### 4.2.1 资源类型矩阵（5+ 类型，满足赛题要求）

| 资源类型 | 生成 Agent | 输出格式 | 典型应用 |
|---------|-----------|---------|---------|
| **R-1 专业课程讲解文档** | DocAgent | Markdown / PDF | 知识点讲义、案例解析、复习笔记 |
| **R-2 知识点思维导图** | MindAgent | Markmap / SVG / PNG | 知识脉络梳理、章节总结 |
| **R-3 练习题库** | QuizAgent | JSON（题目+答案+解析） | 随堂测、专项练习、模拟卷 |
| **R-4 拓展阅读材料** | ReadingAgent | Markdown + 外部链接 | 论文推荐、技术博客、教材章节 |
| **R-5 代码实操案例** | CodeAgent | Python/Java 源码 + README + 运行说明 | LeetCode 题解、算法实现、项目脚手架 |
| R-6 资源设计方案（扩展） | PlanAgent | JSON + Markdown | 教学资源整体设计方案、章节规划 |
| R-7 PPT 大纲（扩展） | SlideAgent | Markdown（可导出 PPTX） | 课堂汇报、答辩 PPT 大纲 |

#### 4.2.2 单资源生成流水线（以 DocAgent 为例）

```
学生需求 + 画像输入
      │
      ▼
┌──────────────┐     ┌──────────────────┐
│ 大纲生成     │────▶│ 搜索交叉验证      │  固定供应商池（至少 2 个启用源）
│ (LLM 规划)   │     │ (防幻觉第一关)    │  结果 ≥2 引擎一致才采信
└──────┬───────┘     └────────┬─────────┘
       │  大纲 + 参考资料     │ 交叉验证通过的素材
       ▼                     ▼
┌──────────────────────────────────────┐
│         内容生成（流式 SSE）          │
│  Prompt: "基于以下大纲+参考素材，      │
│          为{认知风格}风格的学生写      │
│          一份{难度}级别的讲义，        │
│          重点标注{易错点}..."         │
└──────────────────┬───────────────────┘
                   │
         ┌─────────▼──────────┐
         │ 事实一致性自检      │  LLM 自检："以下内容有事实错误吗？"
         │ (防幻觉第二关)     │  置信度 < 0.9 打回重生成
         └─────────┬──────────┘
                   │
         ┌─────────▼──────────┐
         │ 敏感内容过滤        │  关键词匹配 + 安全分类模型
         │ (内容安全关)        │  三级：提示/替换/拦截
         └─────────┬──────────┘
                   │
         ┌─────────▼──────────┐
         │ 格式化输出          │  Markdown → PDF / 存入 RustFS
         │ + 资源持久化        │  t_resource 表 + FileStorageService SPI
         └────────────────────┘
```

#### 4.2.3 多智能体协同的时序流程

```
学生        Orchestrator    DocAgent    MindAgent   QuizAgent   其他Agent
 │             │              │           │           │           │
 │──需求输入──▶│              │           │           │           │
 │             │──任务分解 ──▶│           │           │           │
 │             │────────────────────────▶│           │           │
 │             │────────────────────────────────────▶│           │
 │             │───────────────────────────────────────────────▶│
 │             │              │           │           │           │
 │◀──进度10% ──│              │           │           │           │
 │◀──进度30% ──│◀──文档初稿──│           │           │           │
 │◀──进度50% ──│◀───────────导图完成────│           │           │
 │◀──进度70% ──│◀────────────────────题库完成──────│           │
 │◀──进度90% ──│◀──────────────────────────────全部Agent完成───│
 │             │──结果一致性校验 ───────────────────────────────│
 │◀─资源包交付─│              │           │           │           │
```

#### 4.2.4 资源数据模型（PostgreSQL）

```sql
CREATE TABLE t_resource (
    id            BIGSERIAL PRIMARY KEY,
    resource_id   UUID NOT NULL UNIQUE,
    user_id       UUID NOT NULL,                 -- 所属学生
    resource_type VARCHAR(32) NOT NULL,          -- DOC/MINDMAP/QUIZ/READING/CODE
    title         VARCHAR(512) NOT NULL,
    content       TEXT NOT NULL,                 -- Markdown/JSON/源码
    file_path     VARCHAR(1024),                 -- RustFS 存储路径（FileStorageService SPI）
    topic_tag     VARCHAR(256),                  -- 知识点标签
    difficulty    SMALLINT NOT NULL DEFAULT 2,   -- 1入门/2基础/3中等/4进阶/5挑战
    source_agent  VARCHAR(64) NOT NULL,          -- 生成该资源的Agent名
    hallucination_score NUMERIC(4,3) NOT NULL,   -- 幻觉检测置信度（越高越可信）
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_resource_user_type ON t_resource(user_id, resource_type);
CREATE INDEX idx_resource_topic ON t_resource(topic_tag);
```

### 4.3 模块三：个性化学习路径规划与资源推送（PathPlan）

#### 4.3.1 路径规划算法

采用 **画像驱动 + 知识图谱 + 强化学习** 三层策略：

```
┌────────────────────────────────────────────────────────────┐
│  Layer 1: 知识图谱约束层                                   │
│  构建课程知识图谱（先修关系），保证路径顺序合法              │
│  例：线性代数 → 矩阵求导 → 反向传播 → 神经网络训练          │
└────────────────────────┬───────────────────────────────────┘
                         │ 过滤出合法路径候选集
┌────────────────────────▼───────────────────────────────────┐
│  Layer 2: 画像匹配层（Milvus 向量相似度检索）                │
│  当前学生画像向量 → Milvus student_profile_vec → Top-K 相似学生│
│  → 统计相似学生的高完成度路径作为候选                        │
└────────────────────────┬───────────────────────────────────┘
                         │ 得到个性化路径候选（~20条）
┌────────────────────────▼───────────────────────────────────┐
│  Layer 3: 强化学习精排层                                    │
│  State: 学生画像 + 当前进度                                 │
│  Action: 选择下一个学习节点                                 │
│  Reward: 知识点掌握度提升率 + 学习时长 × 专注度              │
│  Policy: DQN 网络，历史学习数据训练                         │
└────────────────────────────────────────────────────────────┘
```

#### 4.3.2 学习节点与路径结构

```
一条学习路径 = [学习节点₁, 学习节点₂, ..., 学习节点ₙ]

单个学习节点结构：
{
  "nodeId": "node_001",
  "topic": "卷积神经网络基础",
  "knowledgePoints": ["卷积操作", "池化操作", "padding", "stride"],
  "estimatedDurationMin": 90,
  "difficulty": 3,
  "prerequisites": ["node_000_神经网络入门"],
  "resources": {
    "doc": ["res_doc_123", "res_doc_124"],
    "mindmap": ["res_mind_56"],
    "quiz": ["res_quiz_89"],
    "reading": ["res_read_21", "res_read_22"],
    "code": ["res_code_7"]
  },
  "milestoneTask": "用PyTorch手写一个3层CNN完成CIFAR-10分类",
  "assessmentCriteria": "节点后测 ≥ 80分 且 代码可运行"
}
```

#### 4.3.3 动态更新与资源推送触发条件

| 触发事件 | 路径更新动作 | 资源推送动作 |
|---------|------------|------------|
| 画像更新（易错点新增） | 易错点前置 + 插入专项补强节点 | 推送对应易错点的专项练习 + 讲解 |
| 节点后测 < 60 分 | 当前节点重复 + 难度降一级 + 插入前置讲解节点 | 推送同类但更简单的文档+示例 |
| 节点后测 > 90 分 | 后续同难度节点可跳过 + 难度升一级 | 推送进阶拓展阅读 + 挑战题 |
| 学习节奏偏离（连续3天未学） | 整体时间线后移 + 后续节点合并精简 | 推送学习提醒 + 简短回顾资源 |

### 4.4 模块四：智能辅导（加分项 Tutor）

#### 4.4.1 多模态答疑输出

| 问题类型 | 输出模态组合 | 生成策略 |
|---------|------------|---------|
| 概念类（"什么是梯度下降？"） | 文字 + 图解 + 简短类比 | 检索教科书定义 → LLM 类比解释 → 生成图解 SVG |
| 计算类（"帮我算这个反向传播的梯度"） | 文字推导 + 分步图解 + 类似例题 | 分步推导 LLM → 每步配图 → 生成 3 道同类型练习 |
| 代码类（"这个CNN代码哪里错了？"） | 代码高亮 + 行内注释 + 修正后代码 + 运行说明 | 静态分析 → LLM 定位 Bug → Diff 对比 → 可运行修正版 |
| 解题类（"这道题怎么做？"） | 解题思路提示 + 分步提示 + 最终解析 | 苏格拉底式引导（先提示不直接给答案）→ 按步骤解锁 |

#### 4.4.2 辅导苏格拉底式引导流程

```
学生提问："为什么我的 CNN 训练准确率一直 50% 不上升？"
        │
        ▼
┌────────────────────┐
│ 诊断 Agent 分析     │  常见原因枚举：
│                    │   □ 学习率过大
│   可能原因排序 ───▶│   □ 数据集没归一化
│   （置信度）        │   □ 梯度消失/爆炸
│                    │   ■ 激活函数用错（输出层用了ReLU→Sigmoid二分类） ← 置信度0.82
└─────────┬──────────┘
          │
          ▼  不直接说答案，先给引导
┌─────────────────────────────────────────────┐
│ 辅导回复 1（引导）：                         │
│ "很棒的问题！准确率不上升通常有几个方向      │
│  可以排查，你先检查一下输出层的激活函数，    │
│  二分类任务通常用什么激活函数呀？🤔"         │
└──────────────────┬──────────────────────────┘
                   │ 学生答对了 / 学生答错了
                   ▼
┌─────────────────────────────────────────────┐
│ 辅导回复 2（解释+图解）：                    │
│ "对啦！就是这个问题～看这张图：              │
│  [SVG 图解：ReLU vs Sigmoid 输出范围]        │
│  ReLU 输出都是非负的，而二分类需要 0-1 概率， │
│  所以最后一层得换成 Sigmoid 哦！             │
│  我帮你改好的代码在这里 ↓                    │
│  [修正后代码 + Diff 对比]                    │
│  要不要来一道类似的改错题巩固一下？"          │
└─────────────────────────────────────────────┘
```

### 4.5 模块五：学习效果评估与方案优化（加分项 Assessment）

#### 4.5.1 多维度评估指标

| 维度 | 指标 | 数据来源 | 权重 |
|-----|-----|---------|-----|
| 知识掌握度 | 各知识点后测成绩曲线 | 题库答题记录 | 35% |
| 学习行为 | 学习时长、连续学习天数、资源完成率 | 埋点日志 | 25% |
| 资源利用 | 各类型资源停留时长、互动次数（如思维导图展开节点数） | 前端埋点 | 15% |
| 能力迁移 | 跨知识点题目得分、实操代码质量（圈复杂度/通过率） | 代码评测器 | 20% |
| 情感反馈 | 学生自评满意度、情绪状态分析 | 画像 D-8 + 问卷 | 5% |

#### 4.5.2 评估 → 优化 闭环

```
学习数据采集（实时流）
        │
        ▼
┌───────────────────┐
│ 多维评估引擎      │  加权评分 → 综合得分 → 雷达图可视化
│ （LLM + 规则）    │  LLM 生成定性评语："该生动手能力强，
└─────────┬─────────┘  但理论基础需加强，建议增加..."
          │
          ▼
┌───────────────────┐
│ 薄弱点识别模块    │  低于阈值的维度 → 生成薄弱点报告
│ （低于阈值检测）   │
└─────────┬─────────┘
          │
          ▼
┌───────────────────┐
│ 学习方案优化器    │  ①调整路径：插入补强节点
│                   │  ②调整资源：增加对应薄弱维度的资源比例
│                   │  ③调整节奏：降低学习节奏 / 增加重复率
└─────────┬─────────┘
          │
          ▼
   新方案生效 → 进入下一轮数据采集（闭环）
```

### 4.6 模块六：管理端核心 — 模型接入与测试（Web 版专属，FR-6 P0）

> **Web 版定位**：管理端（FR-6）第 1 阶段优先落地，是所有 LLM/Search 能力总入口，
> 必须先于学生端业务落地。详见实施文档 A0–A8 阶段路线图。

#### 4.6.1 模型接入全流程

```
管理员点击「新增渠道」
        │
        ▼
┌──────────────────────────────────────┐
│ ① 表单填写（ModelServiceForm 组件）     │
│   · service_code: ^[a-z0-9-]+$ 正则    │
│   · protocol 下拉 → 联动 base_url 示例  │
│      OPENAI  → https://api.*.com/v1  │
│      ANTHROPIC → https://api.anthropic.com │
│   · api_keys: 多行文本，自动按换行切分    │
│   · 权重 0-100 滑块校验                    │
└───────────────┬──────────────────────┘
                ▼  提交
┌──────────────────────────────────────┐
│ ② 后端校验 + Key 加密存储                │
│   · service_code 唯一性校验              │
│   · base_url URL 合法性校验              │
│   · 每个 Key: AES-256-GCM 加密 → ENC:xxx │
│   · 写入 t_model_service + t_model_key   │
│   · 写入 t_audit_log（CREATE 类型）       │
└───────────────┬──────────────────────┘
                ▼
┌──────────────────────────────────────┐
│ ③ 可选：一键测试（推荐）                    │
│   · 弹出测试工作台 → 自动 T1→T2→T3         │
│   · 任一失败 → 提示是否仍然保存              │
│   · 全部通过 → 自动 status=ENABLED          │
└───────────────┬──────────────────────┘
                ▼
┌──────────────────────────────────────┐
│ ④ 自动加入健康检测循环                    │
│   · ChannelBanService 立即 1 次检测         │
│   · 每 10 分钟定时检测（并发度 5）           │
│   · 连续 3 次失败 → auto_ban 异步禁用       │
└──────────────────────────────────────┘
```

#### 4.6.2 5 类测试设计（T1~T5，配额保护原则）

> **配额保护原则**：LLM 使用 `max_tokens=1` 的 "ping" 请求；Search 使用 `num=1` 的 "test" 请求；
> 仅发送最小化 payload，避免测试耗尽真实配额。

| 测试编号 | 名称 | 请求内容 | 判定 PASS 条件 | 预期耗时 |
|---------|------|---------|-------------|---------|
| **T1** | **连通性测试** | TCP 握手 + HEAD/GET base_url（不鉴权） | HTTP 状态 ∈ {200, 401, 403, 404, 405}（表示有服务器响应） | ≤ 5s |
| **T2** | **鉴权测试** | LLM: `POST /chat/completions`，`max_tokens=1`，最小 prompt | HTTP 200 且有合法 JSON 响应；401/403=FAIL | ≤ 8s |
| | | Search: `?q=test&num=1`，最小参数 | HTTP 200 且 results 字段存在 | ≤ 8s |
| **T3** | **模型可用性测试** | LLM: 指定 model_id，`max_tokens=1`，`messages=[{role:user,content:"ping"}]` | choices[0].message.content 非空；finish_reason 合法 | ≤ 15s |
| | | Embedding: 指定 model_id，`input=["test"]` | data[0].embedding.length == 1024 | ≤ 15s |
| | | Search: 指定引擎 + tag（如 academic.paper 无效则自动剔除） | results.size >= 0 且无引擎级 error | ≤ 15s |
| **T4** | **协议兼容性测试** | 入口=OpenAI 协议 → 分发 → 上游=Anthropic/Gemini（走适配器全链路） | 响应 JSON schema 与 OpenAI 响应一致（字段/类型） | ≤ 20s |
| | | 同构直连：入口=OpenAI → 上游=OpenAI | 0 损耗，请求体原样转发（字段校验） | ≤ 12s |
| **T5** | **多 Key 遍历测试** | 遍历该渠道下所有 Key（N 个），并发度=5，每个 Key 执行 T2 | 每个 Key 单独返回结果；汇总：总数/通过/失败/各 Key 详情 | ≤ 15s/Key |

#### 4.6.3 测试接口完整请求/响应示例

**示例 1：T3 模型可用性测试（单个渠道）**

```json
// 请求 POST /api/admin/v1/test/model
{
  "serviceId": 17,
  "overrideModel": "deepseek-chat",
  "maxTokens": 1,
  "timeoutMs": 15000
}

// 响应 200 OK
{
  "taskId": "test-20260807-abcdef",
  "testType": "MODEL",
  "result": "PASS",
  "latencyMs": 842,
  "httpStatus": 200,
  "request": { "url": "...", "method": "POST", "bodyTruncated": "..." },
  "response": {
    "bodyTruncated": "{\"choices\":[{\"message\":{\"content\":\"p\"}}],...}",
    "finishReason": "length",
    "tokens": { "prompt": 8, "completion": 1 }
  },
  "checks": [
    { "name": "http_200", "pass": true },
    { "name": "json_valid", "pass": true },
    { "name": "choices_not_empty", "pass": true },
    { "name": "content_not_null", "pass": true, "actual": "p" }
  ]
}
```

**示例 2：批量测试（10 渠道 × T1~T4，并发度=5）**

```json
// 请求 POST /api/admin/v1/test/batch
{
  "serviceIds": [3, 7, 12, 15, 17, 21, 22, 25, 30, 31],
  "testTypes": ["CONNECTIVITY", "AUTH", "MODEL", "PROTOCOL"],
  "concurrency": 5
}

// 响应 202 Accepted（异步任务）
{
  "taskId": "batch-20260807-xyz123",
  "totalSubtasks": 40,
  "pollIntervalMs": 2000,
  "estimatedSeconds": 120
}

// 后续 GET /api/admin/v1/test/tasks/{taskId}
{
  "status": "RUNNING",
  "progressPct": 62.5,
  "completed": 25,
  "passed": 22,
  "failed": 3,
  "currentStage": "Running T3 for service #25",
  "subtasks": [
    { "serviceId": 3, "t1": "PASS(120ms)", "t2": "PASS(540ms)", "t3": "PASS(842ms)", "t4": "PASS(1.2s)" },
    { "serviceId": 7, "t1": "PASS", "t2": "FAIL(401 Invalid Key)", "...": "..." }
  ]
}
```

#### 4.6.4 健康检测与自动禁用/恢复机制

```
          ┌──────────────────────────┐
          │  ChannelHealthScheduler  │
          │  每 10 分钟触发一次         │
          │  线程池大小 = 5（并发检测） │
          └──────────┬───────────────┘
                     ▼
          ┌──────────────────────────┐
          │  取所有 ENABLED 且 auto_ban │
          │  = TRUE 的渠道列表去重       │
          └──────────┬───────────────┘
                     ▼
     ┌───────────────────────────────┐
     │  并发执行 LLM ping / Search num=1  │
     │  记录：http_status / latency /  │
     │        error_type / error_msg  │
     │  写入 t_channel_health          │
     └────────────┬──────────────────┘
                  ▼
    ┌─────────────────────────────────┐
    │  fail_count++ / reset           │
    │  PASS → fail_count = 0          │
    │  FAIL → fail_count += 1         │
    └────────────┬───────────────────┘
                 ▼  fail_count >= 3 ?
        ┌──────── YES ─────────┐    ┌── NO ──┐
        ▼                      ▼    ▼        │
 ┌────────────────┐   ┌──────────────────┐   │
 │ 调用 ChannelBan │   │ 写健康记录仅观察   │   │
 │ Service 异步禁用 │   └──────────────────┘   │
 │ status=DISABLED │                            │
 │ _AUTO           │                            │
 │ triggered_ban=T │                            │
 └───────┬────────┘                            │
         ▼                                     │
 ┌─────────────────────┐                       │
 │ 写 t_audit_log       │                       │
 │ op_type=DISABLE      │                       │
 │ 发送通知（邮件/钉钉） │                       │
 └─────────────────────┘                       │
                                               │
          ┌────────────────────────────────────┘
          │  管理员手动恢复：
          │  POST /health/services/:code/recover
          │   → status=ENABLED，fail_count=0
          │   → 立即执行 1 次检测验证
          └────────────────────────────────────────
```

#### 4.6.5 14 个三段式权限码（与 `t_role_permission` 对应）

```
模块 model（模型服务）：
  model:service:list     → 渠道列表
  model:service:read     → 渠道详情
  model:service:create   → 新增渠道
  model:service:update   → 修改/开关渠道
  model:service:delete   → 删除渠道（高风险）
  model:key:list         → Key 列表
  model:key:create       → 追加 Key
  model:key:update       → Key 启停/改策略
  model:key:delete       → 删除单个 Key（高风险）

模块 test（测试）：
  test:connectivity:run  → T1
  test:auth:run          → T2
  test:model:run         → T3
  test:protocol:run      → T4
  test:multikey:run      → T5
  test:batch:run         → 批量测试
  test:task:read         → 任务进度/历史
  test:history:list      → 测试历史列表

模块 health（健康）：
  health:dashboard:read  → 看板
  health:service:read    → 健康详情
  health:service:update  → 手动恢复

模块 system（系统）：
  system:audit:list      → 审计日志
  system:user:list       → 用户列表
  system:user:update     → 角色调整
```

---

## 五、统一 API 网关设计

### 5.0 架构决策：精简版统一网关

#### 5.0.1 决策背景

接入的模型渠道基本兼容 OpenAI (O)、Anthropic (A)、Gemini (G) 三家接口协议，
但**协议转换可精简，渠道治理不可省略**。

#### 5.0.2 五层能力价值拆解（Web 版刚需性分析）

| 能力层 | 必要性 | Web 版需求 |
|--------|-------|-----------|
| **①路由层** | ✅ 刚需 | 前端/智能体只认一个 base_url |
| **②分发层** | ✅ 刚需 | 多渠道选择 + 负载均衡 + 故障转移（Web 版多用户场景） |
| **③控制层** | ✅ 刚需 | 三级重试循环 + 亲和性缓存 + 交叉验证 |
| **④适配器层** | ⚠️ 半刚需（精简） | 80% 渠道默认直传，20% 微调 SSE/错误码/模型名；固定搜索供应商各自实现 Provider |
| **⑤配置层** | ✅ 刚需 | 管理端 CRUD + 多 Key 策略 + 健康检测（Web 版专属 t_model_service 表） |

#### 5.0.3 "基本兼容"不等于"完全无需适配"（4 个实际坑）

| 坑编号 | 问题类型 | 具体案例 |
|-------|---------|---------|
| **坑 1** | SSE 流式输出格式不一致 | ① 标准：`data: {"choices":[{"delta":{"content":"你"}}]}`；② 某厂商用 message 而非 delta；③ 无 `[DONE]` 结束标记 |
| **坑 2** | 错误码体系不统一 | ① OpenAI 429 = 限流；② 某厂商 429 = Key 过期；③ 错误体字段不统一 |
| **坑 3** | 模型名映射混乱 | 管理端统一 `"gpt-4o"`，渠道 A 直传 / 渠道 B 需带日期后缀 / 渠道 C 用别名 |
| **坑 4** | 搜索网关无兼容性可言 | 4 个搜索引擎：GET/POST 不统一；鉴权 Bearer/AK-SK-V4/Query 不统一；响应 JSON 完全不同 |

#### 5.0.4 精简版方案：LlmAdaptor 默认直传 + 按需微调

```java
public interface LlmAdaptor {
    // 1. 请求微调：90% 渠道直接 return request（零损耗）
    default ChatCompletionRequest adaptRequest(ChatCompletionRequest req, ModelService ctx) {
        return req;
    }
    // 2. 响应微调：统一 SSE 字段名、错误码格式
    default ChatCompletionResponse adaptResponse(ChatCompletionResponse resp, ModelService ctx) {
        return resp;
    }
}
```

### 5.1 五层架构（Web 版精简版）

```
① 路由层  ── 统一端点 + RelayFormat 标签识别
    │
    ▼
② 分发层  ── DistributeFilter：渠道选择（优先级分层+加权随机+亲和性 Redis 缓存）
    │
    ▼
③ 控制层  ── GatewayController：重试循环（L1同层换渠道/L2跨层降级/L3跨分组）
    │
    ▼
④ 适配器层 ── AdaptorFactory（Spring Map 自动注入）+ 轻量 adapt() 方法
    │         80% 渠道默认直传零损耗，20% 按需微调；模型名映射走 service.model_mapping
    ▼
⑤ 配置层  ── Web 版：t_model_service / t_model_key / t_model_ability 数据字典
              + 管理端 CRUD + 健康检测 + 多 Key 策略
```

### 5.2 统一端点列表（学生端 & 内部网关）

| 端点前缀 | 用途 | 权限 | 说明 |
|---------|-----|------|------|
| `POST /api/v1/profile/chat` | 画像对话构建 | STUDENT | 流式 SSE，抽取画像特征 |
| `POST /api/v1/resource/generate` | 资源生成请求 | STUDENT | 支持指定 5+ 类型，流式输出进度 |
| `GET  /api/v1/resource/{id}` | 获取资源详情 | STUDENT | 返回渲染后的 Markdown/JSON |
| `GET  /api/v1/path/current` | 获取当前学习路径 | STUDENT | 返回节点列表 + 当前进度 |
| `POST /api/v1/tutor/ask` | 智能辅导提问 | STUDENT | 流式 SSE 多模态回复 |
| `POST /api/v1/assessment/submit` | 提交练习作答 | STUDENT | 返回评分 + 解析 |
| `GET  /api/v1/assessment/report` | 获取评估报告 | STUDENT | 多维雷达图数据 + 优化建议 |
| `POST /v1/chat/completions` | 内部 LLM 调用网关 | INTERNAL | OpenAI 协议统一入口（走5层网关） |
| `POST /v1/embeddings` | embedding 向量接口 | INTERNAL | 画像/资源向量化（1024 维统一） |

### 5.3 管理端专用端点（ADMIN 权限，Web 版专属）

> **安全说明**：以下端点均由后端 `@PreAuthorize("hasRole('ADMIN')")` 注解强制校验（唯一可信源），前端 `v-perm` 仅做体验优化。
> 所有写操作（POST/PUT/DELETE）均写入 `t_audit_log` 审计日志。

| 分类 | 端点 | 方法 | 权限码 | 说明 |
|-----|------|------|-------|------|
| **①模型接入 CRUD** | `/api/admin/v1/model-services` | GET | `model:service:list` | 分页查询渠道列表（筛选：协议/状态/分组） |
| | `/api/admin/v1/model-services/{id}` | GET | `model:service:read` | 查看渠道详情（api_keys 脱敏 `sk-****1234`） |
| | `/api/admin/v1/model-services` | POST | `model:service:create` | 新增渠道（api_key AES-256 加密存储） |
| | `/api/admin/v1/model-services/{id}` | PUT | `model:service:update` | 修改渠道（提交空值表示不修改 api_keys） |
| | `/api/admin/v1/model-services/{id}` | DELETE | `model:service:delete` | 删除渠道（二次确认，强制审计 + 通知） |
| | `/api/admin/v1/model-services/{id}/toggle` | POST | `model:service:update` | 启用/禁用渠道（手动封禁） |
| **②多 Key 管理** | `/api/admin/v1/model-services/{id}/keys` | GET | `model:key:list` | 查询渠道下的 Key 列表（脱敏返回） |
| | `/api/admin/v1/model-services/{id}/keys` | POST | `model:key:create` | 追加 Key（支持批量换行粘贴） |
| | `/api/admin/v1/model-services/{id}/keys/{keyId}` | DELETE | `model:key:delete` | 删除单个 Key（二次确认） |
| | `/api/admin/v1/model-services/{id}/keys/{keyId}/toggle` | POST | `model:key:update` | 启用/禁用单个 Key |
| | `/api/admin/v1/model-services/{id}/keys/strategy` | PUT | `model:key:update` | 设置 Key 分发策略：`RANDOM` / `POLLING` |
| **③模型测试（5类）** | `/api/admin/v1/test/connectivity` | POST | `test:connectivity:run` | T1 连通性测试 |
| | `/api/admin/v1/test/auth` | POST | `test:auth:run` | T2 鉴权测试 |
| | `/api/admin/v1/test/model` | POST | `test:model:run` | T3 模型可用性测试（LLM max_tokens=1 / Search num=1） |
| | `/api/admin/v1/test/protocol` | POST | `test:protocol:run` | T4 协议兼容性测试 |
| | `/api/admin/v1/test/multikey` | POST | `test:multikey:run` | T5 多 Key 测试（并发度 5） |
| | `/api/admin/v1/test/batch` | POST | `test:batch:run` | 批量测试：指定渠道 ID 列表，并发 T1~T4 |
| | `/api/admin/v1/test/tasks/{taskId}` | GET | `test:task:read` | 查询测试任务进度 |
| | `/api/admin/v1/test/history` | GET | `test:history:list` | 测试历史记录 |
| **④健康监控** | `/api/admin/v1/health/dashboard` | GET | `health:dashboard:read` | 健康看板数据（总数/正常/告警/禁用） |
| | `/api/admin/v1/health/services/{serviceCode}` | GET | `health:service:read` | 单渠道健康详情（最近 100 条） |
| | `/api/admin/v1/health/services/{serviceCode}/recover` | POST | `health:service:update` | 手动恢复已禁用渠道 |
| **⑤系统管理** | `/api/admin/v1/audit-logs` | GET | `system:audit:list` | 审计日志查询 |
| | `/api/admin/v1/users` | GET | `system:user:list` | 用户列表（含角色） |
| | `/api/admin/v1/users/{id}/role` | PUT | `system:user:update` | 调整用户角色（STUDENT ↔ ADMIN） |

### 5.4 工作量与关键路径（Web 版主线）

| 网关阶段 | 工作量（精简版） | 说明 |
|---------|----------------|-----|
| P0 前置准备 | ~1.5 PD | 包结构 + 枚举 + RelayInfo 骨架 |
| P2 适配器接口 | ~3 PD | LlmAdaptor + DefaultOpenAiAdaptor + 2~3 非 OpenAI + 4 SearchAdaptor |
| P3 字典表扩展 | ~3 PD | t_model_ability + ChannelSelector（Db 版） |
| P4 控制器路由 | ~4 PD | GatewayController + FilterChain |
| P5 重试与故障转移 | ~4 PD | RetryPolicy + ChannelBanService + 三级重试 |
| P6 搜索整合 | ~4 PD | 4 个 SearchAdaptor + 交叉验证 |
| P7 亲和性缓存 | ~2 PD | Redis 实现会话/用户粘滞 |
| P8 多 Key 模式 | ~2 PD | RANDOM/POLLING + 单 Key 禁用 |
| P9 剩余适配器 | ~3 PD | 按需适配（直传渠道 0 行代码） |
| **合计** | **~26.5 PD** | 关键路径 ~33 PD（含管理端 A0–A8） |

---

## 六、防幻觉与内容安全设计（NFR-3 重点）

### 6.1 "防幻觉"三级校验机制

```
┌───────────────────────────────────────────────────────────────────┐
│  第一关：搜索交叉验证（素材采信关）                                │
│  ┌─────────────────────────────────────────────────────────┐     │
│  │  学生需求 → 固定搜索供应商池检索（云服务 + 本地 SearXNG） │     │
│  │         ↘                                           ↙   │     │
│  │            语义相似度比对（余弦相似度 ≥ 0.92）           │     │
│  │                    ↓ 不一致则追加 Doubao 第三引擎        │     │
│  │            多数投票原则：≥ 2 引擎一致方采信              │     │
│  └─────────────────────────────────────────────────────────┘     │
└──────────────────────────────┬────────────────────────────────────┘
                               │ 清洗后的可信素材
┌──────────────────────────────▼────────────────────────────────────┐
│  第二关：LLM 内容生成自检（生成关）                                │
│  Prompt: "请检查以下生成内容的事实准确性：                         │
│           1. 逐句判断是否有事实错误                                │
│           2. 给出每条声明的置信度 0-1                               │
│           3. 标记不确定的句子并说明原因                            │
│  最终输出: {hallucination_score: float, issues: [...]}"            │
│  置信度阈值：≥ 0.9 通过，0.7-0.9 重生成，< 0.7 丢弃该段落         │
└──────────────────────────────┬────────────────────────────────────┘
                               │
┌──────────────────────────────▼────────────────────────────────────┐
│  第三关：人审标记 + 反馈闭环（持续优化关）                         │
│  学生端提供「内容有误」一键举报按钮                                 │
│  → 管理端审核（Web 版审计流程）→ 误报样本加入 SFT 训练集            │
│  → 持续迭代 LLM 提示词 + 检索权重                                 │
└───────────────────────────────────────────────────────────────────┘
```

### 6.2 内容安全过滤管道

```
原始文本
    │
    ▼
┌─────────────────┐    ┌────────────────────────────┐
│ 敏感词匹配       │───▶│ 词库：违法/政治/色情/暴力    │
│ (AC 自动机 O(n)) │    │ 三级策略：提示/替换/拦截     │
└────────┬────────┘    └────────────────────────────┘
         │
         ▼
┌─────────────────┐    ┌────────────────────────────┐
│ 文本分类模型     │───▶│ 安全合规分类器（开源模型）   │
│ （概率预测）     │    │ 阈值：P(违规) ≥ 0.85 直接拦截│
└────────┬────────┘    └────────────────────────────┘
         │
         ▼
   安全输出 + 审计日志（t_audit_log 表，Web 版强制写入）
```

---

## 七、数据模型汇总（Web 版 PostgreSQL）

### 7.1 核心业务表（规划 19 张，当前 A0 已迁移 5 张）

> **当前数据库真相源**：`back/src/main/resources/db/migration/V1__A0_init_model_service_tables.sql`、
> `V2__A0_add_health_and_audit.sql` 与 `V3__A0_search_provider_sync_with_official_docs.sql`。
> 已迁移表为 `t_model_service`、`t_model_key`、`t_search_global_config`、`t_channel_health`、`t_audit_log`；其余表仍按下表规划阶段推进。

| 表名 | 用途 | 建表阶段 | 关键字段 |
|-----|-----|---------|---------|
| `t_user` | 用户表（T-01） | A0 第1批 | id, user_id, user_name, user_email, user_role(STUDENT/ADMIN) |
| `t_student_profile` | 学生画像表（T-16） | A0 第1批 | D-1~D-8 维度, profile_version |
| `t_resource` | 资源表（T-18） | A0 第1批 | resource_type, content, hallucination_score, difficulty |
| `t_learning_path` | 学习路径表（T-17） | M1 | path_id, user_id, nodes(JSON), status, progress_pct |
| `t_path_node` | 路径节点表 | M1 | node_id, topic, resources(JSON), status, score |
| `t_quiz_question` | 题目表 | M2 | q_type, q_content, q_answer, q_analysis |
| `t_quiz_submission` | 作答记录 | M2 | user_id, question_id, answer, score, time_spent |
| `t_assessment_report` | 评估报告（T-21） | M3 | user_id, dimensions(JSON), weak_points, suggestions |
| `t_tutor_session` | 辅导会话（T-22） | M3 | session_id, messages(JSON), topic_tag |
| **`t_model_service`** | 模型服务表（T-10，管理端核心） | A0 第1批 | 见 §7.3 详细定义 |
| **`t_model_key`** | 多 Key 明细表（T-11） | A0 第1批 | 见 §7.3 详细定义 |
| **`t_model_ability`** | 模型能力表（T-19，复合主键） | A0 第1批 | group, model, service_code, priority, weight |
| **`t_channel_health`** | 渠道健康表（T-13） | A0 第1批 | 见 §7.3 详细定义 |
| **`t_test_task`** | 测试任务表（T-14） | A0 第1批 | task_id, service_code, test_type, status, result(JSON) |
| **`t_audit_log`** | 审计日志表（T-15） | A0 第1批 | 见 §7.3 详细定义 |
| `t_role_permission` | 角色权限表（T-12） | A0 | role_code, permission_code(14 个三段式) |
| `t_quiz_set` | 试卷表（T-20） | M2 | set_id, user_id, questions(JSON), score_range |
| `t_study_behavior` | 学习行为埋点表（T-23） | M2 | user_id, resource_id, duration, interactions(JSON) |

### 7.2 向量模型（Milvus 3.0，Web 版）

| Collection | 向量维度 | 用途 | 相似度检索场景 |
|-----------|---------|-----|--------------|
| `student_profile_vec` | 1024 | 学生画像向量 | 相似学生匹配 → 路径协同过滤 |
| `knowledge_point_vec` | 1024 | 知识点向量 | 知识点关联推荐、相似题目推荐 |
| `resource_vec` | 1024 | 资源内容向量 | 资源检索、错题匹配对应讲解资源 |

> **硬约束**：所有向量维度统一为 1024 维（Milvus collection vector_dim / embedding 输出维度）。

### 7.3 管理端核心表详细 DDL（PostgreSQL，Web 版专属）

> 以下已落地表的字段以 Flyway `V1__A0_init_model_service_tables.sql` 与
> `V2__A0_add_health_and_audit.sql` 为准；本节仅摘录当前迁移的实际结构。

#### 7.3.1 模型服务表 `t_model_service`

```sql
CREATE TABLE t_model_service (
    id              BIGSERIAL PRIMARY KEY,
    service_code    VARCHAR(64) NOT NULL UNIQUE,   -- 业务编码，如 glm-4-plus
    service_name    VARCHAR(128) NOT NULL,          -- 显示名称
    protocol        VARCHAR(32) NOT NULL,           -- 上游协议：OPENAI/ANTHROPIC/GEMINI/QWEN/GLM/OLLAMA
    base_url        VARCHAR(512) NOT NULL,          -- 上游 Base URL
    service_group   VARCHAR(32) NOT NULL DEFAULT 'LLM',   -- LLM/EMBEDDING/SEARCH/IMAGE/AUDIO/RERANK
    priority        VARCHAR(4) NOT NULL DEFAULT 'P1',     -- P0(主力)/P1(备用)/P2(兜底)
    weight          INTEGER NOT NULL DEFAULT 50,    -- 同层权重（+10 基础避免 0）
    model_mapping   JSONB,                          -- {"gpt-4o-mini":"deepseek-chat", ...}
    extra_config    JSONB,                          -- Provider 内部扩展配置；端点由固定目录管理
    timeout_ms      INTEGER NOT NULL DEFAULT 30000,
    max_retries     INTEGER NOT NULL DEFAULT 2,
    key_strategy    VARCHAR(16) NOT NULL DEFAULT 'POLLING',  -- RANDOM/POLLING
    auto_ban        BOOLEAN NOT NULL DEFAULT TRUE,
    status          VARCHAR(16) NOT NULL DEFAULT 'ENABLED',
                    -- ENABLED/DISABLED_MANUAL/DISABLED_AUTO
    affinity_ttl    INTEGER NOT NULL DEFAULT 1800,
    created_by      UUID,
    updated_by      UUID,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_ms_group ON t_model_service(service_group);
CREATE INDEX idx_ms_protocol ON t_model_service(protocol);
CREATE INDEX idx_ms_status ON t_model_service(status);
COMMENT ON TABLE t_model_service IS '模型服务渠道配置表（Web版唯一数据源，service_group=SEARCH 为搜索引擎）';
```

#### 7.3.2 多 Key 明细表 `t_model_key`

```sql
CREATE TABLE t_model_key (
    id              BIGSERIAL PRIMARY KEY,
    service_id      BIGINT NOT NULL REFERENCES t_model_service(id) ON DELETE CASCADE,
    key_label       VARCHAR(64),
    api_key_cipher  TEXT NOT NULL,                  -- AES-256-GCM，密文 ENC: 前缀
    key_status      VARCHAR(16) NOT NULL DEFAULT 'ENABLED',
                    -- ENABLED/DISABLED_MANUAL/DISABLED_AUTO/DISABLED_QUOTA
    quota_used      BIGINT NOT NULL DEFAULT 0,
    quota_limit     BIGINT,
    last_used_at    TIMESTAMPTZ,
    last_fail_at    TIMESTAMPTZ,
    fail_count      INTEGER NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_mk_service_id ON t_model_key(service_id);
CREATE INDEX idx_mk_status ON t_model_key(key_status);
COMMENT ON TABLE t_model_key IS '单渠道多 API Key 明细表；删除单 Key 仅禁用该 Key，不影响渠道其他 Key';
```

#### 7.3.3 渠道健康表 `t_channel_health`（独立表，避免主表膨胀）

```sql
CREATE TABLE t_channel_health (
    id              BIGSERIAL PRIMARY KEY,
    service_id      BIGINT NOT NULL,                 -- 不设外键，避免健康记录与渠道删除耦合
    service_code    VARCHAR(64) NOT NULL,
    check_type      VARCHAR(16) NOT NULL,            -- SCHEDULED/MANUAL/BATCH
    check_result    VARCHAR(24) NOT NULL,            -- SUCCESS/FAIL_AUTH/FAIL_TIMEOUT/...
    latency_ms      BIGINT,
    http_status     INTEGER,
    message         VARCHAR(500),
    used_key_id     BIGINT,
    checked_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_ch_service_id ON t_channel_health(service_id);
CREATE INDEX idx_ch_checked_at ON t_channel_health(checked_at);
CREATE INDEX idx_ch_result ON t_channel_health(check_result);
COMMENT ON TABLE t_channel_health IS '渠道健康检测历史（独立表避免 model_service 主表膨胀）';
```

#### 7.3.4 审计日志表 `t_audit_log`

```sql
CREATE TABLE t_audit_log (
    id              BIGSERIAL PRIMARY KEY,
    user_id         UUID,
    user_account    VARCHAR(64),
    module          VARCHAR(32) NOT NULL,            -- ADMIN_USER/ADMIN_ROLE/MODEL_SERVICE/MODEL_KEY/SEARCH_GLOBAL
    action          VARCHAR(32) NOT NULL,            -- CREATE/UPDATE/DELETE/ENABLE/DISABLE/RESUME/TEST/LOGIN
    target_type     VARCHAR(32),
    target_id       BIGINT,
    target_label    VARCHAR(256),
    before_snapshot JSONB,                            -- 敏感字段脱敏
    after_snapshot  JSONB,
    ip_address      VARCHAR(64),
    user_agent      VARCHAR(500),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_audit_module_action ON t_audit_log(module, action);
CREATE INDEX idx_audit_target ON t_audit_log(target_type, target_id);
CREATE INDEX idx_audit_created ON t_audit_log(created_at);
COMMENT ON TABLE t_audit_log IS '管理端操作审计日志（敏感操作强制留痕）';
```

#### 7.3.5 敏感字段脱敏规则

| 字段 | 存储方式 | 列表/详情返回 | 编辑提交规则 |
|-----|---------|-------------|-------------|
| `api_key_cipher` | AES-256-GCM 加密（`ENC:`前缀） | 脱敏 `sk-****1234`（仅前后各 4 字符） | 提交空字符串 = 不修改；提交明文 = 覆盖并重新加密 |
| `before_snapshot`/`after_snapshot` | JSON 序列化后写入 | 脱敏展示（嵌套字段递归处理） | — |
| `ip_address` | 明文存储 | 管理员可见 | — |

---

## 八、前端设计概要（Web 版）

### 8.1 前端架构（Web 版：front-nuxt + front-react）

| 项目 | 技术栈（空项目已内置） | 用途 | 运行方式 |
|-----|---------------------|-----|---------|
| `front-nuxt` | **Nuxt 4.5.2 + Vue 3.5.40 + Pinia 4.0.2 + tdesign-vue-next 1.20.5 + @tdesign-vue-next/chat 0.6.0** | Web 版完整前端（含管理后台 + 学生端） | `npm run dev` → 端口 3000 |
| `front-react` | **React 19.2.8 + Vite 8.2.0 + valtio 2.3.2 + tdesign-react 1.18.1 + @tdesign-react/chat 1.0.2** | Web 版 React 前端（管理后台优先落地） | `npm run dev` → 端口 5173 |

> **开发顺序**：前 12 周仅编写 Web 版组件，所有页面必须在 Web 版环境开发联调；
> 本地版第 13 周通过切换 runtimeConfig 复用同一套组件。本地版专用代码在 M5-03 阶段追加。

### 8.2 学生端核心页面（19 页面，Web 版完整实现）

| 页面分类 | 页面名称 | 核心功能 |
|---------|---------|---------|
| 画像 | 画像对话页 | 自然语言构建/更新画像（聊天式 UI） |
| 画像 | 画像展示页 | 6+ 维度雷达图 + 易错点标签云 + 版本回溯 |
| 资源 | 资源生成页 | 选择类型/主题 → 流式进度条 → 资源卡片展示 |
| 资源 | 资源详情页 | Markdown 渲染 + 思维导图交互 + 代码高亮运行 |
| 资源 | 资源库列表 | 分类/标签/难度筛选，卡片化展示 |
| 路径 | 学习路径页 | 甘特图/流程图展示节点，当前进度高亮 |
| 路径 | 节点学习页 | 聚合 5+ 类型资源，按顺序学习，右侧学习助手 |
| 辅导 | 辅导对话页 | 多模态对话（文字+图片+代码+图解），流式 SSE |
| 评估 | 评估报告页 | 多维雷达图 + 薄弱点分析 + 优化建议 |
| 评估 | 答题页/结果页 | 做题 + 即时反馈 + 错题讲解 |

### 8.3 交互规范（NFR-1）

| 规范项 | 实现方案（Web 版） |
|-------|-------------------|
| **流式输出** | 所有 LLM 生成接口采用 SSE（Server-Sent Events），逐字/逐块渲染 |
| **Markdown 渲染** | KaTeX 数学公式 + Mermaid 图 + Markmap 思维导图 + Shiki 代码高亮 |
| **卡片化展示** | 每种资源对应独立卡片，支持收藏/分享/导出（RustFS 预签名 URL） |
| **生成进度** | 百分比进度条 + 阶段文案（规划中/搜索中/生成中/校验中）+ 取消按钮 |
| **错误自诊断** | 根据错误类型自动弹出排障建议卡片（8 类错误识别：NETWORK/AUTH/PERM/KEY/RATE/CHANNEL/PROTOCOL/UPSTREAM） |

### 8.4 管理端页面设计（7 大模块 18 页面，Web 版 FR-6）

> **硬约束**：Web 版管理端完整实现，本地版（M5-03 阶段）通过 `appProfile === 'local'` 强制重定向 +
> `excludeChunks` 构建剔除。前 12 周不得开发本地版专用代码。

#### 8.4.1 管理端三层权限守卫（Web 版 7 层权限架构的前 3 层前端部分）

```
┌─────────────────────────────────────────────────────────────┐
│ 第 1 层：路由级  router.beforeEach                      │
│   未登录 → /login                                       │
│   非 ADMIN 角色 → /student/dashboard（强制重定向）          │
└──────────────────────────┬──────────────────────────────┘
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ 第 2 层：元素级  v-perm / usePermission                  │
│   按钮：新增 `v-perm="'model:service:create'` → 无权限则隐藏 │
│   行操作：编辑/删除/测试按权限码动态渲染                     │
└──────────────────────────┬──────────────────────────────┘
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ 第 3 层：响应级  axios 响应拦截                             │
│   403 → 统一无权限弹窗                                    │
│   错误自诊断（8 类错误，Web 版）：                           │
│   NETWORK_ERROR → 检查网络/后端服务                      │
│   AUTH_EXPIRED → 重新登录                                  │
│   PERMISSION_DENIED → 联系超级管理员                      │
│   KEY_INVALID → Key 已被删除/禁用                              │
│   RATE_LIMIT → 稍后重试                                   │
│   CHANNEL_DOWN → 渠道故障，已自动切换备用                   │
│   PROTOCOL_MISMATCH → 协议配置错误，检查协议/模型映射       │
│   UPSTREAM_UNKNOWN → 查看 t_channel_health 错误日志       │
└─────────────────────────────────────────────────────────────┘
```

> **后端 4 层（唯一可信源）**：FilterChain → `@PreAuthorize` → SecurityFacade → ChannelBanService
> 详见实施文档 §4.4 权限架构。

#### 8.4.2 管理端页面矩阵（7 大模块 18 页面）

| 模块 | 页面名称 | 路由 | 核心字段 / 控件 / 校验 | API 端点 |
|-----|---------|------|-------------------|---------|
| **①仪表盘** | 管理首页总览 | `/admin/dashboard` | 卡片：渠道总数/正常/告警/禁用；折线图：最近 7 天成功率趋势；Top5 失败渠道；最近审计 5 条 | GET health/dashboard |
| **②模型接入** | 渠道列表页 | `/admin/models` | 筛选：协议/分组/状态/优先级；表格：名称/协议/BaseURL/优先级/权重/状态/Key 数/健康灯/操作 | GET model-services |
| | 渠道新增页 | `/admin/models/new` | 表单：service_code(正则^[a-z0-9-]+$)、service_name、protocol(下拉)、base_url(URL校验)、service_group、priority、weight(0-100)、model_mapping(JSON编辑器)、timeout_ms、auto_ban、key_strategy、affinity_ttl；api_keys(多行) | POST model-services |
| | 渠道编辑页 | `/admin/models/:id/edit` | 同新增；api_keys 为空表示不修改，显示脱敏；二次确认：删除/禁用 | PUT model-services/:id |
| | 渠道详情页 | `/admin/models/:id` | Tab：基本信息 / Key 列表 / 健康历史 / 测试历史；健康历史：最近100条+分页 | GET model-services/:id |
| **③多 Key** | Key 管理弹窗 | `modal:key-mgr` | Key 列表（脱敏卡，状态标签，配额进度条）；追加 Key（多行粘贴，逐行去重）；策略切换 RANDOM/POLLING | POST/DELETE /keys，PUT /keys/strategy |
| **④模型测试** | 测试工作台 | `/admin/test` | 左侧：渠道多选 + 测试类型勾选(T1~T5)；右侧：实时结果面板（5个卡片 PASS/FAIL）；进度条；日志查看器；重试 | POST test/* |
| | 批量测试页 | `/admin/test/batch` | 渠道多选、全选；并发度滑块(1-10)；整体进度条；每渠道状态灯；导出报告 | POST test/batch |
| | 测试任务详情 | `/admin/test/tasks/:id` | 任务状态、时间、每子任务耗时、失败详情、日志下载 | GET test/tasks/:id |
| | 测试历史页 | `/admin/test/history` | 筛选：渠道/类型/结果/时间范围；列表：时间/渠道/类型/结果/耗时/操作人 | GET test/history |
| **⑤健康监控** | 健康看板 | `/admin/health` | 状态灯矩阵（渠道×最近5次）；连续失败 N>=3 标红闪烁；自动禁用浮层「手动恢复」按钮；时间选择器 1h/24h/7d | GET health/dashboard |
| | 健康详情页 | `/admin/health/:code` | 耗时折线图；HTTP 状态饼图；错误分类；失败请求展开（Headers、Body 前2KB）；导出 CSV | GET health/services/:code，POST /recover |
| **⑥系统管理** | 用户管理 | `/admin/system/users` | 表格：姓名/邮箱/角色(STUDENT/ADMIN)/创建时间/状态；角色切换（二次确认降级ADMIN） | GET users，PUT users/:id/role |
| | 角色权限页 | `/admin/system/roles` | 角色列表（SUPER_ADMIN/ADMIN/STUDENT）；14 权限码矩阵复选框 | (预留接口) |
| | 审计日志页 | `/admin/system/audit` | 筛选：操作人/目标类型/操作类型/时间范围；详情抽屉：before/after JSON 差异高亮；导出 | GET audit-logs |
| **⑦搜索网关** | 搜索引擎配置 | `/admin/search` | 7 供应商卡片：AnySearch/Tavily/Exa/Querit/Firecrawl/Doubao/SearXNG；云供应商多 Key 加密；SearXNG 免 Key；测试按钮 | (`SearchProvider` 配置) |
| | 交叉验证设置 | `/admin/search/settings` | 引擎数量阈值(≥2)；余弦相似度阈值(0.92)；不一致时追加引擎；权重投票；Tag 路由偏好 | |

#### 8.4.3 前端 27 组件（4 布局 + 8 通用 + 15 专用）

> **Nuxt 版 = Vue SFC（`.vue`）；React 版 = 同名 TSX 组件（`.tsx`）**，均基于 TDesign 封装。
> `v-perm` 指令 → React 版对应 `<PermGuard code="...">...</PermGuard>`。

| 分类 | 组件名 | 用途 |
|-----|-------|-----|
| **布局(4)** | `AdminLayout` | 侧边栏+顶栏+内容三栏，折叠动画 |
| | `AdminSidebar` | 菜单树 + 折叠 + 权限动态渲染 |
| | `AdminHeader` | 头像/通知/退出/版本/帮助 |
| | `PermissionGuard` | 路由/元素级权限守卫组件 |
| **通用(8)** | `DesensitizedInput` | Key 脱敏输入框（空值不修改） |
| | `ConfirmDialog` | 二次确认弹窗（Key 删除/渠道禁用） |
| | `HealthDot` | 健康状态指示灯（绿/黄/红/灰） |
| | `ProgressSteps` | 5类测试步骤条（T1→T5，PASS/FAIL） |
| | `LogViewer` | 请求/响应日志查看器（复制按钮） |
| | `JsonDiffViewer` | before/after JSON 差异高亮 |
| | `StatusTag` | ENABLED/DISABLED_AUTO 状态标签 |
| | `BatchActionBar` | 批量操作条（批量测试/批量启用/禁用） |
| **专用(15)** | `ModelServiceForm` | 渠道接入表单（协议联动校验） |
| | `ModelServiceTable` | 渠道列表表格 + 行操作 |
| | `ModelServiceDetailTabs` | 详情页 4 Tab |
| | `KeyManagerModal` | 多 Key 管理弹窗 |
| | `KeyListCard` | Key 脱敏卡片（配额进度条） |
| | `TestWorkbench` | 5 测试工作台主组件 |
| | `TestResultCard` | T1~T5 单测试结果卡 |
| | `BatchTestPanel` | 批量测试面板（并发滑块） |
| | `HealthDashboard` | 健康矩阵 + 趋势图 |
| | `HealthTimeline` | 健康时间轴（最近5次） |
| | `AuditLogTable` | 审计日志表格 + 详情抽屉 |
| | `UserRoleTable` | 用户角色表格 |
| | `PermissionMatrix` | 14 权限码矩阵复选框 |
| | `SearchEngineCard` | 搜索引擎配置卡片 |
| | `CrossValidateSettings` | 交叉验证参数表单 |

#### 8.4.4 前端 8 个状态层（Composable / Hooks）

> **Nuxt 版：Vue 3 Composables（`useXxx.ts`）+ Pinia 4；React 版：同名 Custom Hooks + valtio 2 `proxy()`**。

| 函数名 | 方法 | 用途 |
|-----------|------|-----|
| `usePermission` | `hasPerm(code)` / `filterMenu(routes)` | 权限校验，按钮隐藏，菜单过滤 |
| `useDesensitize` | `maskKey(key)` / `isUnchanged(input)` | Key 脱敏、空值不修改检测 |
| `useConfirm` | `confirmDelete(...)` / `confirmBan(...)` | 二次确认（Key 删除、渠道禁用） |
| `useHealthPolling` | `startPolling(interval,cb)` | 看板/测试结果轮询 |
| `useTestTask` | `runTest(type, params)` / `pollProgress(taskId)` | 触发测试 + 进度轮询（SSE 优先） |
| `useAuditLog` | `logSnapshot(before, after)` | 前端日志快照（后端最终以服务器为准） |
| `useErrorDiagnosis` | `diagnose(errorCode)` → 建议卡片 | 8 类错误 → 排障建议 |
| `useAdminProfile` | `isLocal`/`isAdmin` | 双版本兼容 + 角色守卫（Web 版 isLocal=false） |

---

## 九、非功能性设计（Web 版）

### 9.1 性能与响应时间（NFR-4）

| 操作 | P50 | P95 | P99 | 实现策略（Web 版） |
|-----|-----|-----|-----|-------------------|
| 画像对话回复 | ≤ 800ms | ≤ 1.5s | ≤ 2.5s | LLM 流式首 Token 优化 + 网关亲和性命中上游缓存 |
| 资源生成首反馈 | ≤ 500ms | ≤ 1s | ≤ 2s | 立即返回 `task_id` + SSE 进度推送 |
| 资源（文档/导图）完成 | ≤ 10s | ≤ 25s | ≤ 45s | 多 Agent 并行（CompletableFuture）+ SSE 流式 |
| 辅导答疑首 Token | ≤ 500ms | ≤ 1.2s | ≤ 2s | 亲和性缓存（Redis 会话粘滞）命中上游 Prompt 缓存 |
| 评估报告生成 | ≤ 3s | ≤ 8s | ≤ 15s | Redis 预计算 + 缓存热门维度 |
| 管理端列表查询 | ≤ 200ms | ≤ 500ms | ≤ 1s | PostgreSQL 索引优化 + Redis 查询缓存 |
| 5 类测试（T1-T4 单渠道） | ≤ 30s | ≤ 45s | ≤ 60s | 异步任务 + SSE 进度推送 |

### 9.2 可靠性（Web 版多用户场景）

| 能力 | 方案（Web 版） |
|-----|---------------|
| LLM 渠道故障自动转移 | 三级重试：L1 同优先级换渠道 → L2 跨优先级降级 → L3 跨分组切换 |
| 渠道健康检测 | 每 10 分钟并行检测（并发度 5），连续 3 次失败 → ChannelBanService 异步禁用 |
| 数据持久化 | PostgreSQL 事务 + RustFS MD5 校验 + Milvus 双写校验 |
| 任务断点续传 | 长任务写入 `t_test_task` 表，重启可恢复（异步任务框架） |
| 缓存高可用 | Redis Sentinel / Cluster（生产环境）；Lettuce 客户端自动重连 |
| 亲和性缓存一致性 | Redis 过期时间 = `affinity_ttl`；渠道禁用时主动删除缓存 Key |

### 9.3 安全性（Web 版 7 层权限架构）

| 层级 | 措施（Web 版专属） |
|-----|-------------------|
| 前端路由级 | `router.beforeEach` 登录态 + 角色校验 |
| 前端元素级 | `v-perm` 指令 + `usePermission()` 按钮级控制（仅体验优化） |
| 后端 FilterChain | Spring Security 路径匹配拦截：`/api/admin/**` → ADMIN；`/api/v1/**` → STUDENT |
| 后端方法级 | `@PreAuthorize("hasRole('ADMIN')")` 注解（**唯一可信源**）；所有写操作二次校验角色 |
| 安全门面层 | `JwtSecurityFacade`：JWT 验签 + 角色解析 + 权限码集合 |
| 业务服务层 | `ChannelBanService`：禁用渠道时同步回收权限，防止继续调用 |
| API Key 安全 | AES-256-GCM 加密存储；传输脱敏（`sk-****1234`）；限流（Redis 令牌桶）；IP 白名单；删除二次确认 |
| 审计 | 敏感操作强制写入 `t_audit_log`；关键操作（Key 删除/渠道禁用）二次确认 + 邮件通知 |

---

## 十、技术选型与开源组件（NFR-2 标注，Web 版）

### 10.1 后端技术栈

| 组件名称 | 版本 | 来源/协议 | 用途 |
|---------|-----|---------|-----|
| **JDK** | **21** | LTS | Java 编译目标（pom.xml `java.version=21`） |
| **Spring Boot** | 4.1.0 | Apache-2.0, [spring.io](https://spring.io/projects/spring-boot) | 后端框架基础 |
| **Spring Data JPA** | 4.1.0 | Apache-2.0 | ORM 数据访问 |
| **Spring Data JDBC** | 4.1.0 | Apache-2.0 | JDBC 数据访问 |
| **Spring Security** | 4.1.0 | Apache-2.0 | 权限框架（7 层权限架构） |
| **Spring Data Redis (Lettuce)** | 4.1.0 | Apache-2.0 | 缓存 + 亲和性 + 限流 |
| **Spring Validation** | 4.1.0 | Apache-2.0 | 参数校验 |
| **Spring Web MVC** | 4.1.0 | Apache-2.0 | HTTP 接口层 |
| **Spring WebSocket** | 4.1.0 | Apache-2.0 | WebSocket 实时通信 |
| **Spring Mail** | 4.1.0 | Apache-2.0 | 关键操作邮件通知（Key 删除/渠道禁用） |
| **Jackson 3** | 3.x | Apache-2.0 | JSON 序列化 |
| **Lombok** | 1.18.x (Spring Boot BOM) | MIT, [projectlombok.org](https://projectlombok.org) | @Data/@RequiredArgsConstructor |
| **AgentScope** | 2.0.0 | Apache-2.0, [github.com/modelscope/agentscope](https://github.com/modelscope/agentscope) | 多智能体编排框架 |
| **java-jwt (Auth0)** | 4.6.0 | MIT, [github.com/auth0/java-jwt](https://github.com/auth0/java-jwt) | JWT 令牌（JwtSecurityFacade） |
| **AWS SDK S3 (v2)** | 2.47.5 | Apache-2.0, [github.com/aws/aws-sdk-java-v2](https://github.com/aws/aws-sdk-java-v2) | RustFS/S3 文件存储（FileStorageService） |
| **PostgreSQL JDBC** | Runtime (Spring Boot BOM) | BSD-2, [jdbc.postgresql.org](https://jdbc.postgresql.org) | 生产数据库驱动 |
| **Flyway** | 11.x (Spring Boot BOM) | Apache-2.0 | PG DDL 版本迁移（前 12 周仅 PG 脚本） |
| **Milvus Java SDK** | 2.4.x | Apache-2.0, [milvus.io](https://milvus.io) | 分布式向量库（VectorStoreService Web 版） |
| **JUnit 5 + Spring Test** | 4.1.0 (Spring Boot BOM) | EPL-2.0, [junit.org](https://junit.org/junit5) | 测试框架 |

> **前 12 周禁令**：不得引入 SQLite JDBC / Caffeine / zvec 等本地版专用依赖，
> 统一在 M5-01 阶段按 Profile 条件引入。

### 10.2 前端技术栈（Web 版 front-nuxt + front-react）

> 版本号取自各前端子项目的 `package.json` 实际锁定版本，空项目已内置。

#### 10.2.1 框架与构建工具

| 组件名称 | 版本 | 来源/协议 | 适用端 | 用途 |
|---------|-----|---------|-------|-----|
| **Nuxt** | **4.5.2** | MIT, [nuxt.com](https://nuxt.com) | front-nuxt | SSR 前端框架 |
| **Vue** | **3.5.40** | MIT, [vuejs.org](https://vuejs.org) | Nuxt 版 | UI 框架 |
| **Vue Router** | **5.2.0** | MIT | Nuxt 版 | 路由（随 Nuxt 内置） |
| **React** | **19.2.8** | MIT, [react.dev](https://react.dev) | front-react | 前端框架 |
| **React DOM** | **19.2.8** | MIT | React 版 | React DOM 渲染器 |
| **Vite** | **8.2.0** | MIT, [vitejs.dev](https://vitejs.dev) | React 版 + Nuxt 4 内置 | 构建工具 |
| **@vitejs/plugin-react** | **6.0.4** | MIT | React 版 | React + Vite 集成 |
| **TypeScript** | **6.0.2** | Apache-2.0 | 双版本统一 | 类型系统 |
| **@types/node** | **24.13.3** | MIT | React 版 | Node.js 类型声明 |
| **@types/react** | **19.2.17** | MIT | React 版 | React 类型声明 |
| **@types/react-dom** | **19.2.3** | MIT | React 版 | React DOM 类型声明 |
| **oxlint** | **1.75.0** | MIT, [oxc-project.github.io](https://oxc-project.github.io) | React 版 | 极速 Linter（替代 ESLint） |

#### 10.2.2 状态管理与 HTTP 客户端

| 组件名称 | 版本 | 来源/协议 | 适用端 | 用途 |
|---------|-----|---------|-------|-----|
| **Pinia** | **4.0.2** | MIT, [pinia.vuejs.org](https://pinia.vuejs.org) | Nuxt 版 | 状态管理（3 个 Store：user/admin/profile） |
| **@pinia/nuxt** | **1.0.1** | MIT | Nuxt 版 | Pinia + Nuxt 集成 |
| **pinia-plugin-persistedstate** | **4.7.1** | MIT | Nuxt 版 | Pinia 持久化（localStorage / Redis 可选） |
| **valtio** | **2.3.2** | MIT, [valtio.dev](https://valtio.dev) | React 版 | 响应式状态管理（替代 Redux） |
| **@nuxtjs/axios** | **5.13.6** | MIT | Nuxt 版 | Axios + Nuxt 模块封装 |
| **axios** | **1.19.0** | MIT, [axios-http.com](https://axios-http.com) | React 版 | HTTP 客户端（拦截器 + 错误自诊断） |

#### 10.2.3 UI 组件库（统一 TDesign，Web 版完整使用）

| 组件名称 | 版本 | 来源/协议 | 适用端 | 用途 |
|---------|-----|---------|-------|-----|
| **tdesign-vue-next** | **1.20.5** | MIT, [tdesign.tencent.com/vue-next](https://tdesign.tencent.com/vue-next) | Nuxt 版 | TDesign Vue 3 组件库（18+19 页面） |
| **@tdesign-vue-next/nuxt** | **0.2.2** | MIT | Nuxt 版（dev） | TDesign + Nuxt 自动引入 |
| **@tdesign-vue-next/chat** | **0.6.0** | MIT | Nuxt 版 | 聊天 UI 组件（画像对话/辅导页） |
| **tdesign-react** | **1.18.1** | MIT, [tdesign.tencent.com/react](https://tdesign.tencent.com/react) | React 版 | TDesign React 组件库（管理端优先落地） |
| **@tdesign-react/chat** | **1.0.2** | MIT | React 版 | 聊天 UI 组件（管理端对话调试） |

#### 10.2.4 内容渲染与可视化（按需引入）

| 组件名称 | 建议版本 | 协议 | 用途 |
|---------|---------|-----|-----|
| **Markmap** | Latest | MIT, [markmap.js.org](https://markmap.js.org) | 思维导图渲染（R-2 资源/路径模块） |
| **Shiki** | Latest | MIT, [shiki.dev](https://shiki.dev) | 代码高亮（R-5 代码资源/辅导页） |
| **KaTeX** | Latest | MIT, [katex.org](https://katex.org) | 数学公式渲染（题库/辅导公式） |
| **Mermaid** | Latest | MIT, [mermaid.js.org](https://mermaid.js.org) | 流程图/Gantt 图（学习路径/画像） |
| **Monaco Editor** | Latest | MIT | 代码编辑器（代码实操案例运行/调试） |
| **ECharts** | 5.x | Apache-2.0, [echarts.apache.org](https://echarts.apache.org) | 雷达图/折线图/饼图（画像/评估/健康看板） |

### 10.3 外部 AI 服务（Web 版通过统一网关多渠道接入）

| 服务 | 用途 | 接入方式 | 备注 |
|-----|-----|---------|-----|
| **AnySearch** | 主搜索（学术/通用） | 管理端写入 `t_model_key`，AES-256-GCM 加密 | 固定目录供应商，可配置多 Key |
| **Tavily / Exa / Querit / Firecrawl** | 备用搜索 | 管理端写入 `t_model_key`，AES-256-GCM 加密 | 固定端点，可配置多 Key |
| **豆包（Doubao）** | 辅搜索 + 兜底 | 管理端写入 `t_model_key`，AES-256-GCM 加密 | 单 API Key 契约 |
| **本地 SearXNG** | 本地搜索与开发联调 | 固定 `http://localhost:8180`，无需 Key | JSON `/search` 接口 |
| 通义千问/智谱/DeepSeek | LLM 推理 | 统一 API 网关多渠道（t_model_service） | 多渠道故障转移 + 负载均衡 |
| Bge-M3 / 通义 Embedding | 向量生成 | 统一网关 | 1024 维统一，写入 Milvus |

> **硬约束**：云搜索 API Key 只能通过管理端写入数据库并以 AES-256-GCM 加密保存，**严禁硬编码**到代码、迁移脚本或 YAML；SearXNG 仅保存固定本地端点，不需要 Key。

---

## 十一、实施路线图（Web 版 第 1–12 周）

### 11.1 里程碑（Web 版主线，Gate 1–4 门机制）

> **Gate Web-Done 启动条件（第 12 周末）**：
> ① Web 版 E2E 100% PASS ② 单测 ≥ 70% ③ 打基线 tag `v1.0.0-web-baseline` ④ A8 联调通过
> 满足后方可进入第 13–14 周本地版适配（M5 阶段）。

| 里程碑 | 周期 | 交付物（Web 版） | 关键验收标准 | Gate |
|-------|-----|----------------|------------|------|
| **M1 基础架构** | 第 1-2 周 | 后端骨架（Web 版 SPI Impl）；网关 P0-P4；A0 管理端 9 张表 PG DDL；Admin 登录鉴权；公共+dev yaml；Flyway PG 脚本 | 后端启动无报错；Profile=dev 启动正常；API 网关可转发 LLM 请求；ADMIN 登录可访问模型列表（空表） | **Gate 1** |
| **M2 核心功能** | 第 3-6 周 | 画像模块 + 5 类资源 Agent + 路径规划；**A1-A4：模型CRUD + 多Key + T1~T5 + 健康监控**；Milvus 3 Collection | 画像对话≥6维度；资源生成稳定输出5种类型；**5类测试接口 100% 单测通过**；连续 3 次失败 → 自动禁用验证 | **Gate 2** |
| **M3 加分项 + UI** | 第 7-10 周 | 辅导模块 + 评估模块；学生端 UI 19 页面；**A5-A7：搜索网关 + 系统管理 + 14 权限码落地**；管理端 18 页面；前端 27 组件 | 多模态答疑输出；评估报告5维度；前端完整交互；**管理端新增→测试→启用 全链路演示通过** | **Gate 3** |
| **M4 Web 验收** | 第 11-12 周 | 防幻觉三级校验闭环；性能调优；**E2E 100%（学生+管理双端）**；A8 全链路联调文档；单测≥70%；基线 tag | P99 响应达标；幻觉率 < 5%；**每 10 分钟健康检测自动禁用逻辑验证**；权限码覆盖率 100%；打 tag `v1.0.0-web-baseline` | **Gate 4 / Gate Web-Done** |

### 11.2 Web 版关键路径（Critical Path，~20 PD 管理端 + 学生端并行）

```
M1（Gate 1，~2周）:
项目骨架 → Web 版 5 个 SPI Impl（Milvus/RustFS/Redis/DB/JWT）
   → Gateway P0 → P3 → P4（路由/分发/控制）
   → A0：9 张表 PG DDL + Admin 登录 + AdminLayout
         │
         ▼
M2（Gate 2，~4周）:
画像 Agent → DocAgent → MindAgent → QuizAgent → ReadingAgent → CodeAgent
         │（后 4 个 Agent 可并行）                │
         ▼                                        ▼ 并行：管理端后端（A1-A4）
知识图谱构建 → 路径规划算法           模型CRUD(A1) → 多Key(A2) → T1~T5(A3) → ChannelBan(A4)
         │                                        │
         ▼                                        ▼
M3（Gate 3，~4周）:
辅导 Agent → 评估引擎 → 前端学生端 19 页面
         │（学生端 UI ‖ 管理端 UI 可并行：A5-A7）
         ▼
         管理端 18 页面（7 模块）→ 14 权限码落地（A7）
         │
         ▼
M4（Gate Web-Done，~2周）:
防幻觉三级校验 → 性能调优 → E2E（学生+管理双端） → A8 联调文档 → 基线 tag
```

### 11.3 管理端实施路线（A0–A8 共 9 阶段，~26 PD，Web 版 FR-6）

> 管理端（FR-6）第 1 阶段优先落地，关键路径约 12 PD。
> 前 6 周管理端 ≥ 55% 人力，Gate 3（第 10 周）后切换学生端 60%+ 人力。

| 阶段 | 代号 | 工作内容（Web 版） | 预计 PD | 可并行 | 交付物 |
|-----|------|-------------------|--------|-------|-------|
| ①前置准备 | **A0** | 权限架构（7层）+ A0 9 张表 PG DDL + Admin 登录 + JwtSecurityFacade + AdminLayout + 4 布局组件 | 3 PD | M1 并行 | t_model_service/key/health/audit/test + t_user + t_profile + t_resource + t_ability；@PreAuthorize 拦截器；AdminLayout/Sidebar/Header/PermissionGuard |
| ②模型接入 | **A1** | 渠道 CRUD 后端 5 个 REST + Key AES-256 加密 + 脱敏返回（sk-****1234）+ 前端列表/新增/编辑/详情 4 页面 + ModelServiceForm/Table 组件 | 4 PD | M2 并行 | ModelServiceController；DesensitizedInput/ConfirmDialog；api_key 数据库验证 ENC: 前缀 |
| ③多 Key 管理 | **A2** | Key 列表/追加/删除/启停；策略 RANDOM/POLLING；单 Key 禁用不影响渠道；Key 分发接入 ChannelSelector + KeyManagerModal/KeyListCard | 3 PD | A1 后半并行 | ModelKeyService；Key 分发单元测试（3 Key × 100 请求分布） |
| ④测试工作台 | **A3** | T1~T5 5 类测试后端 8 接口（配额保护原则）+ TestWorkbench/BatchTestPanel/LogViewer + 异步任务 + 进度轮询 + 测试历史 | 5 PD | A2 完成后启动 | TestController；T3 抓包验证 max_tokens=1；批量测试并发度=5 |
| ⑤健康监控 | **A4** | ChannelHealthScheduler（10min/次，并发度=5）+ 自动禁用 ChannelBanService + 健康看板 + 详情页 + 手动恢复 | 3 PD | A4 与 A3 可并行 | ChannelBanService；自动禁用验证（mock 3 次失败）+ 手动恢复立即 1 次 PASS |
| ⑥搜索网关配置 | **A5** | 7 供应商配置（AnySearch/Tavily/Exa/Querit/Firecrawl/Doubao/SearXNG）+ AGENT_DIRECTED 策略接入 + Provider 工厂 + 交叉验证参数页 | 2 PD | A3/A4 后 | 搜索配置页；Markdown 结果展示；多供应商测试 |
| ⑦系统管理 | **A6** | 用户管理 + 角色调整（二次确认降级ADMIN）+ 审计日志页 + JsonDiffViewer + PermissionMatrix + ConfirmDialog | 3 PD | A1-A5 并行（独立模块） | UserRoleTable；AuditLogTable；before/after JSON 差异高亮验证 |
| ⑧权限 + 双版本兼容预留 | **A7** | 14 三段式权限码落地 + `v-perm` 指令 + usePermission；**本地版路由守卫 + 构建剔除预留接口（不实现）** | 2 PD | A6 完成后 | 逐个移除权限码 → 接口返回 403（14 项全测） |
| ⑨联调 + 文档 | **A8** | 新增→测试→启用→自动禁用→手动恢复 全链路联调 + 管理端用户手册 + 5 类测试用例文档 | 3 PD | 收尾阶段 | 全链路演示视频；测试报告；操作手册 |

**管理端关键路径（12 PD）**：A0 → A1 → A3 → A4 → A8
**4 个并行任务组**：A2 ‖ A5、A6 ‖ A1-A5、A7 在 A6 后、A8 收尾

---

## 十二、风险与应对措施（Web 版）

| 风险项 | 概率 | 影响 | 缓解措施（Web 版） |
|-------|-----|-----|-------------------|
| LLM 生成幻觉率高 | 高 | 高 | 搜索交叉验证（≥2引擎一致）+ LLM 自检置信度（≥0.9）+ 管理端人审反馈闭环 |
| 多智能体编排耗时过长 | 中 | 高 | Agent 并行（CompletableFuture）+ 流式 SSE 即时反馈 + 亲和性命中上游缓存 |
| 外部 AI 服务不稳定/限流 | 中 | 高 | 统一网关多渠道 + 三级故障转移（L1/L2/L3）+ 每 10 分钟健康检测自动禁用 |
| 前端 Markdown 渲染性能 | 中 | 中 | 虚拟滚动 + 图片懒加载 + RustFS CDN 加速 + 导图/图表按需渲染 |
| **API Key 泄露或脱敏不严** | **中** | **高** | AES-256-GCM 加密存储；列表/详情 100% 脱敏 `sk-****1234`；提交空值不修改；强制审计日志；HTTPS 强制；环境变量注入禁硬编码 |
| **前端绕过按钮级权限** | **低** | **高** | 后端 `@PreAuthorize("hasRole('ADMIN')")` 为唯一可信源；前端 v-perm 仅体验优化；所有写操作后端二次校验角色；E2E 覆盖无权限场景 |
| **自动禁用误封正常渠道** | **中** | **中** | fail_count=连续3次才触发；错误分类过滤（429≠401）；管理员一键手动恢复；邮件/钉钉告警通知及时触达 |
| **Key 误删 / 渠道误禁用不可恢复** | **低** | **高** | 删除/禁用二次确认弹窗 + 倒计时；操作前后 JSON 快照写入审计日志；操作人 IP/UA 记录；关键操作邮件通知 |
| **8 类管理端错误识别不及时** | **中** | **中** | 前端 useErrorDiagnosis 自动匹配错误码 → 排障建议卡片；后端 error_type 标准化 8 分类；详情页含「查看日志」直达 t_channel_health |
| **Jackson 3 兼容性问题** | 低 | 高 | 移除 WRITE_DATES_AS_TIMESTAMPS（默认 ISO-8601）；统一用包装类型 Integer/Boolean/Long；@Data 统一注解 |
| **Milvus 与 PG 数据一致性** | 低 | 中 | 双写事务；Milvus 写入失败自动重试 3 次；定时对账任务（画像/资源向量 vs PG 主数据） |

---

## 附录 A：赛题需求逐项对照检查清单（Web 版）

| 赛题需求点 | 对应设计章节 | 是否已覆盖 | 验证方式（Web 版） |
|-----------|------------|-----------|-------------------|
| **FR-1** 对话式画像，≥6 维度 | §4.1.1（8维度）+ §4.1.2 | ✅ 是 | 画像表字段 8 维度 + 对话流程 + Milvus 画像向量 |
| **FR-2** 多智能体架构，≥5 种资源 | §3.3（8 个 Agent）+ §4.2.1（R1-R7 共7类） | ✅ 是 | 5 类基础资源（Doc/Mind/Quiz/Reading/Code）+ 2 类扩展 |
| **FR-3** 个性化路径规划 + 资源推送 | §4.3（三层算法 + 动态更新） | ✅ 是 | 路径节点结构 + 推送触发条件表 + Milvus 相似学生协同 |
| **FR-4** 智能辅导（加分项） | §4.4（多模态答疑 + 苏格拉底引导） | ✅ 是 | 4 类问题 × 多模态策略 |
| **FR-5** 学习效果评估（加分项） | §4.5（5 维度评分 + 闭环优化） | ✅ 是 | 评估指标表 + 闭环流程图 |
| **FR-6** 管理端模型接入与测试（Web 版必需） | §4.6 + §5.3 + §7.3 + §8.4 + §11.3 | ✅ 是 | 5 类测试 + 7 模块 18 页面 + 9 阶段 A0-A8 + 14 权限码 |
| **NFR-1** 美观 UI，流式/Markdown/卡片化 | §8.2（19 页面）+ §8.3 + §8.4.2（18 管理端页面） | ✅ 是 | 规范清单 5 项 + TDesign 27 组件 |
| **NFR-2** 开源标注 | §10（Web 版 30+ 组件逐项标注：名称/版本/协议/来源） | ✅ 是 | 后端 20+ 组件 + 前端 25+ 组件 + 可视化 6 项 |
| **NFR-3** 防幻觉 + 内容安全 | §6（三级校验 + 三级过滤 + 管理端人审闭环） | ✅ 是 | 交叉验证 ≥2 引擎 + LLM 自检 ≥0.9 + 人审闭环 |
| **NFR-4** 响应时间 + 进度追踪 | §9.1（P50/P95/P99 指标）+ §8.3 | ✅ 是 | 全操作响应指标 + SSE 流式方案 + 网关亲和性优化 |

### 附录 A.1 管理端专项验证清单（Web 版 FR-6）

> 供 Gate 2 / Gate 3 / Gate Web-Done 评审阶段逐项验证。

| 分类 | 验证项 | 设计章节 | 验证方法 |
|-----|-------|---------|---------|
| **① 权限** | ADMIN 登录后方可访问 /admin/* 路由 | §8.4.1 + §9.3 | 非 ADMIN 角色访问 → 403 / 重定向；@PreAuthorize 生效 |
| | 14 个三段式权限码全部生效 | §4.6.5 + §5.3 | 逐个移除权限码 → 对应按钮/接口返回 403（14 项全测） |
| **② 模型接入 CRUD** | 新增渠道：service_code 唯一性、URL 正则校验、Key 加密 | §4.6.1 + §7.3 | 新增 3 种协议渠道，DB 中 api_key `ENC:` 前缀验证 |
| | 列表页返回 Key 脱敏 `sk-****1234` | §7.3.5 | Chrome DevTools 抓包，返回 JSON 不含明文 Key |
| | 编辑页提交空 Key → 不修改；提交明文 → 重新加密 | §7.3.5 | PUT 分别传空字符串和明文，DB 验证前后差异 |
| | 删除渠道：二次确认弹窗 + 审计日志 + 通知 | §4.6.4 + §8.4.3 | 删除后 t_audit_log 含 before_snapshot + 邮件发送 |
| **③ 多 Key** | RANDOM/POLLING 两种策略符合统计分布 | §4.6.1 + §8.4.2 | 3 Key × 100 请求 → 卡方检验 P>0.05 |
| | 单 Key 禁用 → 渠道其他 Key 仍可用 | §7.3.2 | 禁用 1 个 Key → 另外 2 个正常响应（健康检测验证） |
| **④ 5 类测试** | T1~T5 返回结构与 §4.6.3 示例一致 | §4.6.2 + §4.6.3 | Postman / 前端工作台逐项验证 schema |
| | T3 LLM 仅 max_tokens=1，不消耗配额 | §4.6.2 | 抓包请求体；供应商控制台 Token 用量 ≈ 0 |
| | T4 异构协议转换（OpenAI→Anthropic）全 PASS | §5.1 ⑤层 | 接入 Anthropic 渠道，T4 全 PASS + SSE 格式一致 |
| | 批量测试 10 渠道 × T1~T4，并发度=5 | §4.6.3 示例 2 | 前端观察百分比 + 子任务顺序完成 + 无超时 |
| **⑤ 健康监控** | 每 10 分钟自动检测一次，并发度=5 | §4.6.4 | 等待 30min，t_channel_health 记录 N×3 条（N=渠道数） |
| | 连续 3 次失败 → DISABLED_AUTO + triggered_ban=T | §4.6.4 | mock 3 次失败请求，验证 status 变更 + audit_log 写入 |
| | 手动恢复 → ENABLED + 立即 1 次检测 | §8.4.2 | 点击恢复 → t_channel_health 立即 1 条 PASS 记录 |
| **⑥ 系统管理** | 审计日志 before/after JSON 差异高亮 | §8.4.2 | 修改渠道 → 审计抽屉展开 → 差异字段红色高亮 |
| | 用户角色 STUDENT↔ADMIN 切换，二次确认 | §8.4.2 | 降级 ADMIN → 确认弹窗「将失去管理权限，是否继续？」 |
| **⑦ 搜索网关** | 交叉验证 ≥2 个启用供应商一致才采信 | §8.4.2 + §6.1 | mock 任意两个供应商结果不一致 → 按配置追加供应商并执行多数校验 |

---

## 附录 B：Web 版与本地版职责边界对照表

> 明确前 12 周 Web 版完成事项，以及 M5（13–14 周）本地版追加事项，
> 防止阶段混淆。详细本地版设计见 [项目设计文档-本地版.md](./项目设计文档-本地版.md)。

| 模块 | 第 1–12 周 Web 版完成（本文档） | 第 13–14 周本地版 M5 追加（另一文档） |
|-----|-------------------------------|-------------------------------------|
| **SPI 接口** | 定义 5 个 SPI 接口 + Web 版 Impl（Milvus/RustFS/Redis/DB/JWT） | 追加 5 个本地版 Impl（zvec/LocalFS/Caffeine/YAML/Noop） |
| **数据库** | PG 19 张表 DDL + Flyway 脚本 + 索引优化 | SQLite 兼容 DDL（JSONB→TEXT/BIGSERIAL→INTEGER）+ 本地版无管理端 5 表 |
| **模型配置源** | t_model_service 表 + 管理端 CRUD + 多渠道选择器（Db 版） | application-local.yaml `app.model.services` + YamlModelConfigImpl 单渠道直返 |
| **前端** | front-nuxt + front-react 完整 19+18 页面 + 27 组件 + 8 composable | front-nuxt-local + front-react-local 配置层适配（~4 PD）：路由守卫 + excludeChunks + runtimeConfig |
| **网关** | 5 层完整实现 + DbModelConfigImpl + Redis 亲和性 + 多 Key | ChannelSelector 换 Yaml 版 + 亲和性换 Caffeine + 多 Key 支持（可选） |
| **鉴权** | 7 层权限架构 + JwtSecurityFacade + 14 权限码 + 审计 | NoopSecurityFacade 直放 + 路由守卫隐藏 admin 入口 |
| **交付物** | 完整公共+dev yaml + PG Flyway 脚本 + Web 版所有代码 + 单测≥70% + 基线 tag `v1.0.0-web-baseline` | application-local.yaml 模板 + SQLite DDL + 本地版配置代码 + 干净 Windows 笔记本演示验证 + 竞赛脚本 |

---

> **Web 版设计文档完**
>
> 第 1–12 周严格执行本文档；第 13–14 周本地版适配严格执行 [项目设计文档-本地版.md](./项目设计文档-本地版.md)
> 两文档交叉引用，阶段完全解耦，独立维护。
