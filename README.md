# Moss LXD

LXD 容器集群管理系统 — 将多台服务器上的 LXD 容器管理统一到一个 Web 平台，通过资源配额记账杜绝超分崩溃。

## 架构概览

```
┌─────────────────────────────────────────────────────┐
│                  管理服务器 (Docker Compose)           │
│  ┌─────┐  ┌──────────┐  ┌─────┐  ┌─────────┐       │
│  │Nginx│─►│ FastAPI  │  │Redis│◄─┤  Celery  │       │
│  │ :80 │  │  :8000   │  │:6379│  │ Worker   │       │
│  └─────┘  └────┬─────┘  └──┬───┘  └─────────┘       │
│                  │           │      ┌──────────┐     │
│  ┌──────────┐   │           └──────┤  Celery  │     │
│  │PostgreSQL│◄──┘                   │   Beat   │     │
│  │  :5432   │                       └──────────┘     │
│  └──────────┘                                         │
│                                                       │
│  ┌────────────┐     ┌────────────┐                   │
│  │    LXD     │     │   Agent    │                    │
│  │ (容器运行时) │◄───►│  :9100    │                    │
│  └────────────┘     └────────────┘                   │
└─────────────────────────────────────────────────────┘

┌─────────────────────┐     ┌─────────────────────┐
│   计算服务器 B       │     │   计算服务器 C ...   │
│  ┌──────┐ ┌───────┐ │     │                     │
│  │ LXD  │ │Agent  │ │     │    (同构)            │
│  └──────┘ └───────┘ │     │                     │
└─────────────────────┘     └─────────────────────┘
```

三层架构：
- **Backend** — FastAPI (Python 3.11)，PostgreSQL + Redis + Celery，提供 REST + WebSocket API
- **Frontend** — Vue 3 + Vite + Element Plus + Pinia，SPA 应用，中英文国际化
- **Agent** — FastAPI 守护进程，部署在每台 LXD 主机上，管理容器生命周期和 iptables 端口转发

## 功能特性

### 核心功能
- **容器全生命周期管理**：创建、启动、停止、删除 LXD 容器
- **资源配额防超分**：PostgreSQL 行锁保证并发安全，CPU/内存精确记账
- **跨服务器复制与迁移**：快照 → 导出 → HTTP 传输 → 导入 → 创建，源容器可选保留或删除
- **模式切换**：计算模式 ↔ 文件传输模式，热更新无需重启
- **用户审批流程**：注册 → 管理员审批（分配端口和服务器权限）→ 使用
- **实时监控**：Agent 每 10s 心跳上报，WebSocket 实时推送服务器资源和容器状态

### 安全特性
- JWT 认证 + bcrypt 密码哈希
- 登录失败锁定（用户永久锁定 / 管理员临时锁定）
- API 限流（注册 5次/小时/IP）
- Agent Token 认证
- 全操作审计日志

### 管理功能
- 用户管理（审批、禁用、解锁、密码重置）
- 服务器管理（在线/离线/维护状态）
- 容器全局管理（强制停止/删除）
- 镜像模板管理
- 系统配置管理
- 操作日志查询

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Vue 3 + Vite + Element Plus + Pinia + Vue I18n + ECharts |
| 后端 | Python 3.11 + FastAPI + SQLAlchemy 2.0 + Alembic + Celery |
| 数据库 | PostgreSQL 15 |
| 缓存/队列 | Redis 7 |
| Agent | Python + FastAPI + LXC CLI + iptables + psutil |
| 部署 | Docker Compose + systemd |

## 快速开始

### 1. 环境准备

```bash
# 安装 Docker 和 LXD
apt install -y docker.io docker-compose-plugin
snap install lxd && lxd init
```

### 2. 后端配置

```bash
cd backend
cp .env.example .env
# 编辑 .env，至少修改 SECRET_KEY
```

### 3. 启动后端

```bash
docker compose up -d
docker compose run --rm backend python scripts/init_data.py
```

### 4. 前端

```bash
cd frontend
npm install
npm run dev     # 开发模式
npm run build   # 生产构建
```

### 5. Agent 配置

```bash
cp agent/config.yaml.example /etc/lxd-agent/config.yaml
# 编辑 config.yaml，填入 server_id、central_server_url、agent_token
systemctl enable --now lxd-agent
```

## 项目结构

```
Moss_LXD/
├── backend/              # FastAPI 后端
│   ├── app/              # 应用代码
│   │   ├── models/       # ORM 模型
│   │   ├── schemas/      # Pydantic 模型
│   │   ├── routers/      # API 路由
│   │   ├── services/     # 业务逻辑
│   │   ├── tasks/        # Celery 任务
│   │   ├── middleware/    # 限流、登录锁定
│   │   └── utils/        # JWT、Redis 工具
│   ├── alembic/          # 数据库迁移
│   ├── nginx/            # Nginx 配置
│   ├── scripts/          # 初始化脚本
│   ├── .env.example      # 环境变量模板
│   ├── Dockerfile
│   └── docker-compose.yml
├── frontend/             # Vue 3 前端
│   ├── src/              # 源码
│   └── package.json
├── agent/                # LXD Agent
│   ├── app/              # Agent 代码
│   ├── config.yaml       # 配置模板
│   ├── config.yaml.example  # 配置示例
│   └── lxd-agent.service # systemd 服务
├── 服务器管理系统.md       # 技术规格说明书
├── 后端代码架构文档.md     # 后端架构文档
├── 前端交付文档.md         # 前端架构文档
├── 部署计划文档.md         # 部署文档
└── AGENTS.md             # 开发指南
```

## License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.