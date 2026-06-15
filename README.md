# TeamFlow — 智能团队任务协作平台

> 对标飞书项目 / Trello 的全栈课程设计项目，支持看板拖拽、实时协作、AI 智能助手、数据驾驶舱。

---

## 功能概览

| 模块 | 功能 |
|---|---|
| **看板视图** | 拖拽排序、自定义列、任务卡片（优先级色条、标签、截止日期） |
| **任务管理** | 子任务、依赖关系、标签、工时统计、操作日志 |
| **甘特图** | 基于时间轴的任务条，按优先级着色，支持周末高亮 |
| **日历视图** | 月视图，按截止日期展示任务 |
| **数据驾驶舱** | 饼图、趋势图、燃尽图、成员工作量柱状图（ECharts） |
| **实时协作** | WebSocket 推送任务变更、编辑状态、在线用户 |
| **RBAC 权限** | 系统级（超管/管理员/用户）+ 项目级（管理员/成员/访客） |
| **文件管理** | MinIO 对象存储、版本管理、回滚 |
| **审计日志** | 全平台操作留痕，支持按类型/资源/用户筛选 |
| **AI 智能助手** | 豆包大模型驱动：项目一键生成、任务智能拆解、周报生成、描述补全、评论润色、全局对话 |
| **限流 & 缓存** | Redis 滑动窗口限流、缓存装饰器、分布式锁 |

---

## 技术栈

| 层 | 技术 |
|---|---|
| **前端** | Vue 3.4 + TypeScript 5 + Vite 5 + Element Plus + Pinia + ECharts 5 |
| **后端** | FastAPI 0.110+ (async) + SQLAlchemy 2.0 + Pydantic v2 |
| **数据库** | MySQL 8.0 + Redis 7 |
| **消息队列** | RabbitMQ 3 + Celery |
| **对象存储** | MinIO |
| **实时通信** | python-socketio + socket.io-client |
| **AI 大模型** | 豆包 (Doubao) API |
| **部署** | Docker Compose 一键启动 |

---

## 快速开始

### 1. 克隆项目

```bash
git clone <repo-url>
cd TeamFlow
```

### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env，填入豆包 API Key 等敏感信息
```

### 3. 一键启动

```bash
docker compose up -d
```

首次启动会自动：
- 拉取并启动 MySQL、Redis、RabbitMQ、MinIO
- 构建后端 FastAPI 镜像并在 8000 端口启动
- 构建前端 Nginx 镜像并在 80 端口启动

访问地址：

| 服务 | 地址 |
|---|---|
| 前端页面 | http://localhost |
| Swagger 文档 | http://localhost:8000/docs |
| ReDoc 文档 | http://localhost:8000/redoc |
| RabbitMQ 管理 | http://localhost:15672 |
| MinIO 控制台 | http://localhost:9001 |

### 4. 初始化数据库表

```bash
docker compose exec backend alembic upgrade head
```

---

## 项目结构

```
TeamFlow/
├── docker-compose.yml          # 一键编排所有服务
├── .env.example                # 环境变量模板
├── backend/
│   ├── Dockerfile
│   ├── main.py                 # FastAPI 应用入口
│   ├── requirements.txt
│   ├── alembic.ini             # 数据库迁移配置
│   ├── init.sql                # 数据库初始化脚本
│   └── app/
│       ├── api/                # REST API 路由层
│       │   ├── auth.py         # 认证（注册/登录/刷新/重置密码）
│       │   ├── projects.py     # 项目 CRUD + 看板列管理 + 成员管理
│       │   ├── tasks.py        # 任务 CRUD + 排序 + 筛选 + 子任务/依赖
│       │   ├── files.py        # 文件上传/下载/版本管理
│       │   ├── notifications.py
│       │   ├── stats.py        # 数据驾驶舱统计接口
│       │   ├── audit.py        # 管理员审计日志查询
│       │   └── ai.py           # AI 智能助手（6 个端点）
│       ├── core/               # 核心基础设施
│       │   ├── config.py       # Pydantic Settings 全局配置
│       │   ├── database.py     # SQLAlchemy 异步引擎
│       │   ├── security.py     # JWT 双令牌 + bcrypt
│       │   ├── dependencies.py # FastAPI 依赖注入（认证 + RBAC）
│       │   ├── redis_client.py # Redis 连接池 + 令牌黑名单
│       │   ├── socketio_server.py  # WebSocket 事件处理
│       │   ├── response.py     # 统一 API 响应格式
│       │   └── exceptions.py   # 全局异常处理
│       ├── models/             # SQLAlchemy ORM 模型（12 张表）
│       ├── schemas/            # Pydantic 请求/响应校验
│       ├── services/           # 业务逻辑层
│       │   ├── ai_service.py   # 豆包 API 封装（6 个 AI 能力）
│       │   ├── auth_service.py
│       │   ├── project_service.py
│       │   ├── task_service.py
│       │   ├── file_service.py
│       │   └── notification_service.py
│       ├── dao/                # 数据访问层
│       ├── middleware/         # 访问日志 + 限流中间件
│       ├── tasks/              # Celery 异步任务
│       └── utils/              # Redis 工具（缓存/限流/分布式锁）
└── frontend/
    ├── Dockerfile
    ├── nginx.conf              # Nginx SPA 配置 + API 代理
    ├── vite.config.ts          # Vite 构建 + 代理配置
    └── src/
        ├── api/                # Axios 接口封装（auth/project/task/file/notification/stats/ai）
        ├── components/         # 通用组件（AiChat/AiProjectGenerator/AiWeeklyReport）
        ├── composables/        # 组合式函数（useWebSocket）
        ├── layouts/            # 布局组件（MainLayout 侧边栏 + 顶栏）
        ├── router/             # Vue Router（10 条路由 + 鉴权守卫）
        ├── stores/             # Pinia 状态管理（user/project/task）
        ├── utils/              # Axios 封装（自动刷新令牌）+ 工具函数
        ├── assets/styles/      # 全局 SCSS（Apple 设计风格）
        └── views/
            ├── login/          # 登录页
            ├── register/       # 注册页
            ├── dashboard/      # 个人工作台
            ├── profile/        # 个人中心
            └── project/        # 项目功能页
                ├── BoardView.vue        # 看板视图（核心页面）
                ├── TaskDetailDialog.vue # 任务详情弹窗
                ├── TaskListView.vue     # 任务列表视图
                ├── DashboardView.vue    # 数据驾驶舱（ECharts）
                ├── GanttView.vue        # 甘特图视图
                ├── CalendarView.vue     # 日历视图
                ├── MembersView.vue      # 成员管理
                └── FilesView.vue        # 文件管理
```

---

## AI 功能配置

在 `.env` 文件中设置以下变量即可启用 AI 智能助手：

```env
DOUBAO_API_KEY=your-doubao-api-key
AI_ENABLED=true
```

未配置 API Key 时，所有 AI 功能自动降级为友好提示，**不影响主业务流程**。

---

## API 概览

| 模块 | 端点 | 说明 |
|---|---|---|
| 认证 | `POST /api/v1/auth/register` | 用户注册 |
| 认证 | `POST /api/v1/auth/login` | 登录获取双令牌 |
| 认证 | `POST /api/v1/auth/refresh` | 刷新 access_token |
| 项目 | `GET /api/v1/projects` | 项目列表 |
| 项目 | `POST /api/v1/projects` | 创建项目 |
| 看板 | `GET /api/v1/projects/{id}/boards` | 看板列管理 |
| 任务 | `GET /api/v1/tasks/board/{board_id}` | 看板任务 |
| 任务 | `POST /api/v1/tasks` | 创建任务 + AI 补全 |
| 统计 | `GET /api/v1/stats/project/{id}/overview` | 项目进度概览 |
| AI | `POST /api/v1/ai/generate-project` | AI 项目生成 |
| AI | `POST /api/v1/ai/breakdown-task` | AI 任务拆解 |
| AI | `POST /api/v1/ai/weekly-report` | AI 周报 |
| AI | `POST /api/v1/ai/chat` | 全局 AI 对话 |
| AI | `POST /api/v1/ai/autocomplete` | 描述智能补全 |
| AI | `POST /api/v1/ai/polish` | 评论润色 |

完整 API 文档请启动后端后访问 http://localhost:8000/docs

---

## 许可证

MIT License — 本作品为课程设计项目，仅供学习交流使用。
