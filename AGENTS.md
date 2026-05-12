# AGENTS.md — Moss (LXD Container Cluster Management)

## Architecture (3 packages, no monorepo tooling)

- **`backend/`** — FastAPI (Python 3.11) on port 8000. Serves REST + WebSocket. PostgreSQL, Redis, Celery. Docker Compose managed.
- **`frontend/`** — Vue 3 + Vite + Element Plus + Pinia. SPA built to `frontend/dist/`, served by nginx.
- **`agent/`** — FastAPI agent on each LXD host (port 9100). Manages containers via LXC CLI.

These are independent packages — each has its own `requirements.txt` / `package.json`. No shared workspace, no root package manager.

## Developer commands

### Backend
```bash
docker compose -f backend/docker-compose.yml up -d
docker compose -f backend/docker-compose.yml run --rm backend python scripts/init_data.py
docker compose -f backend/docker-compose.yml run --rm backend alembic upgrade head
```

### Frontend
```bash
cd frontend
npm install
npm run dev       # Dev server on :5173, proxies /api → localhost:8000
npm run build     # Output to dist/ (served by nginx in production)
```

### Agent
Deploy code to `/opt/lxd-agent/` on each LXD host, configure `/etc/lxd-agent/config.yaml`, then start the systemd service.

## Important gotchas

- **`.env` values use Docker service names**: `postgres` and `redis` are hostnames inside the Docker Compose network. Copy `backend/.env.example` to `backend/.env` and customize.
- **`init_data.py` bypasses Alembic**: The seed script calls `Base.metadata.create_all()` directly. Tables may exist even if Alembic migrations haven't been run.
- **Default admin credentials**: Change immediately after first deployment.
- **Frontend dev proxy**: Vite dev proxies `/api` → `http://localhost:8000` and `/ws` → `ws://localhost:8000`. Production nginx proxies to `backend:8000`.
- **Celery beat heartbeat**: Runs `check_heartbeat` every 30s. `HEARTBEAT_TIMEOUT_SECONDS` (default 30) should align.
- **Agent token auth**: Backend ↔ Agent uses `X-Agent-Token` header. Set tokens in both the DB seed and agent's `config.yaml`.
- **No linter/test suite**: No CI workflows configured.

## Deployment

### Backend + Frontend
```bash
# Copy and customize environment
cp backend/.env.example backend/.env

# Start stack
docker compose -f backend/docker-compose.yml up -d

# Seed database
docker compose -f backend/docker-compose.yml run --rm backend python scripts/init_data.py
```

### Agent
```bash
# Copy and customize agent config
cp agent/config.yaml.example /etc/lxd-agent/config.yaml

# Deploy agent code to /opt/lxd-agent/ on each host
# Start systemd service
systemctl enable --now lxd-agent
```