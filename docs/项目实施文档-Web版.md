# 个性化学习资源多智能体系统 - Web 版实施文档（独立维护）

> 版本：v1.1-web  
> 日期：2026-08-08  
> 基于：项目设计文档 v1.0  
> 适用范围：Web 部署版（profile=dev/prod），第 1–12 周全链路开发实施指导  
> 配套文档：[项目实施文档-本地版.md](file:///e:/JAVA/work/web/zc/agent/docs/%E9%A1%B9%E7%9B%AE%E5%AE%9E%E6%96%BD%E6%96%87%E6%A1%A3-%E6%9C%AC%E5%9C%B0%E7%89%88.md)（Gate Web-Done 后启动，M5 阶段）  
> 重要变更：v1.1 起删除本地版 profile=local 相关代码（application-local.yaml / @Profile 条件注解 / YamlSearchConfigServiceImpl / SearchProperties），搜索配置迁移至 DB 数据字典，前 12 周聚焦 Web 版单源

---

## 一、项目概况与实施目标

### 1.1 核心交付目标

| 维度 | 具体指标 | 对应赛题需求 |
|-----|---------|------------|
| 学生画像 | ≥6 维度动态画像，对话式构建，随学随新 | FR-1 |
| 资源生成 | 多智能体协同，≥5 种类型（文档/导图/题库/阅读/代码） | FR-2 |
| 学习路径 | 画像驱动 + 知识图谱 + 强化学习三层算法，动态推送 | FR-3 |
| 智能辅导 | 多模态答疑（文字+图解）+ 苏格拉底式引导（加分项） | FR-4 |
| 学习评估 | 5 维度评分 + 薄弱点识别 + 方案优化闭环（加分项） | FR-5 |
| 管理端 | 模型接入 CRUD + 多 Key + 5 类测试 + 健康监控 + 审计 | FR-6 |
| 防幻觉 | 搜索双引擎交叉验证 + LLM 自检 + 人审闭环 | NFR-3 |
| 响应效率 | 核心接口 P99 ≤3s，长任务流式 SSE + 进度追踪 | NFR-4 |
| UI 体验 | TDesign 统一组件库，卡片化 + Markdown + 流式渲染 | NFR-1 |
| 开源标注 | 设计文档 §10 技术栈清单 30+ 组件逐项标注协议 | NFR-2 |

### 1.2 Web 版定位（唯一主线，前 12 周 100% 聚焦）

```
┌───────────────────────────────────────────────────────────────┐
│ 第 1–12 周 · Web 版主线（profile=dev/prod，**100% 资源投入**） │
│  ├─ 管理端 FR-6 全链路：PostgreSQL + Redis + Milvus + RustFS  │
│  │   + t_model_service DB 配置 + JWT 鉴权 + 权限架构           │
│  │   交付：渠道 CRUD + 多 Key + 5 类测试 + 健康监控 + 审计     │
│  ├─ 学生端核心业务：画像/5类资源/路径/辅导/评估                │
│  │   交付：8 Agent + 19 页面 + 100% Web 版端到端通过          │
│  └─ 防幻觉 + 性能优化 + 权限收尾 + A8 全链路联调              │
└─────────────────────── Gate Web-Done（第 12 周末）─────────────┘
                              │
                              ▼ 移交本地版适配（见配套文档）
```

**核心原则（必须遵守）**：
1. **Web 版是唯一主线**：前 12 周所有开发、联调、测试**仅针对 Web 版**（profile=dev/prod），**严禁**在 Web 版未验收前投入本地版适配资源。
2. **管理端先于学生端**：管理端（FR-6）是所有 LLM/Search 能力的入口，管理端 A0–A4 完成并验证通过后，学生端 Agent 才能真正调用模型服务。
3. **SPI 接口先行冻结**：6 个 SPI 接口（VectorStoreService / FileStorageService / CacheService / ModelConfigService / **SearchConfigService** / SecurityFacade）在 Web 版开发阶段即按接口调用，业务层**绝不**直接依赖任何具体实现，保证后续本地版适配时零业务代码改动。
4. **本地版适配延后（v1.1 已从本阶段移除）**：本地版（profile=local）定位为「竞赛演示用轻量化版本」，必须在 Web 版**完整验收通过**并打基线 tag `v1.0.0-web-baseline` 后，按独立维护的《项目实施文档-本地版.md》M5 阶段执行（仅 2 周收尾工作量）。**前 12 周不创建任何本地版文件、不编写 @Profile("local") 代码、不调试 SQLite/zvec/Caffeine 本地组件**。

**SPI 接口清单（Web 版 Impl 先落地，v1.1 起仅实现 Web 版，本地版 Impl 空壳推迟至 M5）**：
```java
public interface VectorStoreService;     // 向量存储：Milvus(Web 版 Impl 先做)
public interface FileStorageService;      // 文件存储：RustFS(S3) (Web 版 Impl 已完成 ✅ + 23 UT)
public interface CacheService;            // 缓存：Redis(Lettuce) (Web 版 Impl 先做)
public interface ModelConfigService;      // 模型配置：t_model_service(DB) (Web 版 Impl 先做)
public interface SearchConfigService;     // 搜索配置：t_model_service + t_search_global_config (DB) (Web 版 Impl 已完成 ✅ + Flyway V1)
public interface SecurityFacade;          // 安全门面：JwtSecurityFacade (Web 版 Impl 先做)
```

---

## 二、技术栈确认（与空项目 package.json / pom.xml 对齐，Web 版专用）

### 2.1 后端技术栈（Web 版 profile=dev/prod 激活）

| 组件 | 版本 | 说明 |
|-----|-----|------|
| JDK | BellSoft Liberica 25 | pom.xml `java.version=25`，路径 `E:\JAVA\jdk\bellSoft\jdk-25.0.4` |
| Spring Boot | 4.1.0 | 父 BOM，以下 Spring 模块版本随 BOM 继承 |
| Spring Data JPA + JDBC | 4.1.0 | ORM + JDBC 双访问模式 |
| Spring Security | 4.1.0 | Web 版 JWT 鉴权 |
| Spring Data Redis (Lettuce) | 4.1.0 | Web 版缓存；`spring.data.redis.lettuce.shutdown-timeout` 配置 |
| Spring Validation / Web MVC / WebSocket / Mail | 4.1.0 | 参数校验、HTTP 层、实时通信、通知邮件 |
| Jackson 3 | 3.x | **不配置** `WRITE_DATES_AS_TIMESTAMPS`（Jackson 3 已删除，默认 ISO-8601） |
| Lombok | 1.18.x (BOM) | `@Data` + `@RequiredArgsConstructor` + final 字段注入，**禁止** `@Autowired` 字段注入 |
| AgentScope | 2.0.0 | 多智能体编排框架 |
| java-jwt (Auth0) | 4.6.0 | JWT 令牌签发/校验 |
| AWS SDK S3 (v2) | 2.47.5 | RustFS/S3 客户端 |
| PostgreSQL JDBC | Runtime (BOM) | Web 版驱动，schema=`agent-study` |
| JUnit 5 + Spring Test | 4.1.0 (BOM) | 测试框架 |

> **本地版专用组件（SQLite/Caffeine/zvec）不在本阶段安装与调试，移至《项目实施文档-本地版.md》M5 阶段处理。**

**硬约束（必须遵守）**：
- 数据库表名：`t_` 前缀（如 `t_user`）；字段：表名缩写前缀（如 `user_name`）；主键 `id` 自增；业务 ID `xxx_id` UUID
- 常量/字段**必须**用包装类型（Integer/Long/Boolean），不用基本类型
- 常量名：UPPER_CASE_SNAKE_CASE
- 枚举**禁用** `@Data`，用 `@Getter` + `@RequiredArgsConstructor`
- Hibernate schema：`spring.jpa.properties.hibernate.default_schema`（**不是** `spring.jpa.hibernate.default-schema`）
- **严禁**硬编码 API Key，全部注入环境变量
- 向量维度**统一 1024 维**（embedding 输出 / Milvus collection）

### 2.2 前端技术栈（Web 版 front-nuxt / front-react，100% 先行）

#### 2.2.1 Nuxt 版（front-nuxt，SSR）

| 组件 | 版本 | 用途 |
|-----|-----|------|
| Nuxt | 4.5.2 | SSR 框架（内置 Vite + Vue Router） |
| Vue | 3.5.40 | UI 框架 |
| Pinia | 4.0.2 | 状态管理 |
| @pinia/nuxt | 1.0.1 | Pinia + Nuxt 集成 |
| pinia-plugin-persistedstate | 4.7.1 | Pinia localStorage 持久化 |
| @nuxtjs/axios | 5.13.6 | HTTP 客户端 |
| tdesign-vue-next | 1.20.5 | TDesign Vue 3 组件库 |
| @tdesign-vue-next/nuxt | 0.2.2 (dev) | TDesign + Nuxt 自动引入 |
| @tdesign-vue-next/chat | 0.6.0 | 聊天 UI 组件（画像对话/辅导页） |
| TypeScript | 6.0.2 | 类型系统 |

#### 2.2.2 React 版（front-react，SPA）

| 组件 | 版本 | 用途 |
|-----|-----|------|
| React | 19.2.8 | UI 框架 |
| React DOM | 19.2.8 | DOM 渲染器 |
| Vite | 8.2.0 | 构建工具 |
| @vitejs/plugin-react | 6.0.4 | React + Vite 集成 |
| valtio | 2.3.2 | 响应式状态管理（替代 Redux） |
| axios | 1.19.0 | HTTP 客户端 |
| tdesign-react | 1.18.1 | TDesign React 组件库 |
| @tdesign-react/chat | 1.0.2 | 聊天 UI 组件 |
| TypeScript | 6.0.2 | 类型系统 |
| oxlint | 1.75.0 | 极速 Linter（替代 ESLint） |
| @types/node | 24.13.3 | Node 类型声明 |
| @types/react | 19.2.17 | React 类型声明 |
| @types/react-dom | 19.2.3 | React DOM 类型声明 |

#### 2.2.3 按需引入依赖（功能模块开发时安装）

| 组件 | 建议版本 | 用途 |
|-----|---------|-----|
| Markmap | Latest | 思维导图渲染 |
| Shiki | Latest | 代码高亮 |
| KaTeX | Latest | 数学公式渲染 |
| Mermaid | Latest | 流程图/Gantt 图 |
| Monaco Editor | Latest | 代码编辑器 |
| ECharts | 5.x | 雷达图/折线图/饼图（画像/评估/健康看板） |

> **本地版前端（front-nuxt-local / front-react-local）本阶段不创建、不编写任何代码，移至《项目实施文档-本地版.md》M5-03 处理。**

---

## 二点五、基础设施配置（本地开发环境，Web 版 profile=dev）

> **配置时间**：2026-08-07  
> **配置文件位置**：`back/src/main/resources/application.yaml`（公共）+ `back/src/main/resources/application-dev.yaml`（dev profile）  
> **硬约束验证**：Hibernate schema / Lettuce shutdown / Jackson 3 / 环境变量注入 4 项全部合规 ✓

### 2.5.1 本地设施清单（已部署，默认配置无账密除外）

| 设施 | 版本 | 地址 / 端口 | 账号 | 密码 | 备注 |
|-----|------|-----------|------|------|------|
| Redis | Latest | `localhost:6379` | — | — | 默认配置，无账密，DB=0 |
| PostgreSQL | 18 | `localhost:5432` | `zc0501` | `zc@qq.com0501` | 数据库=`zc`，Schema=`agent-study` |
| Milvus | 3.x | `localhost:19530` | — | — | 默认配置，无账密 |
| RustFS (S3 兼容) | Latest | S3 API `localhost:19000`，Console `localhost:19001` | `zc0501` | `zc@qq.com0501` | path-style-access=true，region=us-east-1 |

### 2.5.2 配置文件结构（多 Profile 分离）

```
back/src/main/resources/
├── application.yaml              # 公共配置（所有 profile 共用）
│   ├── spring.application.name=agent-study
│   ├── spring.profiles.active=dev
│   ├── server.port=8080，context-path=/api
│   ├── Jackson 3（不配置 WRITE_DATES_AS_TIMESTAMPS）✓
│   ├── JWT 密钥（环境变量 APP_JWT_SECRET 注入，默认占位符）✓
│   └── 通用配置：vector-dim=1024
└── application-dev.yaml          # Web 版 dev profile（PostgreSQL+Redis+Milvus+RustFS）
    ├── PostgreSQL 18（currentSchema=agent-study，Hikari 池参数）
    ├── JPA：hibernate.default_schema=agent-study ✓（硬约束合规）
    ├── Redis Lettuce：shutdown-timeout=200ms ✓（硬约束合规）
    ├── Milvus：3 Collection，IVF_FLAT + COSINE，nlist=1024，nprobe=16
    ├── RustFS/S3：path-style-access=true，7 个 Bucket（resource-doc/mindmap/quiz/reading/code + user-avatar + temp-file）
    ├── 搜索 API：AGENT_DIRECTED 路由 + CrossValidator 阈值 0.92
    └── 健康检查：10min/并发5/3次失败触发禁用，LLM ping max_tokens=1，Search test num=1
```

### 2.5.3 环境变量注入列表（严禁硬编码密钥，生产环境必须覆盖）

| 环境变量 | 默认值（仅本地 dev） | 用途 | 注入时机 |
|---------|-------------------|------|---------|
| `APP_JWT_SECRET` | `change-me-please-...`（占位符） | JWT 签名密钥 | 启动前设置 |
| `PG_HOST` / `PG_PORT` / `PG_DATABASE` / `PG_SCHEMA` | `localhost` / `5432` / `zc` / `agent-study` | PostgreSQL 连接 | 本地可默认，生产必须覆盖 |
| `PG_USERNAME` / `PG_PASSWORD` | `zc0501` / `zc@qq.com0501` | PG 账号密码 | 生产必须环境变量 |
| `REDIS_HOST` / `REDIS_PORT` / `REDIS_PASSWORD` | `localhost` / `6379` / `` | Redis 连接 | 同上 |
| `MILVUS_HOST` / `MILVUS_PORT` / `MILVUS_USERNAME` / `MILVUS_PASSWORD` | `localhost` / `19530` / `` / `` | Milvus 连接 | 同上 |
| `RUSTFS_HOST` / `RUSTFS_PORT` / `RUSTFS_ACCESS_KEY` / `RUSTFS_SECRET_KEY` | `localhost` / `19000` / `zc0501` / `zc@qq.com0501` | RustFS S3 密钥 | 生产必须环境变量 |
| `ANYSEARCH_API_KEY` / `BOCHA_API_KEY` / `DOUBAO_AK` / `DOUBAO_SK` / `TAVILY_API_KEY` | 空 | 4 个搜索引擎密钥 | 接入搜索前必须设置 |

### 2.5.4 验证与编译结果

```
✅ Maven 依赖：Milvus SDK 2.5.4 已加入 pom.xml（AWS SDK S3 v2.47.5 / java-jwt 4.6.0 已存在）
✅ 编译：`mvnw clean compile -DskipTests -U` → BUILD SUCCESS（JDK 25，BellSoft）
✅ YAML 语法：无解析错误，Profile 激活正确（spring.profiles.active=dev）
✅ 硬约束合规检查（4/4）：
  1. spring.jpa.properties.hibernate.default_schema ✓（非 spring.jpa.hibernate.default-schema）
  2. spring.data.redis.lettuce.shutdown-timeout ✓（非嵌套 shutdown.timeout）
  3. Jackson 3 未配置 WRITE_DATES_AS_TIMESTAMPS ✓（Jackson 3 已删除该特性）
  4. 所有密钥支持环境变量注入，默认仅本地占位符 ✓（无硬编码真实密钥）
```

### 2.5.5 Maven 依赖变更（新增）

`back/pom.xml` 第 84–89 行，新增 Milvus Java SDK：

```xml
<dependency>
    <groupId>io.milvus</groupId>
    <artifactId>milvus-sdk-java</artifactId>
    <version>2.5.4</version>
    <scope>compile</scope>
</dependency>
```

### 2.5.6 @ConfigurationProperties 配置类编写（2026-08-08 更新 ✅）

> **包路径**：`com.back.config.properties.*`  
> **激活方式**：`BackApplication` 类标注 `@ConfigurationPropertiesScan(basePackages = "com.back.config.properties")` + `@EnableJpaRepositories(basePackages = "com.back.repository")` + `@EnableJpaAuditing`（v1.1 合并到主类，移除 WebJpaConfig 内部类 @Profile 条件）  
> **设计原则**：
> - 字段全部使用包装类型（Integer/Long/Boolean/Double），不用基本类型（避免零值默认、区分 null/未设置），符合工程约束 ✓
> - 用 `@Data`（Lombok）代替分离的 `@Getter/@Setter`，符合工程约束 ✓
> - 内嵌静态类（Collection / Rustfs）承接 YAML 嵌套结构，避免 Map<String, Object> 弱类型
> - 所有属性名与 YAML 严格一一对应（kebab-case ↔ camelCase，Spring Boot 宽松绑定自动映射）
> - 不在配置类写业务逻辑（仅作为数据载体），业务层通过 `@RequiredArgsConstructor` + final 字段注入使用
> - **v1.1 重要变更**：搜索配置**不再使用 YAML + SearchProperties**，统一迁移至 DB 数据字典（见 §2.5.9）；`@Profile` 条件注解已全部移除

| 配置类 | prefix 前缀 | 字段数 | 对应 YAML 段 | 用途 |
|-------|------------|-------|-------------|-----|
| `JwtProperties` | `app.jwt` | 5 | `application.yaml` §JWT | JWT 密钥、过期时间、签发者 |
| `CommonProperties` | `app.common` | 3 | `application.yaml` §通用配置 | 向量维度 1024、时区、locale |
| `MilvusProperties` | `app.milvus` | 10 + 内嵌 Collection(3) | `application-dev.yaml` §Milvus | 向量库 host/port/3 Collection/index 参数 |
| `StorageProperties` | `app.storage` | 2 + 内嵌 Rustfs(6) | `application-dev.yaml` §RustFS/S3 | 存储类型、S3 endpoint/密钥/Region/7 Bucket |
| `HealthProperties` | `app.health` | 8 | `application-dev.yaml` §健康检查 | 检测周期、并发度、失败阈值、配额保护参数、保留天数 |

> **已删除配置类（v1.1）**：`SearchProperties`（`app.search` 前缀，6 个内嵌类）→ 迁移至 `t_model_service` + `t_search_global_config` 数据字典（见 §2.5.9）

**配置类注入使用示例（后续业务层代码规范）**：

```java
// Service 层：用构造器注入（@RequiredArgsConstructor + final，禁用 @Autowired 字段注入）
@Service
@RequiredArgsConstructor
public class VectorStoreServiceMilvusImpl implements VectorStoreService {
    private final MilvusProperties milvusProperties;   // final 字段注入
    // ... 直接 milvusProperties.getCollection().getStudentProfile() 取配置
}
```

### 2.5.7 下一步依赖本配置的任务

| 任务 | 依赖的配置项 |
|-----|------------|
| A0-2 管理端 9 张表 Flyway 脚本 | PostgreSQL `agent-study` schema + ddl-auto=validate |
| P4.2 GatewayController 单渠道直连测试 | 上述 4 设施全部联通 |
| P7.1 RedisAffinityCache 亲和性缓存 | Redis 连接池配置 |
| M2-03 / M2-06 / M2-07 向量 Collection 创建 | Milvus 配置 + vector-dim=1024 |
| 资源上传 / 头像上传 | RustFS 7 Bucket 创建 |

### 2.5.8 FileStorageService SPI 接口 + RustfsTemplate 工具类（2026-08-07 完成，M1-02 子任务）

> **定位**：M1-02 5 个 SPI 接口之一，Web 版采用 RustFS（S3 兼容）实现，双版本通过 `@Profile("!local")` 隔离，业务层仅依赖接口。
> **交付物**：1 个 SPI 接口 + 4 个 DTO + 1 个核心 Template + 1 个 Web Impl + 1 个 AutoConfiguration + 23 个单元测试

#### SPI 接口定义（冻结）

**包路径**：`com.back.spi.storage.FileStorageService`
**方法清单（4 大类 18 个方法，本地版需完整实现同名接口）**：

| 类别 | 方法签名 | 用途 |
|-----|---------|-----|
| 桶操作 | `Boolean bucketExists(String)` / `createBucket(String)` / `deleteBucket(String)` / `List<String> listBuckets()` | 存储桶生命周期管理 |
| 简单上传下载 | `StorageUploadResult upload(bucket,key,InputStream,len,type)` / `upload(bucket,key,byte[],type)` / `StorageDownloadResult download(bucket,key)` / `downloadRange(bucket,key,start,end)` / `deleteObject()` / `objectExists()` | 小文件直接上传、流式读取、范围下载（断点续下载基础） |
| 分片上传 | `MultipartInitResult initMultipartUpload(bucket,key,type)` / `MultipartPartResult uploadPart(bucket,key,uploadId,partNo,stream,size)` / `StorageUploadResult completeMultipartUpload(bucket,key,uploadId,parts)` / `abortMultipartUpload()` / `List<Integer> listUploadedParts(bucket,key,uploadId)` | 大文件分片上传 + 断点续传（查询已上传 PartNumbers，跳过已完成分片） |
| 预签名 URL | `String generatePresignedUploadUrl(bucket,key,expireSec)` / `generatePresignedDownloadUrl(bucket,key,expireSec)` | 前端直传直下，避免后端中转带宽压力 |

**4 个 DTO（包路径 `com.back.spi.storage.dto.*`）**：
- `StorageUploadResult`：bucket/objectKey/eTag/size/contentType/fileUrl/multipart/partCount
- `StorageDownloadResult`：inputStream/contentLength/contentType/eTag/rangeStart/rangeEnd（**注意 InputStream 用完必须 close，避免连接泄漏**）
- `MultipartInitResult`：bucket/objectKey/**uploadId**（分片会话唯一凭证）
- `MultipartPartResult`：partNumber（从 1 开始）/eTag/partSize

#### RustfsTemplate 核心工具类实现

**包路径**：`com.back.infra.storage.rustfs.RustfsTemplate`
**技术选型**：AWS SDK v2.47.5（低级别 S3Client + S3Presigner），Apache HttpClient 连接池；不使用 TransferManager（避免额外依赖，可控性更强）

| 能力 | 实现要点 |
|-----|---------|
| **桶创建** | `createBucket()` 先 `headBucket` 幂等检查；捕获 `BucketAlreadyOwnedByYou` / `BucketAlreadyExists` 异常直接返回 true；**AutoConfiguration 启动时自动遍历 7 个 Bucket 检查并创建** |
| **简单上传** | `PutObjectRequest` + `RequestBody.fromInputStream()`；`contentType` 可选；返回 `fileUrl` 自动根据 `path-style-access` 构建 `http://host:port/bucket/key` 或 `http://bucket.host/key` |
| **断点续下载** | `downloadRange()` 构造 Range 头 `bytes=start-end`；前端记录已下载字节数，下次从 rangeStart 继续写入本地文件；`NoSuchKeyException` 时返回 null 而非抛异常 |
| **分片上传（断点续传）** | ① `initMultipartUpload` 返回 uploadId → ② 循环调用 `uploadPart`（partNumber 从 1 递增，最小 5MB/part，RustFS 建议 ≥8MB）→ ③ 前端中断后，调用 `listUploadedParts(uploadId)` 取回 `List<Integer>` 已上传分片，跳过已有 partNumber 继续上传剩余 → ④ `completeMultipartUpload` 汇总 parts 排序后提交；异常时 `abortMultipartUpload` 释放 RustFS 侧未完成分片占用 |
| **预签名 URL** | `S3Presigner` + `Duration.ofSeconds(expireSeconds)`；上传用 PutObjectPresignRequest，下载用 GetObjectPresignRequest；URL 可直接给前端浏览器 PUT/GET |
| **自动配置** | `RustfsAutoConfiguration` 激活条件：`app.storage.type=rustfs` **且** `profile≠local`（双版本隔离硬约束）；`@PreDestroy` 钩子关闭 S3Client 释放连接 |

#### Web 版 SPI Impl 类

**包路径**：`com.back.infra.storage.rustfs.RustFSFileStorageServiceImpl`
**隔离机制**：`@Service @Primary @Profile("!local")`，注入 `RustfsTemplate` 纯委托模式（不写业务逻辑）
**日志策略**：上传/下载/分片完成 INFO 级别，分片 abort WARN 级别，异常 ERROR 级别；不记录完整文件内容

#### 单元测试覆盖（Mockito 模拟 S3Client，零依赖真实服务）

**测试类**：`RustfsTemplateTest`（23 个用例，全部 PASS ✅）

| 测试组 | 用例数 | 覆盖场景 |
|-------|-------|---------|
| 桶操作 | 5 | bucketExists(T/F) / createBucket(新建+已存在冲突) / deleteBucket / listBuckets |
| 简单上传下载 | 8 | uploadBytes / uploadStream / download(命中+NoSuchKey→null) / downloadRange(断点) / deleteObject / objectExists(T/F) |
| 分片上传 | 6 | initMultipartUpload / uploadPart / completeMultipartUpload(2 parts) / abortMultipartUpload / listUploadedParts(无分页+分页) |
| 预签名 URL | 2 | generatePresignedUploadUrl / generatePresignedDownloadUrl（验证返回 URL 格式） |
| fileUrl 格式 | 1 | path-style-access=true 时验证 URL 为 `http://endpoint/bucket/key` 结构 |

#### Maven 依赖新增（RustFS 工具类配套）

`back/pom.xml`（2026-08-07 新增，与已有 S3 SDK 同版本 2.47.5）：

```xml
<!-- 分片上传高层能力 + Apache HttpClient 连接池 -->
<dependency>
    <groupId>software.amazon.awssdk</groupId>
    <artifactId>s3-transfer-manager</artifactId>
    <version>2.47.5</version>
</dependency>
<dependency>
    <groupId>software.amazon.awssdk</groupId>
    <artifactId>url-connection-client</artifactId>
    <version>2.47.5</version>
</dependency>
<dependency>
    <groupId>software.amazon.awssdk</groupId>
    <artifactId>apache-client</artifactId>
    <version>2.47.5</version>
</dependency>
```

#### 编译与测试验证

```
✅ 编译：mvnw clean compile → BUILD SUCCESS（15 个源文件，0 错误）
✅ 单元测试：mvnw test -Dtest=RustfsTemplateTest → Tests run: 23, Failures: 0, Errors: 0, Skipped: 0
✅ 硬约束合规（v1.1 已更新：@Profile 条件移除，Storage 相关无条件激活）：
   1. RustfsAutoConfiguration / RustFSFileStorageServiceImpl：移除 `@Profile("!local")`，profile=dev/prod 下无条件加载 ✓
   2. 所有密钥通过 StorageProperties 读 application-dev.yaml + 环境变量注入，工具类无硬编码密钥 ✓
   3. 自动遍历 7 Bucket 并创建（doc/mindmap/quiz/reading/code/avatar/temp），video bucket 排除 ✓
   4. InputStream 返回对象需业务层 close（StorageDownloadResult 注释明确说明）✓
```

### 2.5.9 搜索配置迁移到数据字典（2026-08-08 完成 ✅，M1-02 + A0-2 子任务）

> **架构决策**：搜索 API 配置从 YAML 双版本（Web=YAML / 本地=YAML）统一迁移到 PostgreSQL 数据字典（单源），管理端通过 CRUD 维护；同步删除本地版 profile=local 相关代码，前 12 周聚焦 Web 版单路径。

#### 配置源对比（迁移前 → 迁移后）

| 维度 | 迁移前（v1.0，2026-08-07） | 迁移后（v1.1，2026-08-08 ✅） |
|-----|-------------------------|---------------------------|
| **搜索引擎渠道** | `application-dev.yaml` 的 `app.search.engines.{anysearch,bocha,doubao,tavily}`（Map 结构） | **DB 表 `t_model_service`**：4 条预置行，`service_group='SEARCH'`，`protocol` 字段枚举区分 4 引擎；`extra_config JSONB` 承载 Doubao AK/SK 等非通用字段 |
| **API Key** | YAML 明文或环境变量 `${ANYSEARCH_API_KEY:}` 注入 | **DB 表 `t_model_key`**：`api_key_cipher` 字段 AES-256-GCM 加密，`ENC:` 前缀区分明文；多 Key 换行分隔，后续 A2 阶段追加 RANDOM/POLLING 策略 |
| **全局参数（路由策略/交叉验证）** | YAML `app.search.route-strategy` / `app.search.cross-validate.threshold` 等 | **DB 单例表 `t_search_global_config`（id=1）**：route_strategy / primary_engine / cross_validate_threshold / vote_weights 4 大类字段，管理端 A5 阶段界面化修改 |
| **读取方式** | `SearchProperties` @ConfigurationProperties → `YamlSearchConfigServiceImpl` 组装 DTO | **`SearchConfigService` SPI 接口** → 唯一实现 `DbSearchConfigServiceImpl`（Spring Data JPA 读 3 张表组装 DTO，纯接口调用，业务层与数据源解耦） |

#### 代码交付清单（共 14 文件，含 Flyway 脚本）

| 分层 | 文件 | 行数估算 | 作用 | 工程约束合规 |
|-----|-----|---------|-----|------------|
| **SPI 接口层** | `com.back.spi.search.SearchConfigService` | ~40 | 定义 3 方法：`listEngines()` / `getGlobalSettings()` / `getEngineByCode(code)`；业务层仅依赖本接口 | @Data DTO / 包装类型 ✓ |
| | `com.back.spi.search.dto.SearchEngineConfig` | ~20 | DTO：engineCode / protocol / baseUrl / apiKeyCipher（脱敏）/ priority / weight / extraConfig | 与 Entity 解耦 ✓ |
| | `com.back.spi.search.dto.SearchGlobalSettings` | ~15 | DTO：routeStrategy / primaryEngine / crossValidateThreshold / engineVoteWeights | 单例返回 ✓ |
| **数据访问层** | `com.back.entity.gateway.ModelService` | ~120 | JPA Entity：对应 `t_model_service`，字段以表名缩写 `ms_` 开头（除主键 id + 业务 id ms_code） | 表名 t_ 前缀 ✓ / 字段缩写 ✓ / 包装类型 ✓ |
| | `com.back.entity.gateway.ModelKey` | ~90 | JPA Entity：对应 `t_model_key`，关联 `model_service_id` 外键；`mk_api_key_cipher` 加密字段 | 同上 ✓ |
| | `com.back.entity.gateway.SearchGlobalConfig` | ~60 | JPA Entity：对应 `t_search_global_config`，单例 id=1 | 同上 ✓ |
| | `com.back.repository.gateway.ModelServiceRepository` | ~10 | Spring Data JPA Repository：`findByServiceGroup(group)` + `findByServiceCode(code)` | JpaRepository<, Long> ✓ |
| | `com.back.repository.gateway.ModelKeyRepository` | ~10 | Spring Data JPA Repository：`findByModelServiceIdOrderByIdAsc(serviceId)` | 同上 ✓ |
| | `com.back.repository.gateway.SearchGlobalConfigRepository` | ~8 | Spring Data JPA Repository：`findFirstByOrderByIdAsc()` 取单例 id=1 | 同上 ✓ |
| **业务实现层** | `com.back.infra.search.db.DbSearchConfigServiceImpl` | ~110 | 实现 SearchConfigService：注入 3 Repository → 组装 2 DTO 返回；无 @Profile 条件，默认唯一实现 | @Service + @RequiredArgsConstructor + final ✓ |
| **启动校验层** | `com.back.config.verifier.SearchConfigMigrationVerifier` | ~90 | `ApplicationReadyEvent` 监听器：启动时调用接口，打印 Profile / 实现类 / 渠道数 / 全局参数；不阻塞启动 | @Component + SLF4J ✓ |
| **DDL 脚本** | `resources/db/migration/V1__A0_init_model_service_tables.sql` | ~200 | Flyway PG 方言脚本：3 张表 CREATE + 预置 4 搜索引擎渠道 INSERT + 全局参数 INSERT | JSONB / SERIAL / schema=agent-study ✓ |
| **配置文件** | `application.yaml` + `application-dev.yaml` | ~10 | 原 `app.search` 段改为注释说明，指向 DB 数据字典；Flyway 配置 `spring.flyway.enabled=true` 等 | 无遗留 YAML 搜索配置 ✓ |
| **BackApplication** | `com.back.BackApplication` | ~10 行变更 | 合并 WebJpaConfig 内部类注解到主类：`@EnableJpaRepositories` + `@EnableJpaAuditing`，移除 `@Profile("!local")` 条件 | JPA 注解无条件激活 ✓ |

#### Flyway 脚本交付内容（V1__A0_init_model_service_tables.sql）

```sql
-- PostgreSQL 方言，schema=agent-study，Flyway 执行顺序 = V1
-- ⚠️ 前 12 周禁止编写任何 SQLite 方言兼容代码

-- 1) t_model_service（T-10）：渠道表，搜索 service_group='SEARCH' 与后续 LLM 渠道共用本表
CREATE TABLE IF NOT EXISTS t_model_service (
    id                  BIGSERIAL PRIMARY KEY,
    ms_code             VARCHAR(64) NOT NULL UNIQUE,        -- 业务主键 UUID，管理端展示
    ms_name             VARCHAR(128) NOT NULL,              -- 渠道名称
    service_group       VARCHAR(32) NOT NULL,               -- SEARCH / LLM / EMBEDDING / IMAGE
    protocol            VARCHAR(32) NOT NULL,               -- ANYSEARCH / BOCHA / DOUBAO / TAVILY / OPENAI / ...
    ms_base_url         VARCHAR(512) NOT NULL,              -- 上游 base URL
    ms_priority         INTEGER NOT NULL DEFAULT 1,         -- 优先级（越小越高）
    ms_weight           INTEGER NOT NULL DEFAULT 100,       -- 同层权重（+10 基础偏移避免 0）
    ms_status           VARCHAR(16) NOT NULL DEFAULT 'ENABLED', -- ENABLED / DISABLED_AUTO / DISABLED_MANUAL
    auto_ban            BOOLEAN NOT NULL DEFAULT TRUE,      -- 连续失败是否自动禁用
    fail_count          INTEGER NOT NULL DEFAULT 0,         -- 当前累计失败次数（P5 自动禁用用）
    model_mapping       JSONB,                              -- 模型名映射（LLM 组用，搜索可 NULL）
    extra_config        JSONB,                              -- Doubao AK/SK 等非通用字段
    ms_description      VARCHAR(500),
    created_at          TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by          BIGINT,
    updated_by          BIGINT
);
CREATE INDEX idx_ms_group_status ON t_model_service(service_group, ms_status);

-- 2) t_model_key（T-11）：多 Key 明细表
CREATE TABLE IF NOT EXISTS t_model_key (
    id                  BIGSERIAL PRIMARY KEY,
    mk_code             VARCHAR(64) NOT NULL UNIQUE,
    model_service_id    BIGINT NOT NULL REFERENCES t_model_service(id) ON DELETE CASCADE,
    mk_api_key_cipher   VARCHAR(512) NOT NULL,              -- AES-256-GCM 加密，ENC: 前缀
    mk_status           VARCHAR(16) NOT NULL DEFAULT 'ENABLED',
    mk_fail_count       INTEGER NOT NULL DEFAULT 0,         -- 单 Key 失败次数（A2 用）
    mk_priority         INTEGER NOT NULL DEFAULT 0,
    mk_expire_at        TIMESTAMP,
    mk_note             VARCHAR(255),
    created_at          TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_mk_service_id ON t_model_key(model_service_id);

-- 3) t_search_global_config：搜索全局参数（单例 id=1）
CREATE TABLE IF NOT EXISTS t_search_global_config (
    id                  BIGSERIAL PRIMARY KEY,
    route_strategy      VARCHAR(32) NOT NULL DEFAULT 'AGENT_DIRECTED',
    primary_engine      VARCHAR(32) NOT NULL DEFAULT 'ANYSEARCH',
    cross_validate_enabled   BOOLEAN NOT NULL DEFAULT TRUE,
    cross_validate_threshold DOUBLE PRECISION NOT NULL DEFAULT 0.92,
    cross_validate_min_engines INTEGER NOT NULL DEFAULT 2,
    vote_weights        JSONB,                              -- {anysearch:3, bocha:2, doubao:2, tavily:1}
    default_num_results INTEGER NOT NULL DEFAULT 10,
    updated_at          TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 4) 预置 4 条搜索引擎渠道（管理员仅需填 Key + 启用即可）
INSERT INTO t_model_service (ms_code, ms_name, service_group, protocol, ms_base_url, ms_priority, ms_weight, ms_status, auto_ban, ms_description) VALUES
('search-anysearch', 'AnySearch 主引擎', 'SEARCH', 'ANYSEARCH', 'https://api.anysearch.ai/v1', 1, 100, 'ENABLED', TRUE,  'AGENT_DIRECTED 默认主引擎，通用搜索首选'),
('search-bocha',     'Bocha 中文引擎',   'SEARCH', 'BOCHA',    'https://api.bocha.cn/search',    2, 80,  'ENABLED', TRUE,  '中文题库/阅读素材，配合 quiz/reading 类型'),
('search-doubao',    '字节 Doubao 引擎', 'SEARCH', 'DOUBAO',   'https://aquasearch.volces.com/v1',2, 80,  'ENABLED', TRUE,  'Doubao AK/SK 写入 extra_config，doc/mindmap/code 类型首选'),
('search-tavily',    'Tavily 学术引擎',  'SEARCH', 'TAVILY',   'https://api.tavily.com/search',   3, 60,  'ENABLED', FALSE, '备用引擎，非默认路由，AGENT_DIRECTED 不自动命中');

-- 5) 全局参数单例 id=1
INSERT INTO t_search_global_config (id, route_strategy, primary_engine, cross_validate_enabled, cross_validate_threshold, cross_validate_min_engines, vote_weights, default_num_results) VALUES
(1, 'AGENT_DIRECTED', 'ANYSEARCH', TRUE, 0.92, 2, '{"anysearch":3,"bocha":2,"doubao":2,"tavily":1}'::jsonb, 10);
```

#### 删除文件清单（简化架构，移除本地版）

| 文件/代码位置 | 删除原因 |
|-------------|---------|
| `back/src/main/resources/application-local.yaml` | 本地版整体延后至 M5，前 12 周不使用；任何本地版配置一律不写入 Git（M5 阶段按空模板重建） |
| `back/src/main/java/com/back/config/properties/SearchProperties.java` | YAML 搜索配置源废弃，统一走 DB |
| `back/src/main/java/com/back/infra/search/yaml/YamlSearchConfigServiceImpl.java` | YAML 搜索实现类，无存在意义；本地版 M5 再重建 |
| `BackApplication` 内部类 `WebJpaConfig` + `@Profile("!local")` 注解 | JPA 无条件激活；Profile 隔离前移至 M5 `application-local.yaml` 阶段 |
| `RustfsAutoConfiguration` / `RustFSFileStorageServiceImpl` 的 `@Profile("!local")` 注解 | RustFS 无条件激活；前 12 周仅 Web 版，不存在冲突场景 |
| `DbSearchConfigServiceImpl` 的 `@Profile("!local")` 注解 | 搜索 DB 实现是唯一实现；无需条件化 |

#### 编译与验证

```
✅ 编译：$env:JAVA_HOME='E:\JAVA\jdk\bellSoft\jdk-25.0.4'; cd back; mvn clean compile -DskipTests
   BUILD SUCCESS（Compiling 25 source files with javac [debug parameters release 25]）
✅ Profile 残留排查：grep -r "@Profile.*local" back/src —— 0 命中（所有条件注解已清除）
✅ 启动冒烟（依赖真实 PG 实例时）：SearchConfigMigrationVerifier 打印如下日志：
   ============================================================
     搜索配置验证（SearchConfigService 数据字典配置）
   ============================================================
     当前 Profile      : dev
     配置实现类        : DbSearchConfigServiceImpl (✅ 读数据字典 DB)
     预置搜索引擎渠道  : 4 条 (ANYSEARCH / BOCHA / DOUBAO / TAVILY)
     全局参数(id=1)    : AGENT_DIRECTED / 主引擎=ANYSEARCH / 交叉验证阈值=0.92 / 投票权重已加载
   ============================================================
✅ 后续接入方式：
   业务层 @RequiredArgsConstructor + final 字段注入 SearchConfigService，直接调用 3 方法，
   完全不感知 DB / YAML 差异；后续若再次引入 YAML 实现，仅新增 @Profile("local") 空壳 Impl，不改业务层一行代码。
```

---

## 三、数据模型交付清单（20 张表 + 3 向量 Collection，PostgreSQL 专用，含搜索全局表）

> **Web 版铁律**：第 1–12 周 Flyway 脚本**仅针对 PostgreSQL**（schema: agent-study）编写与测试；**严禁**前 12 周编写/调试任何 SQLite DDL。
> **管理端核心表（T-10~T-19）Web 版 PG 专用，本地版读 yaml 不建表**（详见本地版文档 §3）。

### 3.1 核心业务表（Web 版 PG，Flyway 脚本统一 PostgreSQL 方言）

| 编号 | 表名 | 用途 | 关键字段数 | 建表阶段（PG 版） | 业务使用阶段 |
|-----|-----|-----|----------|----------------|------------|
| T-01 | `t_user` | 用户表 | 6 | A0（M1 并行） | 全阶段共用 |
| T-02 | `t_student_profile` | 学生画像表（8 维度） | 14 | M1 | M2 Gate 1 后 |
| T-03 | `t_resource` | 资源表（5+ 类型） | 12 | M1 | M2 Gate 1 后 |
| T-04 | `t_learning_path` | 学习路径表 | 7 | M1 | M2 Gate 2 后 |
| T-05 | `t_path_node` | 路径节点表 | 8 | M1 | M2 Gate 2 后 |
| T-06 | `t_quiz_question` | 题目表 | 7 | M1 | M2 Gate 2 后 |
| T-07 | `t_quiz_submission` | 作答记录表 | 7 | M1 | M3 Gate 3 后 |
| T-08 | `t_assessment_report` | 评估报告表 | 6 | M1 | M3 Gate 3 后 |
| T-09 | `t_tutor_session` | 辅导会话表 | 5 | M1 | M3 Gate 3 后 |

### 3.2 管理端核心表（Web 版 PG 专用，A0 建表，v1.1 总表数 = 业务 9 + 管理端 11 = 20 张）

| 编号 | 表名 | 用途 | 关键字段数 | 建表阶段（PG 版） | 业务使用阶段 | 关键特性 |
|-----|-----|-----|----------|----------------|------------|---------|
| T-10 | `t_model_service` | 模型服务渠道配置表（含搜索 4 引擎） | 21 | **A0（第 1 批 · 2026-08-08 V1 已交付 ✅）** | A1 渠道 CRUD | `model_mapping` JSONB（LLM 名映射）；`extra_config` JSONB（Doubao AK/SK）；`service_group` × `priority` × `weight` 做加权选择；预置 4 条 `service_group='SEARCH'` 行 |
| T-11 | `t_model_key` | 多 Key 明细表（含搜索 API Key） | 12 | **A0（第 1 批 · 2026-08-08 V1 已交付 ✅）** | A2 多 Key 管理 | `mk_api_key_cipher` AES-256-GCM 加密，`ENC:` 前缀；单 Key `mk_fail_count` 禁用不影响同渠道；外键级联 DELETE |
| T-12 | `t_model_ability` | 模型能力表（复合主键） | 5 | P3 字典表扩展 | P3.2 + A1 配合 | (group, model, service_code) 复合主键；多对多：模型 ↔ 渠道 |
| T-13 | `t_channel_health` | 渠道健康表 | 12 | **A0（第 1 批 · V2 待追加）** | A4 健康监控 | **独立表避免主表膨胀**；仅保留 30 天；每 10 分钟并发度 5 写入 |
| T-14 | `t_test_task` | 测试任务表 | 8 | **A0（第 1 批 · V2 待追加）** | A3 测试工作台 | T1~T5 批量测试异步任务进度追踪 |
| T-15 | `t_audit_log` | 审计日志表 | 17 | **A0（第 1 批 · V2 待追加）** | A1 起全程写入 | before/after_snapshot 脱敏 JSON；confirmed 二次确认标记；不可修改/删除 |
| T-16 | `t_role_permission` | 角色权限表 | 5 | A7 权限收尾（V2 或 V3） | A7 权限落地 | 14 个三段式权限码：`{模块}:{资源}:{动作}` |
| T-17 | `t_task` | 长任务断点续传表 | 8 | M1 骨架（随业务表推进） | M4 集成优化 | 资源生成等长任务重启可恢复 |
| T-18 | `t_role` | 角色表 | 4 | A7 权限收尾 | A7 权限落地 | SUPER_ADMIN / ADMIN / STUDENT |
| T-19 | `t_user_role` | 用户角色关联表 | 4 | A7 权限收尾 | A7 权限落地 | 多对多，支持一人多角色 |
| **T-20（新增·v1.1）** | **`t_search_global_config`** | **搜索全局参数（单例 id=1）** | **9** | **A0（第 1 批 · 2026-08-08 V1 已交付 ✅）** | A5 搜索网关配置 | **单例表 id=1**：route_strategy / primary_engine / cross_validate_*（3 字段）/ vote_weights JSONB / default_num_results；AGENT_DIRECTED 路由策略硬约束不写入 YAML |

> **A0 第 1 批建表推进节奏（v1.1 修订）**：
> - ✅ **Flyway V1（2026-08-08 已交付，3/10 表完成）**：T-10 t_model_service + T-11 t_model_key + T-20 t_search_global_config（搜索配置迁移 3 张表先行，4 引擎渠道 + 全局参数 INSERT 预置）
> - 🔄 **Flyway V2（A0-2 推进中 · 待追加，6/10 表）**：T-13 t_channel_health + T-14 t_test_task + T-15 t_audit_log + T-01 t_user + T-16 t_role_permission + T-18 t_role + T-19 t_user_role（Gate 1 前全部 10 张管理端表 + T-01 用户表就位）
> - ⬜ **Flyway V3+（P3/M1 阶段 · 按需追加）**：T-12 t_model_ability + T-17 t_task
>
> 设计决策：先交付搜索配置 3 张表（让搜索配置落地 DB 单源），再集中补齐剩余 6 张管理端表，避免 A0 第 1 批一次性 9 张表开发周期过长、阻塞搜索配置迁移任务。

### 3.3 向量模型（统一 1024 维，Web 版接入 Milvus 3.0）

| Collection | 维度 | 用途 | Web 版接入阶段 | 相似度场景 |
|-----------|-----|-----|-------------|----------|
| `student_profile_vec` | 1024 | 学生画像向量 | M2-03（Gate 1 后） | 相似学生匹配 → 路径协同过滤 |
| `knowledge_point_vec` | 1024 | 知识点向量 | M2-07（Gate 1 后） | 知识点关联推荐、相似题推荐 |
| `resource_vec` | 1024 | 资源内容向量 | M2-06（Gate 1 后） | 资源检索、错题匹配对应讲解资源 |

> **本地版 zvec 向量库接入不在本阶段处理，移至本地版文档 M5-01。**

---

## 四、统一 API 网关实施路线（精简版，P0–P9 共 10 阶段 ~33 PD）

> **架构决策**：砍掉 ConvertRegistry 复杂协议转换，保留分发/控制/配置层 90% 价值。  
> 关键路径：`P0.1 → P0.2 → P0.3 → P3.1 → P4.1 → P4.2 → P5.2 → P5.4 → P6.1 → P7.3`（约 33 PD）  
> **4 组并行**：P3 提前启动、P4 ‖ P6、P7 ‖ P8、P9 按需接入不阻塞。

### 4.1 各阶段任务拆解

| 阶段 | 子任务 | 工作内容 | 预计 PD | 前置依赖 | 交付物 |
|-----|-------|---------|--------|---------|-------|
| **P0 前置准备** | P0.1 | 包结构创建：`com.back.gateway.{adaptor,channel,controller,filter,retry,model}` | 0.5 | — | Maven 模块骨架，包分层清晰 |
| | P0.2 | 枚举定义：RelayFormat、ApiType、ServiceGroup、PriorityLevel、KeyStrategy、ChannelStatus、ErrorType（**禁用@Data**） | 1 | P0.1 | 7 个枚举文件 + 单元测试 |
| | P0.3 | 数据模型骨架：RelayInfo（请求上下文）、ModelService、ModelKey、ModelAbility、ChannelHealth | 1.5 | P0.2 | 5 个 DTO/Entity + Lombok 注解合规检查 |
| | **P0 合计** | | **3 PD** | | |
| **P1 转换引擎** | — | **删除，工作量 0**（精简版砍掉 ConvertRegistry，模型名映射走 `t_model_service.model_mapping` 字段） | **-5 PD** | | |
| **P2 适配器接口** | P2.1 | `LlmAdaptor` 接口 + `DefaultOpenAiAdaptor` 默认直传实现（adaptRequest/adaptResponse 默认方法） | 1 | P0.3 | LlmAdaptor.java + DefaultOpenAiAdaptor.java |
| | P2.2 | Anthropic + Gemini 非 OpenAI 系适配器（各 100~200 行） | 1.5 | P2.1 | AnthropicAdaptor.java + GeminiAdaptor.java |
| | P2.3 | `SearchAdaptor` 接口定义（请求/响应标准化，供交叉验证用） | 0.5 | P2.1 | SearchAdaptor.java |
| | **P2 合计** | | **3 PD** | | |
| **P3 字典表扩展** | P3.1 | 渠道选择器 ChannelSelector：优先级分层 + 同层加权随机（+10 基础权重）+ 亲和性跳过；Yaml/Db 双版本实现（Web 版 DbChannelSelector 先完成，Yaml 版仅空壳留本地版） | 2 | P0.3, P2.1 | ChannelSelector.java + DbChannelSelector |
| | P3.2 | `t_model_ability` DDL + Repository + Service 层 | 1 | P3.1 | ModelAbility.java + Repository + Service |
| | **P3 合计** | | **3 PD** | | |
| **P4 控制器路由** | P4.1 | FilterChain：DistributeFilter（选渠道）+ TraceFilter（链路追踪）+ 限流 Filter | 1.5 | P3.1 | 3 个 Filter 注册，顺序正确 |
| | P4.2 | GatewayController：统一端点 `/v1/chat/completions` + `/v1/embeddings`；请求组装 → 选渠道 → 调用适配器；Web 版 profile=dev 读 DB | 2 | P4.1, P2.2 | GatewayController.java 单测覆盖率 ≥80% |
| | P4.3 | RelayFormat 标签识别 + 路由分发（预留 OpenAI/Claude/Gemini 入口，当前只开 OpenAI） | 0.5 | P4.2 | RelayFormat 枚举 + 路由分支 |
| | P4.4 | 统一异常处理 GatewayExceptionHandler：8 类 error_type 标准化映射 HTTP 状态 | 0.5 | P4.2 | 全局异常处理器 |
| | **P4 合计** | | **4.5 PD** | | |
| **P5 重试与故障转移** | P5.1 | RetryPolicy 配置类：L1 同层换渠道次数、L2 跨层降级阈值、L3 跨分组开关；指数退避 | 1 | P4.2 | RetryPolicy.java + 配置参数绑定 |
| | P5.2 | GatewayController.relay() 改造：三级重试循环 + 失败渠道黑名单（本次请求内） | 2 | P5.1 | relay() 方法改造 + 20+ 用例单测 |
| | P5.3 | 错误分类器：区分 NETWORK/AUTH/RATE_LIMIT/UPSTREAM_ERROR/PROTOCOL_ERROR/TIMEOUT → 决定是否可重试 | 1 | P5.2 | ErrorClassifier.java |
| | P5.4 | ChannelBanService：连续 3 次失败 → 异步禁用（`DISABLED_AUTO`）+ 写审计 + 发通知；手动恢复 | 2.5 | P5.3 | ChannelBanService.java + Scheduler |
| | P5.5 | L3 跨分组切换（延后至 P7 后，依赖亲和性成熟） | — | P7.3 | 暂不实现，仅预留分支 |
| | **P5 合计** | | **6.5 PD** | | |
| **P6 搜索整合** | P6.1 | AnySearch + Bocha SearchAdaptor（2 个主引擎）+ 交叉验证器 CrossValidator（余弦相似度 ≥0.92，≥2 引擎一致） | 2.5 | P2.3 | 2 个 SearchAdaptor + CrossValidator.java |
| | P6.2 | Doubao + Tavily SearchAdaptor（第 3、4 引擎）；不一致时 Doubao 追加投票 | 2 | P6.1 | 2 个 SearchAdaptor |
| | P6.3 | 搜索网关接入统一 GatewayController + SearchApiProperties AGENT_DIRECTED 策略保留 | 1 | P6.2 | /search 端点 + 路由策略 |
| | **P6 合计** | | **5.5 PD** | | **可与 P4 并行** |
| **P7 亲和性缓存** | P7.1 | AffinityCache 接口 + RedisAffinityCache 实现（Web 版）；key=`sessionId` → `service_code`，TTL=affinity_ttl（CaffeineAffinityCache 留空壳给本地版） | 1.5 | P5.2 | AffinityCache.java + RedisAffinityCache |
| | P7.2 | ChannelSelector 改造：命中亲和性则直接返回，未命中才走权重选择；写入缓存时机=首次成功响应 | 1 | P7.1 | ChannelSelector 增加 affinity 分支 |
| | P7.3 | 会话/用户双维度 key；失效策略=渠道被禁用时主动 evict；缓存一致性验证 | 1.5 | P7.2 | 集成测试：粘滞验证 + 禁用后 evict 验证 |
| | **P7 合计** | | **4 PD** | | |
| **P8 多 Key 模式** | P8.1 | KeyDispatcher：RANDOM / POLLING 策略；并发安全；单 Key 状态过滤（禁用/配额） | 1.5 | P7.1 可并行 | KeyDispatcher.java + 单测（3Key×100Req 分布验证） |
| | P8.2 | 单 Key fail_count 统计 + 单 Key 自动禁用（不影响同渠道其他 Key） | 1 | P8.1 | ChannelBanService 增加单 Key 分支 |
| | P8.3 | 多 Key 接入 GatewayController：选渠道 → 选 Key → 调用 → 失败重试换下一个 Key | 1 | P8.2 | GatewayController 集成 KeyDispatcher |
| | **P8 合计** | | **3.5 PD** | | **可与 P7 并行** |
| **P9 剩余适配器** | P9.1 | 通义千问/智谱/零一万物/Ollama 按需适配；90% 复用 DefaultOpenAiAdaptor，仅改模型名映射 | 2 | P4.4 | 按需 1~4 个 Adaptor 文件 |
| | P9.2 | embedding/image/rerank 分组 Adaptor（如果接入） | 1 | P9.1 | 对应分组 Adaptor |
| | **P9 合计** | | **3 PD** | | **按需接入，不阻塞主路径** |

### 4.2 网关模块文件清单（~50+ 文件，Web 版 Impl 先完成）

```
com.back.gateway/
├── adaptor/                      # 适配器层 ~12 文件
│   ├── LlmAdaptor.java
│   ├── SearchAdaptor.java
│   ├── DefaultOpenAiAdaptor.java
│   ├── AnthropicAdaptor.java
│   ├── GeminiAdaptor.java
│   ├── AnySearchAdaptor.java
│   ├── BochaSearchAdaptor.java
│   ├── DoubaoSearchAdaptor.java
│   ├── TavilySearchAdaptor.java
│   └── AdaptorFactory.java       // Spring Map 自动注入
├── channel/                      # 渠道层 ~10 文件
│   ├── ChannelSelector.java
│   ├── YamlChannelSelector.java  // @Profile("local") 空壳，本地版补齐
│   ├── DbChannelSelector.java    // profile=dev/prod，Web 版主力
│   ├── KeyDispatcher.java
│   ├── AffinityCache.java
│   ├── CaffeineAffinityCache.java // @Profile("local") 空壳
│   ├── RedisAffinityCache.java   // Web 版主力
│   ├── ChannelBanService.java
│   ├── ChannelHealthScheduler.java
│   └── ErrorClassifier.java
├── controller/                   # 控制层 ~5 文件
│   ├── GatewayController.java
│   └── GatewayExceptionHandler.java
├── filter/                       # 过滤器 ~4 文件
│   ├── DistributeFilter.java
│   ├── TraceFilter.java
│   ├── RateLimitFilter.java
│   └── FilterChainConfig.java
├── retry/                        # 重试层 ~3 文件
│   ├── RetryPolicy.java
│   ├── RetryContext.java
│   └── RetryLoop.java
└── model/                        # 数据模型 ~16 文件
    ├── RelayInfo.java
    ├── ModelService.java
    ├── ModelKey.java
    ├── ModelAbility.java
    ├── ChannelHealth.java
    ├── enum/ (7 个枚举)
    └── dto/ (~5 请求/响应 DTO)
```

---

## 五、管理端实施路线（A0–A8 共 9 阶段 ~26 PD，**优先实施**）

> **核心原则**：管理端是所有 LLM/Search 能力的总入口，**必须先于学生端业务落地**。  
> 关键路径 `A0 → A1 → A2 → A3 → A4 → A6 → A7 → A8`（~20 PD，占管理端总工期 77%）。  
> **4 组并行**：A3 测试 ‖ A4 健康、A5 搜索 ‖ A6 系统、A2 后半可启动、A7 在 A6 后收尾。

### 5.1 各阶段任务拆解（管理端优先，Web 版专用，与网关 P 系列穿插推进）

| 阶段 | 代号 | 工作内容 | 预计 PD | 前置依赖 | 交付物清单 | 对学生端的放行条件 |
|-----|------|---------|--------|---------|----------|----------------|
| ①前置准备 | **A0** | ① 权限架构：前端 router.beforeEach + v-perm；后端 FilterChain + @PreAuthorize；② 管理端 9 张表 DDL（T-10/11/13/14/15 + T-01/16/18/19）；③ Admin 登录 + JWT；④ 通用 Layout 组件（AdminLayout/Sidebar/Header/PermissionGuard） | 3 PD | 网关 P0.3 | 后端：SecurityConfig + 9 张 Flyway 脚本；前端：4 布局组件 + 路由守卫 | — |
| ②模型接入 | **A1** | 后端：ModelServiceController 6 个 REST（list/read/create/update/delete/toggle）；api_key AES-256-GCM 加密工具类；列表/详情脱敏 `sk-****1234`；编辑空值不修改；删除二次确认 + 审计；唯一性/URL 正则校验；前端：ModelServiceForm（协议联动 base_url 示例）+ ModelServiceTable + ModelServiceDetailTabs（4 Tab）；新增/编辑/详情/列表 4 页面 | 4 PD | A0 + 网关 P4.2 | 后端：Controller + Service + EncryptUtil + 审计切面；前端：4 页面 + 3 专用组件；验证：抓包返回不含明文 Key | ✅ 学生端可单渠道直连 LLM |
| ③多Key管理 | **A2** | 后端：ModelKeyService（列表/追加/删除/启停/策略 PUT）；单 Key fail_count；删除 Key 二次确认；KeyDispatcher 接入 ChannelSelector；前端：KeyManagerModal 弹窗 + KeyListCard 脱敏卡（配额进度条）；策略切换 RANDOM/POLLING 单选项；追加 Key 多行粘贴逐行去重 | 3 PD | A1 + 网关 P7.1 可并行 | 后端：ModelKey 相关 5 文件；前端：2 专用组件；验证：3Key×100Req 分布符合策略；禁用 1 Key 另外 2 个正常 | ✅ 学生端多 Key 高可用生效 |
| ④测试工作台 | **A3** | 后端：TestController 8 接口（T1连通性/T2鉴权/T3模型/T4协议/T5多Key/批量/任务进度/历史）；T3 LLM `max_tokens=1` ping + Search `num=1` test（配额保护）；批量测试异步线程池；T4 协议兼容测试（入口O→上游A/G schema校验）；前端：TestWorkbench 主组件 + TestResultCard（T1~T5 PASS/FAIL卡片）+ BatchTestPanel（并发度 1-10 滑块）+ ProgressSteps + LogViewer | 5 PD | A2 | 后端：8 接口 + TestTask 异步 Service；前端：工作台 + 批量 + 任务详情 + 历史 4 页面；验证：T3 请求体仅 1 Token | ✅ 学生端 Agent 上线前可一键自检渠道可用性 |
| ⑤健康监控 | **A4** | 后端：ChannelHealthScheduler（每10分钟、线程池=5并发）；ChannelBanService 异步禁用（连续3次FAIL→DISABLED_AUTO+triggered_ban=T+审计+通知）；手动恢复 reset_fail_count + 立即 1 次检测；HealthController 3 接口；前端：HealthDashboard 状态灯矩阵 + 折线图/饼图；HealthTimeline 最近 5 次时间轴；健康详情页（失败请求展开 Headers+Body前2KB + 手动恢复按钮） | 3 PD | **A4 与 A3 并行启动**，依赖 A1 完成 | 后端：Scheduler + BanService + 3 Health 接口；前端：看板 + 详情页；验证：mock 3 次失败→自动禁用；手动恢复→1 条 PASS | ✅ 学生端生产级稳定运行（故障自动转移） |
| ⑥搜索网关配置 | **A5** | 后端：SearchAdaptor 4 引擎配置 CRUD；AGENT_DIRECTED 路由策略说明；交叉验证参数（阈值/引擎数/投票权重）；前端：SearchEngineCard 4 卡片（AnySearch主+Bocha+Doubao+Tavily）+ CrossValidateSettings 参数表单；测试按钮 | 2 PD | A3/A4 + 网关 P6.3 | 后端：SearchConfigController；前端：2 专用组件；验证：AnySearch=A,Bocha=B→追加Doubao投票 | ✅ 学生端防幻觉交叉验证生效 |
| ⑦系统管理 | **A6** | 后端：UserController（list/role 调整）；AuditLogController（list/详情）；before/after_snapshot JSON 脱敏序列化器；前端：UserRoleTable（角色切换二次确认 ADMIN 降级提示）+ AuditLogTable + JsonDiffViewer（差异字段标红）+ PermissionMatrix（14 权限码矩阵复选框）+ ConfirmDialog 通用二次确认 | 3 PD | **A1 后全程并行**（独立模块，无业务依赖） | 后端：2 Controller + 1 序列化器；前端：5 通用/专用组件；验证：修改渠道→审计日志差异高亮 | — |
| ⑧权限落地（Web 版） | **A7** | 后端：14 三段式权限码 + t_role_permission 初始化 SQL；`@PreAuthorize("hasAuthority('xxx')")` 贴齐全部 30+ 管理端端点（对应设计文档 §5.3）；前端：Nuxt 版 `v-perm` 指令 + usePermission composable；React 版 `<PermGuard>` HOC + 同名 Hook；入口菜单根据 user_role 动态隐藏。**（Web 版专用，本地版路由守卫与构建剔除不在此处，见本地版文档 M5-03）** | 1.5 PD | A6 完成后，A1-A5 任一即可启动 | 后端：角色权限初始化 SQL + 注解全贴；前端：v-perm/PermGuard + Web 版路由守卫；验证：逐个移除权限码→后端 403；前端按钮级隐藏生效 | ✅ 管理端交付验收（Web 版 FR-6 权限 100%） |
| ⑨联调+文档（Web 版） | **A8** | Web 版全链路联调：新增渠道→T1~T5 一键测试→启用→健康检测→mock 3 次失败→自动禁用→告警→手动恢复；8 类错误自诊断 useErrorDiagnosis（NETWORK/AUTH/PERMISSION/KEY_INVALID/RATE_LIMIT/CHANNEL_DOWN/PROTOCOL/UPSTREAM_UNKNOWN）→ 排障建议卡片；管理端 Web 版用户手册；5 类测试用例文档；3min 管理端演示视频（Web 版）。**（本地版专用文档/脚本见本地版文档 M5-05）** | 3 PD | 收尾阶段，A1-A7 全部完成 + M4-06 Web 版 E2E 并行 | Web 版联调测试报告；操作手册 PDF；3min 演示视频 | ✅ 管理端 FR-6 整体验收（Web 版通过，配合 M4 打 Gate Web-Done） |

### 5.2 管理端关键交付指标（Web 版验收用）

| 指标 | 验收值 | 验证方法 |
|-----|-------|---------|
| 后端 API 数 | 30+ 专用端点 | 对照 §8.2 表逐项核对 |
| 前端页面数 | 18 页面 + 27 组件 | 对照 §7.2 / §7.3 逐项 |
| 前端状态层 | 8 个 Composable/Hooks | 对照 §7.4 清单 |
| 权限码覆盖率 | 14/14 三段式 100% | 移除权限→接口 403 |
| 5 类测试单测 | 100% 通过 | T1~T5 各 5+ 用例 |
| Key 加密强度 | AES-256-GCM；返回脱敏 `sk-****1234` | DB 验证 `ENC:` 前缀；抓包无明文 |
| 自动禁用触发 | 连续 3 次 FAIL→DISABLED_AUTO | mock 3 次→验证状态+审计 |
| 错误自诊断 | 8 类错误→对应排障卡片 | mock 各错误码→弹窗建议 |

### 5.3 管理端里程碑（4 个阶段门，用于放行学生端开发）

| 里程碑门 | 完成标志 | 放行的学生端任务 |
|---------|---------|---------------|
| **Gate 1（第 2 周末）** | A0 + A1 完成 + 网关 P0-P4 打通 → 渠道 CRUD 可用 + LLM 单渠道直连通 | M1 SPI 骨架 + M2 AgentOrchestrator + ProfileAgent 骨架（无需搜索） |
| **Gate 2（第 4 周末）** | A2 完成 + 网关 P7 亲和性 → 多 Key 切换 + 渠道粘滞生效 | M2 DocAgent / MindAgent / QuizAgent（无需交叉验证素材） |
| **Gate 3（第 6 周末）** | A3 + A4 完成 → 5 类测试工作台 + 自动禁用/恢复 | M2 路径规划 + M3 TutorAgent（全量渠道可用） |
| **Gate 4（第 8 周末）** | A5 完成 + 网关 P6 搜索整合 → CrossValidator 双引擎交叉验证 | M4 防幻觉三级校验接入 DocAgent/ReadingAgent |

---

## 六、学生端业务模块实施路线（M1–M4 共 4 里程碑，Web 版主线，依赖管理端 Gate 放行）

> **本阶段仅 Web 版 profile=dev/prod，本地版适配见《项目实施文档-本地版.md》M5。**

### 6.1 里程碑总览（按管理端 Gate 门对齐，Web 版先行）

| 里程碑 | 周期 | 核心交付 | 前置 Gate 门 | 验收标准 |
|-------|-----|---------|------------|---------|
| **M1 基础骨架** | 第 1–2 周 | Maven 多模块 + 5 SPI 接口 **Web 版 Impl** + 配置文件（公共 + dev）+ Flyway PG 核心表（T-01~T-09 + T-17）+ 网关 P0-P4 同步 | 无（与管理端 A0/A1 并行） | 后端 profile=dev 启动无报错；网关可透传 LLM 请求；SPI 接口定义冻结；本地版 Impl 仅空壳 @Profile("local") |
| **M2 核心 Agent** | 第 3–6 周 | AgentScope 编排 + ProfileAgent + DocAgent + Mind/Quiz/Reading/Code（4 并行）+ 知识图谱 + 路径规划 | Gate 1（A1 完成）→ Gate 2（A2 完成） | 画像 8 维度抽取；5 类资源稳定输出（搜索素材简化为单引擎）；路径先修关系正确；**仅 Web 版联调** |
| **M3 加分项 + 全量 UI** | 第 7–10 周 | TutorAgent + 评估引擎 + 薄弱点优化器 + 学生端 19 页面（Nuxt/React 双框架） | Gate 3（A3+A4 完成） | 多模态答疑（苏格拉底引导）；评估 5 维度雷达；19 页面 UI 全量联调通过；**仅 Web 版联调** |
| **M4 Web 版端到端验收** | 第 11–12 周 | CrossValidator 双引擎接入 + LLM 自检 + 举报闭环 + 内容安全 + 性能调优 + Web 版端到端测试 + A8 全链路联调 + 打基线 tag | Gate 4（A5 搜索整合完成）+ A7 Web 权限落地 | P99 响应达标；幻觉率 <5%（抽样 100 条）；管理端 FR-6 + 学生端 FR-1~5 **Web 版 100% 通过 E2E**；到达 **Gate Web-Done**；移交本地版适配 |

### 6.2 业务模块任务拆解（Web 版专用）

#### M1：基础骨架（第 1–2 周，与管理端 A0/A1 并行）

| 任务编号 | 工作内容 | 预计 PD | 交付物 |
|---------|---------|--------|-------|
| M1-01 | Maven 多模块搭建：`back/{common,gateway,profile,resource,path,tutor,assessment,admin,infra}` + `@Profile` 切换骨架 | 1 | pom.xml 多模块继承；Profile 注解占位 |
| M1-02 | 5 个 SPI 接口定义 + **Web 版 Impl 完成**（MilvusVectorStoreService / RustFSFileStorageService / RedisCacheService / DbModelConfigService / JwtSecurityFacade）；本地版 Impl 仅保留空壳类 + `@Profile("local")` 注解（不写实现逻辑） | 2 | 5 个 SPI 接口定义冻结；Web 版 5 个 Impl 类通过单测；本地版 5 个 Impl 空壳可编译 |
| M1-03 | 配置文件：`application.yaml`（公共）+ `application-dev.yaml`（PG/Redis/Milvus/DB/JWT，完整配置）；`application-local.yaml` 仅保留空模板（具体值本地版阶段填） | 1.5 | 2 份完整 yaml（公共 + dev）；local yaml 空模板占位 |
| M1-04 | 数据库初始化：Flyway **PG 版**脚本（T-01 t_user ~ T-09 t_tutor_session 业务表 + T-17 t_task 长任务表）+ schema=agent-study 配置；**禁用 SQLite 方言** | 1.5 | Flyway PG 脚本（JSONB / schema 前缀 / SERIAL 自增） |
| **M1 合计** | | **~6.5 PD** | |
> 注：原 M1-05（网关）、M1-06（Admin 登录）已上移至网关 P 系列与管理端 A0，不重复计算。

#### M2：核心 Agent（第 3–6 周，按 Gate 1 / Gate 2 分批次启动）

| 任务编号 | 工作内容 | 预计 PD | 前置 Gate | 交付物 |
|---------|---------|--------|---------|-------|
| M2-01 | AgentScope 集成：AgentOrchestrator 编排引擎；任务分解 / 分派 / 汇总 / 上下文传递 | 3 | Gate 1 | AgentOrchestrator.java |
| M2-02 | 画像 Agent（ProfileAgent）：8 维度槽位填充 Prompt；画像冲突检测（新/旧值加权/询问）；画像版本化快照 | 4 | Gate 1 | ProfileAgent.java + 8 维度单测 |
| M2-03 | t_student_profile 表 + Repository + Service；画像向量写入 student_profile_vec（Milvus，1024 维） | 2 | Gate 1 | StudentProfile 相关 5 文件 |
| M2-04 | DocAgent：大纲生成 → 搜索素材（Gate 1 单引擎，Gate 4 升级交叉验证）→ 流式 SSE 内容生成 → 事实一致性自检 → 敏感过滤 | 3.5 | Gate 1 | DocAgent.java + 防幻觉管道（Gate 4 升级） |
| M2-05 | MindAgent + QuizAgent + ReadingAgent + CodeAgent（**4 个可并行开发**） | 各 3 PD = 12 | Gate 2 | 4 个 Agent 类 + 资源表写入 |
| M2-06 | t_resource 表 + ResourceService；hallucination_score 字段预留；文件 SPI 落 RustFS | 2 | Gate 1 | Resource 相关 5 文件 |
| M2-07 | 知识图谱构建：先修关系边；知识节点嵌入 knowledge_point_vec | 2 | Gate 1 | KnowledgeGraphService.java |
| M2-08 | 路径规划算法三层：Layer1 图谱约束 → Layer2 画像相似学生匹配（Top-K） → Layer3 DQN 精排（简化版：规则 + 启发式初版） | 4 | Gate 2 | PathPlannerService.java |
| M2-09 | t_learning_path + t_path_node 表；学习路径 Service；资源推送触发条件表实现（4 种事件） | 2 | Gate 2 | LearningPath 相关 6 文件 |
| M2-10 | t_quiz_question 表 + QuizService（题库 CRUD + 组卷） | 1.5 | Gate 2 | Quiz 相关 4 文件 |
| **M2 合计** | | **~36 PD** | | **5 Agent 并行省 ~6 PD** |

#### M3：加分项 + 全量 UI（第 7–10 周，Gate 3 后全面启动）

| 任务编号 | 工作内容 | 预计 PD | 前置 Gate | 交付物 |
|---------|---------|--------|---------|-------|
| M3-01 | TutorAgent：4 类问题策略（概念/计算/代码/解题）；苏格拉底式引导（提示→分步→解析） | 4 | Gate 3 | TutorAgent.java |
| M3-02 | 图解生成：SVG 流程图/对比图生成（LLM 输出 Mermaid → 渲染 SVG） | 2 | Gate 3 | DiagramGenerator.java |
| M3-03 | t_tutor_session 表 + TutorService；辅导对话持久化（PG） | 1 | Gate 3 | Tutor 相关 4 文件 |
| M3-04 | AssessmentEngine：5 维度加权评分（知识掌握 35% + 行为 25% + 资源利用 15% + 能力迁移 20% + 情感 5%） | 3.5 | Gate 3 | AssessmentEngine.java |
| M3-05 | 薄弱点识别 + 学习方案优化器（3 种调整：路径插入补强节点 / 资源比例调整 / 节奏调整） | 2 | Gate 3 | LearningOptimizer.java |
| M3-06 | t_assessment_report + t_quiz_submission 表；评估报告 Service（PG） | 1.5 | Gate 3 | Assessment 相关 5 文件 |
| M3-07 | **学生端 Nuxt + React 各 19 页面**：画像对话+展示(2)、资源生成+详情+列表(3)、路径+节点(2)、辅导(1)、评估+答题(2)；共 10 核心页 + 9 辅助页（**仅 Web 版联调**） | 15 | M2 Agent 类完成即可并行 UI | 见 §7.1 清单 |
| **M3 合计** | | **~29 PD** | |

#### M4：Web 版端到端验收（第 11–12 周，Gate 4 后启动，**仅 profile=dev/prod**）

> **本阶段核心目标**：Web 版全链路 100% 通过，到达 **Gate Web-Done**，为本地版适配提供稳定基线。**本阶段严禁启动任何本地版工作。**

| 任务编号 | 工作内容 | 预计 PD | 前置 Gate | 交付物 |
|---------|---------|--------|---------|-------|
| M4-01 | 防幻觉第一关：CrossValidator 双引擎交叉验证接入 DocAgent/ReadingAgent 流水线 | 2 | Gate 4（A5 搜索整合） | DocAgent/ReadingAgent 改造接入交叉验证 |
| M4-02 | 防幻觉第二关：LLM 事实一致性自检 Prompt；置信度 0.9 阈值；<0.7 段落丢弃；0.7-0.9 重生成 | 2 | Gate 4 | HallucinationChecker.java |
| M4-03 | 防幻觉第三关：学生端「内容有误」举报按钮 → 管理端审核 → SFT 样本入库 | 1.5 | A6 审计日志 | ReportController + Audit |
| M4-04 | 内容安全过滤管道：AC 自动机敏感词（三级策略：提示/替换/拦截）+ 安全分类器阈值 0.85 | 2.5 | Gate 1 | ContentSafetyPipeline.java |
| M4-05 | 性能优化：亲和性缓存命中调优；流式 SSE 首 Token 优化；预计算热门评估维度；长任务断点续传 t_task 表 | 4 | P7/P8 网关完成 | 性能测试报告 + t_task 实现 |
| M4-06 | **Web 版端到端测试**：学生端全链路（画像→5资源→路径→辅导→评估）；管理端全链路（新增渠道→测试→启用→自动禁用→手动恢复）；8 类管理端错误自诊断验证 | 6 | A8 联调完成 | **Web 版 E2E 测试报告（全部 PASS 才可进入本地版阶段）** |
| M4-07 | 代码质量：单测覆盖率 ≥70%；Checkstyle/SpotBugs；GitFlow release 分支打基线 tag `v1.0.0-web-baseline` | 3 | M4-06 全部通过 | 覆盖率报告 + release 分支 + 基线 tag（**本地版阶段启动唯一凭证**） |
| M4-08 | Web 版文档：README + Web 部署手册（PG/Redis/Milvus/RustFS 初始化 + 环境变量注入）+ 管理端操作手册 + 5min 演示视频 | 2.5 | M4-06 全部通过 | docs/ 目录 Web 版文档（本地版文档见配套文档） |
| **M4 合计（到达 Gate Web-Done ✅）** | | **~23.5 PD** | | |

> **Gate Web-Done 放行的 4 个必要条件（缺一不可）**：
> ① Web 版 E2E 报告 100% PASS  
> ② 单测覆盖率 ≥70%  
> ③ Git 仓库已打 tag `v1.0.0-web-baseline`  
> ④ A8 管理端联调通过  
> 全部满足后，移交《项目实施文档-本地版.md》启动第 13–14 周适配工作。

---

## 七、前端实施清单（Web 版先行，100% 投入 front-nuxt / front-react）

> **Web-first 铁律**：第 1–12 周 100% 投入 Web 版前端；**严禁**创建 `front-nuxt-local` / `front-react-local` 子项目或编写任何本地版专用代码。本地版前端适配见配套文档 M5-03。

### 7.1 学生端页面（10 核心 + 9 辅助 = 19 页面，**仅 Web 版开发联调**）

> Nuxt 版 `front-nuxt` 用 Vue SFC + Pinia 4；React 版 `front-react` 用 TSX + valtio 2；方法签名一致，逻辑可双端复用。**页面 100% 在 Web 版环境下完成开发联调与 E2E 验证。**

| 分类 | 页面路由 | 核心组件/功能 | 开发阶段 |
|-----|---------|-------------|---------|
| **画像** | `/student/profile/chat` | @tdesign-vue-next/chat 组件；流式 SSE；槽位抽取可视化进度 | M3-07 |
| | `/student/profile/view` | ECharts 雷达图（8 维度）；易错点标签云；版本时间轴回溯 | M3-07 |
| **资源** | `/student/resource/generate` | 类型多选（DOC/MINDMAP/QUIZ/READING/CODE）；主题输入；百分比进度条（10%→30%→50%→70%→90%→100%）；取消按钮 | M2 完成后即可联调 |
| | `/student/resource/:id` | Markdown + KaTeX 数学 + Shiki 代码高亮；Markmap 思维导图交互；代码卡 Monaco 运行 | M3-07 |
| | `/student/resource/list` | TDesign 卡片网格；筛选：类型/标签/难度/时间；排序；分页 | M3-07 |
| **路径** | `/student/path/current` | Mermaid Gantt 图/流程图；节点状态（未学/进行中/已完成）；进度百分比 | M2-08 后 |
| | `/student/path/node/:nodeId` | 资源聚合页（5 类型 Tab 切换）；右侧 TutorChat 浮动助手；节点后测入口 | M3-07 |
| **辅导** | `/student/tutor/session/:id` | @tdesign-vue-next/chat 多模态消息；Markdown + 图解 SVG + 代码；苏格拉底按步骤解锁按钮 | M3-01 后 |
| **评估** | `/student/assessment/report` | ECharts 雷达图（5 维度评分）；薄弱点 Top-N 列表；优化建议卡片；历史对比折线 | M3-04 后 |
| | `/student/assessment/quiz/:id` | 答题页（选择/填空/简答/编程题 Monaco）；即时反馈；错题讲解卡；结果页评分分布 | M3-07 |
| 辅助 | 登录/注册/首页仪表盘/设置/收藏夹/学习日历/搜索中心/帮助中心/通知中心 | 共 9 页，TDesign 常规组件即可 | M3 中后期 |

### 7.2 管理端页面（7 模块 18 页面，Web 版专用）

详见 §5.1 各阶段交付；路由前缀 `/admin/*`，Web 版 JWT 鉴权 + v-perm/PermGuard 双重控制。

### 7.3 前端 27 组件清单（4 布局 + 8 通用 + 15 专用）

| 分类 | 组件名 | 用途 | Nuxt 版实现 | React 版实现 |
|-----|-------|-----|-----------|------------|
| **布局(4)** | `AdminLayout` | 侧边栏+顶栏+内容三栏 | Vue SFC | TSX FC |
| | `AdminSidebar` | 菜单树 + 折叠 + 权限动态渲染 | v-perm 指令 | PermGuard HOC |
| | `AdminHeader` | 头像/通知/退出/版本/帮助 | Pinia userStore | valtio userProxy |
| | `PermissionGuard` | 路由/元素级权限守卫 | 路由守卫 + 组件 | React Router 守卫 + HOC |
| **通用(8)** | `DesensitizedInput` | Key 脱敏输入（空值不修改） | Vue 自定义组件 | TSX 受控组件 |
| | `ConfirmDialog` | 二次确认（删除/禁用，倒计时） | TDialog 封装 | TDialog 封装 |
| | `HealthDot` | 健康灯（绿/黄/红/灰） | 4 状态 class | 4 状态 className |
| | `ProgressSteps` | T1→T5 步骤条，PASS/FAIL | TSteps 状态映射 | TSteps 状态映射 |
| | `LogViewer` | 请求/响应日志 + 复制按钮 | TTextarea + 折叠 | TTextarea + 折叠 |
| | `JsonDiffViewer` | before/after JSON 差异高亮 | diff 库渲染 | react-diff-viewer |
| | `StatusTag` | ENABLED/DISABLED_AUTO 状态标签 | TTag theme 映射 | TTag theme 映射 |
| | `BatchActionBar` | 批量测试/启用/禁用操作条 | 复选框联动 | 复选框联动 |
| **专用(15)** | `ModelServiceForm` | 渠道接入表单（协议→base_url 联动） | TForm 校验 rules | TForm rules |
| | `ModelServiceTable` | 渠道列表 + 行操作（编辑/测试/删除/开关） | TRT + v-perm | TRT + PermGuard |
| | `ModelServiceDetailTabs` | 4 Tab：基本/Key 列表/健康历史/测试历史 | TTabs | TTabs |
| | `KeyManagerModal` | 多 Key 管理弹窗 | TDialog + 嵌套表单 | TDialog + 表单 |
| | `KeyListCard` | Key 脱敏卡片 + 配额进度条 + 启停开关 | TCard + TProgress | TCard + TProgress |
| | `TestWorkbench` | 5 测试工作台主组件 | 组合式：左侧选 + 右侧结果 | 组合式：同上 |
| | `TestResultCard` | T1~T5 单测试 PASS/FAIL 结果卡 | 5 变体卡片 | 5 变体卡片 |
| | `BatchTestPanel` | 批量测试 + 并发度滑块 + 总进度条 | TSlider + 轮询 cb | TSlider + 轮询 cb |
| | `HealthDashboard` | 状态灯矩阵 + ECharts 趋势图 + Top5 失败 | 表格渲染矩阵 + ECharts | 同上 |
| | `HealthTimeline` | 最近 5 次健康检测时间轴 | TTimeline | TTimeline |
| | `AuditLogTable` | 审计日志表格 + 详情抽屉 JSON Diff | TRT + TDrawer | TRT + TDrawer |
| | `UserRoleTable` | 用户角色表格 + 角色切换二次确认 | TSelect + ConfirmDialog | TSelect + ConfirmDialog |
| | `PermissionMatrix` | 14 权限码矩阵复选框（预留） | 动态渲染复选框 | 同上 |
| | `SearchEngineCard` | 搜索引擎配置卡片 + AK/SK 加密 + 测试 | TCard + 内嵌表单 | TCard + 内嵌表单 |
| | `CrossValidateSettings` | 交叉验证参数表单（阈值/引擎数/投票权重） | TForm rules | TForm rules |

### 7.4 前端 8 个状态层（Vue Composable ↔ React Hooks 对应）

| 函数名 | 方法签名 | 状态后端 | 用途 |
|-----------|---------|---------|-----|
| `usePermission` | `hasPerm(code:string):boolean` / `filterMenu(routes):Route[]` | Pinia 4 / valtio 2 | 权限校验、按钮隐藏、菜单过滤 |
| `useDesensitize` | `maskKey(key:string):string` / `isUnchanged(input):boolean` | 纯函数 | Key 脱敏 `sk-****1234`、空值不修改检测 |
| `useConfirm` | `confirmDelete(opts):Promise<boolean>` / `confirmBan(...)` | Pinia dialogStore | 二次确认，Promise resolve=确认 |
| `useHealthPolling` | `startPolling(intervalMs,cb,stopWhen?)` / `stop()` | setInterval ref | 看板/测试结果轮询，SSE 优先降级轮询 |
| `useTestTask` | `runTest(type,params):taskId` / `pollProgress(taskId):Progress` | axios + SSE | 触发测试 + 进度追踪 |
| `useAuditLog` | `logSnapshot(before,after,opType)` | 纯函数（仅前端日志，后端以服务器为准） | before/after JSON 生成用于审计 |
| `useErrorDiagnosis` | `diagnose(errorCode:8类):{title,tips,actions[]}` | 映射表（8 类→建议卡片） | 错误自诊断：匹配错误码→排障建议 |
| `useAdminProfile` | `isLocal:ref` / `isAdmin:ref` / `redirectIfLocal()` | runtimeConfig + Pinia | 双版本兼容：**Web 版 isLocal=false，本地版重定向逻辑见配套文档** |

---

## 八、API 交付清单（Web 版专用）

### 8.1 学生端（9 核心端点 + 管理端 30+）

| 前缀 | 端点 | 方法 | 权限 | 说明 |
|-----|-----|-----|-----|-----|
| /api/v1 | `/profile/chat` | POST | STUDENT | 画像对话构建（SSE 流式） |
| | `/resource/generate` | POST | STUDENT | 资源生成请求（指定类型，返回 task_id + 进度） |
| | `/resource/{id}` | GET | STUDENT | 资源详情（渲染后 Markdown/JSON） |
| | `/resource/list` | GET | STUDENT | 资源库列表（筛选+分页） |
| | `/path/current` | GET | STUDENT | 当前学习路径（节点列表 + 进度） |
| | `/path/node/{nodeId}` | GET | STUDENT | 路径节点详情（聚合 5 类型资源） |
| | `/tutor/ask` | POST | STUDENT | 辅导提问（SSE 多模态流式） |
| | `/assessment/submit` | POST | STUDENT | 提交练习作答（评分+解析） |
| | `/assessment/report` | GET | STUDENT | 评估报告（5 维度雷达数据） |
| **网关内部** | `/v1/chat/completions` | POST | INTERNAL | OpenAI 协议统一入口（5 层网关） |
| | `/v1/embeddings` | POST | INTERNAL | 1024 维向量 embedding 入口 |
| | `/v1/images/generations` | POST | INTERNAL | 预留 |

### 8.2 管理端 30+ 端点（Web 版专用，JWT + @PreAuthorize 双验证）

**7 模块分类**：
- ①模型接入 CRUD（6 端点）：`/api/admin/v1/model-services` × list/read/create/update/delete/toggle
- ②多 Key 管理（5 端点）：`/keys` list/create/delete/toggle + `/keys/strategy` PUT
- ③5 类测试（8 端点）：T1~T5 单测 + 批量 + 任务进度 + 历史
- ④健康监控（3 端点）：dashboard + service read + recover POST
- ⑤系统管理（3 端点）：审计日志 list + 用户 list + 用户角色 PUT
- ⑥搜索网关配置（2 端点，预留）：4 引擎 CRUD + 交叉验证参数
- 合计：~27 核心 + 预留扩展 = 30+

---

## 九、关键路径与并行策略（Web 版 12 周，~81.5 PD）

### 9.1 整体关键路径（第 1–12 周 Web 版主线，Gate 1→Gate 2→Gate 3→Gate 4→Gate Web-Done）

```
【第 1–2 周 · Gate 1】核心基础设施（~10 PD）
  ├─ 网关关键路径：P0.1 → P0.2 → P0.3 → P3.1 → P4.1 → P4.2（打通 LLM 透传）
  ├─ 管理端关键路径：A0（权限架构+登录+9表DDL）→ A1（渠道 CRUD+加密脱敏）
  └─ 学生端并行：M1 骨架 Maven/SPI 接口定义（Web 版 Impl 完成）+ 配置 + Flyway PG 业务表
           │
           ▼ Gate 1 放行 ✅：渠道 CRUD 可用 → 学生端单渠道 LLM 可用
【第 3–4 周 · Gate 2】管理端多 Key + 学生端 Agent 启动（~14 PD）
  ├─ 管理端关键：A2（多 Key 管理）‖ A6 系统管理（并行独立模块）
  ├─ 网关关键：P2（Adaptor）→ P5（重试故障转移）→ P7.1（亲和性接口）
  └─ 学生端 Gate 1 放行：M2-01~03（Agent编排+画像Agent+画像表）
           │
           ▼ Gate 2 放行 ✅：多 Key 切换 → 学生端高可用
【第 5–6 周 · Gate 3】测试工作台 + 健康监控（~16 PD）
  ├─ 管理端关键：A3（测试工作台 8 接口）‖ A4（健康调度+自动禁用）【并行】
  ├─ 网关关键：P7（亲和性缓存）→ P8（多 Key 调度）【并行】
  └─ 学生端 Gate 2 放行：M2-04~10（DocAgent + 4 Agent并行 + 知识图谱 + 路径规划）
           │
           ▼ Gate 3 放行 ✅：5 类测试+自动禁用 → 学生端生产级
【第 7–8 周 · Gate 4】搜索网关 + 学生端 UI（~15 PD）
  ├─ 管理端关键：A5（搜索网关 4 引擎配置+交叉验证参数）
  ├─ 网关关键：P6（搜索整合 CrossValidator）
  └─ 学生端 Gate 3 放行：M3（TutorAgent+评估引擎 + 19 页面 UI 全量）
           │
           ▼ Gate 4 放行 ✅：双引擎交叉验证 → 防幻觉生效
【第 9–10 周 · Web 收尾上】防幻觉管道 + 性能优化（~12 PD）
  ├─ 管理端关键：A7（14 权限码落地 + Web 版路由守卫）
  ├─ 学生端关键：M4-01~05（CrossValidator + LLM 自检 + 举报 + 内容安全 + 性能）
  └─ 网关关键：P9 剩余适配器按需接入（不阻塞主路径）
           │
           ▼
【第 11–12 周 · Gate Web-Done】Web 版完整验收（~14.5 PD）
  ├─ 管理端关键：A8（Web 版全链路联调 + 操作手册 + 3min 管理端演示）
  ├─ 学生端关键：M4-06（Web 版 E2E 全场景 100% 通过，**否则禁止进入本地版阶段**）
  ├─ 公共收尾：M4-07（单测 ≥70% + 代码质量 + 打基线 tag v1.0.0-web-baseline）
  └─ 公共文档：M4-08（README + Web 部署手册 + 5min 学生端演示视频）
           │
           ▼ Gate Web-Done 放行 ✅（必须全部满足）：
           │  ① Web 版 E2E 报告 100% PASS
           │  ② 单测覆盖率 ≥70%
           │  ③ 已打 tag v1.0.0-web-baseline
           │  ④ A8 管理端联调通过
           ▼
           移交《项目实施文档-本地版.md》启动第 13–14 周适配
```

### 9.2 并行任务组汇总（管理端优先编排，共 7 组，Web 版专用）

| 组号 | 并行任务 | 节省 PD | 启动窗口 | 说明 |
|-----|---------|--------|---------|-----|
| **G1（管理端核心并行）** | A3 测试工作台 ‖ A4 健康监控 | ~3 | 第 5–6 周 | 同依赖 A2 完成后并行，2 人分工会面节省一半 |
| **G2（网关-管理端正交并行）** | 网关 P5 重试 ‖ 管理端 A1 渠道 CRUD | ~5 | 第 2–3 周 | P5 依赖 P4.2，A1 依赖 A0+P4.2，同一前置后两路分叉 |
| **G3（学生端 4 Agent 并行）** | MindAgent ‖ QuizAgent ‖ ReadingAgent ‖ CodeAgent | ~9 | 第 4–5 周 | DocAgent 完成后 4 人并行，画像/资源/路径独立 |
| **G4（系统管理全程并行）** | A6 系统管理（用户/审计） ‖ A1-A5 | ~3 | 第 2–8 周 | 独立模块，仅依赖 A0，与其他模块 0 耦合 |
| **G5（网关内部并行）** | P7（亲和性缓存） ‖ P8（多 Key 调度） | ~3.5 | 第 5–6 周 | 同依赖 P5.2 重试循环，各自独立开发 |
| **G6（双前端团队并行）** | 管理端 18 页面（React） ‖ 学生端 19 页面（Vue） | ~15 | 第 3–10 周 | 仅共用组件规范，API 接口独立，2 前端完全并行 |
| **G7（网关-搜索并行）** | 网关 P4（控制层） ‖ P6（搜索整合+CrossValidator） | ~5.5 | 第 4–6 周 | P4 依赖 P3.1，P6 仅依赖 P2.3 接口定义，可提前写搜索适配 |

### 9.3 建议团队分工（4–6 人团队，**第 1–12 周 100% Web 版资源**）

| 角色 | **第 1–12 周 · Web 版主线（100% 资源）** | 关键交付节点 |
|-----|----------------------------------------|-----------|
| **架构师/后端 TL**（1 人） | 100%：网关 P0-P9 关键路径 + SPI 接口定义冻结 + Web 版 Impl + 架构评审 + M4 Web 版 E2E 验收把关 + Gate Web-Done 一票否决 | 第 2 周末 Gate 1；第 12 周末 **Gate Web-Done**（一票否决） |
| **后端工程师 A**（1 人） | **前 6 周：70% 管理端 / 30% 学生端**：管理端 A0~A8（FR-6 全模块）；**后 6 周：50%/50%**：A7/A8 收尾 + 学生端 M4-01~04（防幻觉/内容安全） | 第 8 周末 A5+A7 交付；第 12 周末 Web 版 E2E 全通过 |
| **后端工程师 B**（1 人） | **前 6 周：30% 管理端 / 70% 学生端**：M1-M3 画像/资源/路径/辅导/评估 + 配合管理端联调；**后 6 周：100% 学生端**：M4-05（性能）+ M4-07（代码质量） | 第 10 周末 M3 全量完成；第 12 周末 Web 版单测 ≥70% |
| **前端工程师 A（Vue）**（1 人） | **100% Web 版 Vue**：front-nuxt 管理端 18 页（先完成）→ 学生端 19 页面 + 8 Composable；**M1 阶段完成 M4-08 Web 文档** | 第 6 周末管理端 UI 可用；第 10 周末学生端 UI 全量 |
| **前端工程师 B（React）**（1 人） | **100% Web 版 React**：front-react 管理端 18 页 + 27 组件 + 8 Hooks（前 6 周管理端优先）→ 学生端 React 版跟进 | 第 6 周末管理端 React 版演示可用；第 12 周末 React 版 UI 全量 |
| **测试工程师**（兼职 0.5 人） | **Web 版为主**：Gate 1/2/3/4 每门必测；M4-06 Web 版 E2E（10 学生场景 + 15 管理端场景）+ 性能压测（JMeter k6 P50/P95/P99）+ 安全测试 OWASP ZAP + Gate Web-Done 凭证签发 | 第 12 周末 Web 版 E2E 100% PASS（本地版启动前置条件） |

> **人力倾斜铁律**：
> 1. **前 12 周 = 100% Web 版**：严禁任何角色在第 1–12 周投入本地版适配，违者返工回溯。
> 2. **管理端先于学生端**：前 6 周（Gate 1~3）管理端人力占比 ≥55%，确保 FR-6 管理端能力先于学生端业务落地；Gate 3 通过后学生端人力占比提升至 60%+。
> 3. **本地版启动门槛**：第 13 周做本地版的**唯一凭证**是 M4-07 签发的 tag `v1.0.0-web-baseline`；如未达标，第 13 周时间让渡给 Web 版缺陷修复，项目整体延期。

---

## 十、风险管理（9 项高风险 + 缓解措施，Web 版专用）

| 风险编号 | 风险项 | 概率 | 影响 | 缓解措施 | 触发应对 |
|---------|-------|-----|-----|---------|---------|
| R-01 | LLM 生成幻觉率高（>10%） | 高 | 高 | ① CrossValidator 双引擎 AnySearch+Bocha 交叉验证，≥2 引擎一致才采信（余弦 ≥0.92）② LLM 自检置信度 ≥0.9 通过，<0.7 丢弃 ③ 学生端一键举报 → SFT 样本入库迭代 | 单测覆盖 hallucination_score 字段；抽样 100 条人工核验 |
| R-02 | 多智能体耗时 >45s P99 | 中 | 高 | ① 5 Agent 并行（CompletableFuture）② 流式 SSE 10%/30%/50% 进度即时反馈 ③ 亲和性缓存命中上游 prompt cache 降首 Token | 压测 50 并发；超时返回 task_id 供后续轮询 |
| R-03 | 外部 AI 服务不稳定/限流 | 中 | 高 | ① 网关 P5 三级故障转移（L1 同层换渠道/L2 跨层降级/L3 跨分组）② ChannelHealthScheduler 每 10 分钟并发 5 检测，连续 3 次禁用 ③ 多 Key RANDOM/POLLING 分摊限流 | 模拟 1 渠道宕机 → 验证自动切换备用 |
| R-04 | **API Key 泄露或脱敏不严** | 中 | 高 | ① AES-256-GCM 加密存储 DB（前缀 ENC:）② 列表/详情 100% 脱敏 `sk-****1234` ③ 提交空值不修改逻辑 ④ 所有写操作写 t_audit_log 含 IP/UA ⑤ HTTPS 强制传输 | 代码审计 + 抓包验证无明文 Key |
| R-05 | **前端绕过按钮级权限** | 低 | 高 | ① 后端 `@PreAuthorize("hasRole('ADMIN')")` **唯一可信源**，贴齐 §8.2 全部 30+ 管理端端点 ② 前端 v-perm 仅体验优化 ③ 所有写操作（POST/PUT/DELETE）后端 Service 层二次校验角色 | 移除前端按钮 → 用 Postman 直接发请求 → 验证 403 |
| R-06 | 自动禁用误封正常渠道 | 中 | 中 | ① fail_count = **连续** 3 次 FAIL 才触发（非累计）② 错误分类过滤：429 限流≠401 鉴权失败，429 不累加到 fail_count ③ 手动恢复按钮 1 秒生效 ④ 禁用时邮件/IM 通知 | 交替 PASS/FAIL 请求 → 验证不触发禁用 |
| R-07 | **Key 误删/渠道误禁用不可恢复** | 低 | 高 | ① 删除/禁用操作 ConfirmDialog 二次确认 + 10s 倒计时 ② before_snapshot/after_snapshot JSON 快照写审计日志（可手动回滚）③ 操作人 IP/UA 记录 ④ 关键操作邮件通知 ⑤ 逻辑删除（软删），不物理删除 | 测试：执行删除 → 审计日志含完整 before JSON |
| R-08 | 8 类管理端错误识别不及时 | 中 | 中 | ① 后端 error_type 标准化 8 分类 ② 前端 useErrorDiagnosis 映射表 → 排障建议卡片（title/tips/actions[]）③ 详情页「查看日志」直达 t_channel_health | mock 8 类错误 → 各弹出对应建议卡 |
| R-09 | Jackson 3 / Spring Boot 4.x 兼容性问题 | 中 | 高 | ① Jackson 3 去掉 `WRITE_DATES_AS_TIMESTAMPS` 配置（删除该条）② SSE 字段丢失：用 `SseEmitter.send()` 指定 MediaType，避免 Jackson 过滤器吞字段 ③ 枚举 + @Getter 代替 @Data | CI/CD 阶段 `mvn clean test` 全量跑 55+ 网关单测 |

> **本地版特有风险（如本地版误入管理后台、SQLite 类型不兼容等）不在此处，见配套文档 §8。**

---

## 十一、验收标准与验证清单（Web 版专用，Gate Web-Done 签发依据）

### 11.1 赛题需求对照（13 项核心 + 9 项管理端专项，Web 版全量）

| 需求 | 验证项 | 验收方法 |
|-----|-------|---------|
| **FR-1 画像** | 对话式 ≥6 维度 | 对话：「我大一计算机，编程弱，想走 AI」→ 抽取 专业/年级/编程基础/数学基础/目标方向/学习阶段 6+ 维度落表 |
| **FR-2 资源** | 多智能体 ≥5 种类型 | 输入「生成 CNN 学习资料」→ 交付 DOC + MINDMAP + QUIZ + READING + CODE 5 张资源卡，t_resource 表 resource_type 字段全 5 种 |
| **FR-3 路径** | 个性化路径 + 推送 | 画像：编程基础薄弱 → 路径节点前置「Python 基础」补强；节点后测 <60 分 → 推送同类简单文档 |
| **FR-4 辅导**（加分） | 多模态答疑 | 提问「CNN 准确率不上升」→ 苏格拉底引导 → 文字解释 + ReLU vs Sigmoid 图解 SVG + 修正代码 Diff |
| **FR-5 评估**（加分） | 多维评估闭环 | 连续学习 2 周 → 评估报告 5 维度雷达图；薄弱点「反向传播」→ 路径自动插入补强节点 |
| **FR-6 管理端** | 见下表 | 见下表 |
| **NFR-1 UI** | 美观/流式/卡片化 | LLM 流式逐字渲染；Markdown + KaTeX 公式 + Shiki 代码 + Markmap 导图；资源独立卡片可收藏导出 |
| **NFR-2 开源标注** | 设计文档 §10 技术栈清单 | 代码库 README / docs/开源组件清单.md 完整标注 30+ 组件名称/版本/协议/来源 |
| **NFR-3 防幻觉** | 三级校验 | ① 搜索素材：AnySearch=A, Bocha=B → 追加 Doubao 第三引擎投票 ② 文档 hallucination_score ≥0.9 ③ 举报功能可用 |
| **NFR-4 响应** | P99 + 进度追踪 | 画像回复 P99 ≤2.5s；文档生成 10%/30%/50%/70%/90% 进度 SSE 推送；取消按钮生效 |

### 11.2 管理端专项验证清单（Web 版 FR-6 验收用）

| 分类 | 验证项 | 期望结果 |
|-----|-------|---------|
| **① 权限** | 非 ADMIN 访问 /admin/* | HTTP 403 / 前端重定向 |
| | 移除 `model:service:delete` 权限码 | 删除按钮隐藏 + 后端 403 |
| **② 模型接入 CRUD** | 新增渠道 3 种协议 | DB api_key 字段以 `ENC:` 开头；service_code 唯一校验生效 |
| | 列表页 GET model-services | 返回 JSON 中 Key = `sk-****1234`，无明文 |
| | 编辑页 PUT：空 Key / 明文 Key | 空 → DB 值不变；明文 → DB 重新加密为新 `ENC:` |
| | 删除渠道：点击确认弹窗 | 写 t_audit_log，before_snapshot 含完整渠道 JSON |
| **③ 多 Key** | 3 Key，POLLING，100 请求 | 每个 Key 33±2 次命中 |
| | 禁用 1 个 Key → 发请求 | 另外 2 个 Key 正常响应，不 5xx |
| **④ 5 类测试** | T3 发送请求抓包 | 请求体含 `max_tokens: 1`；供应商控制台 Token 消耗 = 最小 8+1 |
| | T4 入口 O → 上游 Anthropic | 响应 schema 与 OpenAI 一致：choices[0].message.content 存在 |
| | 批量测试 10 渠道 × T1~T4，并发 5 | 进度百分比 0→25→50→75→100，与子任务完成数吻合 |
| **⑤ 健康监控** | 等待 30 分钟 | t_channel_health 写入 3 轮记录，每轮约 N 条（N=启用渠道数） |
| | mock 连续 3 次 FAIL | t_model_service.status = `DISABLED_AUTO`；triggered_ban=T；审计日志 1 条；模拟邮件发送 |
| | 点击「手动恢复」按钮 | 立即出现 1 条 PASS 健康记录；status 回到 ENABLED |
| **⑥ 系统管理** | 修改渠道权重 50→80 | 审计日志详情抽屉 → before `weight:50` / after `weight:80` 差异高亮 |
| | ADMIN → STUDENT 降级 | 弹窗「您将失去管理员权限，确定？」二次确认 |
| **⑦ 搜索网关** | AnySearch=A, Bocha=B（不一致） | 自动追加 Doubao 第三引擎，按 2:1 多数投票决定采信结果 |

---

## 十二、交付物清单（Web 版代码 + 文档 + 测试，Gate Web-Done 必达）

### 12.1 代码交付（Web 版专用，不含本地版适配代码）

| 模块 | 文件数 | 说明 |
|-----|-------|-----|
| 后端 back/ | ~300 Java 文件 | 8 业务模块 + gateway（~50）+ admin（~40）+ infra（~30）+ common（~20）；本地版 @Profile("local") Impl 仅空壳 |
| 前端 front-nuxt/ | ~80 .vue + ~30 .ts | 19 学生页 + 18 管理页 + 27 组件 + 8 Composable（纯 Web 版，不包含 local 适配代码） |
| 前端 front-react/ | ~80 .tsx + ~30 .ts | 双前端版本，组件名与方法签名对齐（纯 Web 版） |
| 配置文件 | ~10 | pom.xml / package.json × 2 / application.yaml（公共）/ application-dev.yaml（完整）/ Flyway V1~V10.sql（仅 PG 方言） |
| Git 里程碑 tag | 1 个 | **`v1.0.0-web-baseline`**（Web 版验收通过后签发，本地版阶段启动唯一凭证） |

> **本地版代码（front-nuxt-local / front-react-local / SQLite Flyway / application-local.yaml 填充 / 5 个 SPI 本地 Impl 实现）不在本阶段交付，见配套文档 M5。**

### 12.2 文档交付（Web 版专用，本地版文档见配套文档）

| 文档 | 路径 | 内容 |
|-----|-----|-----|
| 项目设计文档（母版） | `docs/项目设计文档.md` | 本实施文档的设计母版（12 章 + 附录） |
| **Web 版实施文档（本文件）** | `docs/项目实施文档-Web版.md` | 12 章节 Web 版 12 周全流程实施指导 |
| **本地版实施文档（配套）** | `docs/项目实施文档-本地版.md` | 第 13–14 周 M5 适配收尾（Gate Web-Done 后启动） |
| 开源组件清单 | `docs/开源组件清单.md` | 设计文档 §10 技术栈清单导出，满足 NFR-2 |
| Web 版部署手册 | `docs/部署手册-Web版.md` | 环境变量（API Key 注入）、profile=dev 启动命令、PG/Redis/Milvus/RustFS 初始化、Nginx 配置 |
| 管理端操作手册 | `docs/管理端操作手册.md` | 新增渠道→测试→启用→健康→自动禁用→恢复 图文步骤；5 类测试用例说明；8 类错误排障 |
| API 文档 | `docs/api.html`（或 Swagger UI） | SpringDoc OpenAPI，30+ 管理端 + 9 学生端 + 3 网关内部端点 |
| GitFlow 分支规范 | `docs/GITFLOW.md` | main / develop / feature/* / release/x.y.z 流程；10 个 feature/gateway-* 分支规范 |

### 12.3 测试交付（Web 版专用，本地版回归见配套文档）

| 测试类型 | 数量 | 工具 |
|---------|-----|-----|
| 网关单测（P0-P8） | 75+ | JUnit 5 + MockMvc |
| 管理端后端单测（A0-A8） | 100+ | JUnit 5 |
| 业务模块单测（画像/资源/路径/辅导/评估） | 80+ | JUnit 5 + AgentScope 测试工具 |
| E2E 学生端全链路 | 10 场景 | Playwright（profile=dev） |
| E2E 管理端全链路（新增→测试→启用→禁用→恢复） | 15 场景 | Playwright（profile=dev，JWT 登录） |
| 性能压测报告 | 1 份 | JMeter / k6：P50/P95/P99 + 并发 50 |
| 安全测试报告 | 1 份 | OWASP ZAP：XSS/SQLi/权限绕过/Key 泄露扫描 |
| **Gate Web-Done 凭证** | 1 份 | 测试工程师 + 架构师双签字的 E2E 全 PASS 报告 → 触发打 tag `v1.0.0-web-baseline` |

---

> **Web 版文档完**  
> 本文档为 **Web 部署版（profile=dev/prod）第 1–12 周** 独立维护的实施指导，与《项目实施文档-本地版.md》严格解耦。  
> **严禁**在第 1–12 周越界处理本地版适配工作；必须 4 个 Gate Web-Done 条件全部满足后，方可启动配套文档的 M5 阶段。
>
> 代码库根目录：`e:\JAVA\work\web\zc\agent`  
> 关键代码引用路径：
> - 后端 pom.xml：[back/pom.xml](file:///e:/JAVA/work/web/zc/agent/back/pom.xml)
> - 网关模块（已有 P0-P5 代码）：`back/src/main/java/com/back/gateway/`
> - 前端 package.json：[front-nuxt/package.json](file:///e:/JAVA/work/web/zc/agent/front-nuxt/package.json) / [front-react/package.json](file:///e:/JAVA/work/web/zc/agent/front-react/package.json)
> - 配套文档：[项目实施文档-本地版.md](file:///e:/JAVA/work/web/zc/agent/docs/%E9%A1%B9%E7%9B%AE%E5%AE%9E%E6%96%BD%E6%96%87%E6%A1%A3-%E6%9C%AC%E5%9C%B0%E7%89%88.md)
