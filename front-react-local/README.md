# Agent Lab Local Frontend

Local 版主前端，使用 React 19、TypeScript、Vite、TDesign React 和 Valtio。界面面向常见桌面与横向平板，不提供手机端专用布局，也不展示头像或账户资料。

## 当前模块

- 通用聊天：与学习画像相互独立的普通对话工作区。
- 学习任务：多画像、分类搜索、切换、重命名、归档及独立学习对话。
- 资源库：统一管理 Agent 生成和本地导入的文档、图片、视频，支持搜索、筛选、收藏、归档和详情预览。
- 服务配置：大语言、图像、视频、向量模型和固定搜索供应商配置原型。
- 偏好设置与主题编辑：四套预设主题、自定义颜色、本地背景图片、透明度/柔化调节；自定义配置存入 Local SQLite，图片 Blob 存入 IndexedDB，localStorage 只缓存当前主题 ID。

当前画像、分类和服务配置仍主要使用 React 内存状态；主题配置已接入 Local FastAPI 与 SQLite。

## 开发命令

```powershell
npm install
npm run dev -- --host 127.0.0.1 --port 3001
npm run build
npm run lint
```

当前联调约定使用 `http://127.0.0.1:3001`；端口由启动参数指定，`vite.config.ts` 未硬编码前端端口。该配置将 `/api` 代理到 `http://127.0.0.1:8000`，也可通过 `VITE_API_BASE_URL` 覆盖 API 地址。

## 目录

```text
src/
├─ api/                     # Axios 客户端和统一响应类型
├─ features/chat/           # 通用聊天
├─ features/learning/       # 学习画像工作区
├─ features/resources/      # 文档、图片、视频资源库
├─ features/theme-editor/   # 自定义主题与背景编辑器
├─ features/service-config/ # 模型与搜索配置
└─ themes/                  # 主题定义与管理
```

新增界面应沿用现有 TDesign 组件和主题变量，避免引入账户中心、管理员入口或手机端交互分支。
