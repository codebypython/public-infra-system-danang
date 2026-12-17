# Đà Nẵng Public Infrastructure System

`public-infra-system-danang` is a geospatial platform for managing public infrastructure, reporting incidents, and coordinating municipal maintenance across Đà Nẵng, Vietnam.

## Overview

The platform connects residents, municipal operators, field teams, and administrators through a shared infrastructure map and incident management workflow. It combines 3D GIS visualization, AI-assisted incident reporting, real-time status updates, and field dispatch.

The project covers eight districts: Hải Châu, Sơn Trà, Thanh Khê, Liên Chiểu, Cẩm Lệ, Ngũ Hành Sơn, Hòa Vang, and Hoàng Sa.

## Architecture

The Next.js frontend communicates with the FastAPI backend over HTTP and WebSocket connections. The backend manages application workflows, spatial data, AI inference requests, and asynchronous tasks.

```text
Next.js 16 + MapLibre GL JS
            |
     HTTP / WebSocket
            |
      Nginx Gateway
            |
     FastAPI Backend
            |
            +-- PostgreSQL 16 / PostGIS 3.4
            +-- YOLOv8 AI Service
            +-- Redis 7 / Celery Worker / Celery Beat
            +-- MinIO
            +-- Meilisearch
```

| Component | Technology | Responsibility |
| --- | --- | --- |
| Frontend | Next.js 16, React 19, TypeScript, Tailwind CSS | Role-based interfaces and application workflows |
| 3D GIS | MapLibre GL JS | Interactive maps, infrastructure visualization, and spatial overlays |
| Backend | Python 3.12+, FastAPI, Pydantic v2 | REST APIs, authentication, and business logic |
| Database | PostgreSQL 16, PostGIS 3.4 | Persistent storage and geospatial queries |
| Data access | SQLAlchemy 2 async, GeoAlchemy2, Alembic | Database access, spatial models, and schema migrations |
| AI service | FastAPI, YOLOv8, OpenCV | Image inference and incident classification |
| Background processing | Celery, Celery Beat, Redis 7 | Asynchronous jobs and scheduled tasks |
| Real-time communication | Socket.IO | Incident and task status updates |
| Object storage | MinIO | Incident images and maintenance evidence |
| Search | Meilisearch | Infrastructure and record search |
| Infrastructure | Docker Compose, Nginx | Service orchestration and request routing |

### Repository Structure

```text
public-infra-system-danang/
├── backend/          FastAPI backend and Celery tasks
├── ai-service/       YOLOv8 inference service
├── frontend/         Next.js web application
├── infra/            Docker Compose and infrastructure configuration
├── scripts/          Development and environment management scripts
├── docs/             Architecture and implementation documentation
└── .github/          CI/CD workflows
```

## Key Features

| Role | Capabilities |
| --- | --- |
| Citizen | Explore the 3D infrastructure map, submit AI-assisted incident reports, track ticket progress, and view public alerts. |
| Operator | Review incoming reports, verify AI classifications, monitor incidents, and dispatch nearby field teams. |
| TaskForce | Receive assignments, perform GPS check-ins, upload watermarked before-and-after photos, and plan routes. |
| Admin | Manage infrastructure assets, digital twin data, users, surveillance integrations, and operational analytics. |

Additional capabilities include spatial asset queries, construction and flood overlays, air quality information, and real-time incident updates.

## Local Quickstart and Docker Setup

### Prerequisites

- Docker Desktop on Windows or macOS, or Docker Engine with the Compose plugin on Linux.
- At least 8 GB RAM; 16 GB recommended.
- At least 10 GB of available disk space.
- Available ports: `1025`, `3000`, `5432`, `6379`, `7700`, `8000`, `8001`, `8025`, `9000`, and `9001`.

Run all setup commands from the repository root unless otherwise specified.

### Start the Full Stack

**Windows (PowerShell)**

```powershell
.\start.cmd
```

Alternatively:

```powershell
.\scripts\start.ps1
```

**macOS, Linux, or WSL**

```bash
./scripts/start.sh
```

Alternatively, with Make installed:

```bash
make start
```

The startup scripts automatically:

1. Check Docker availability.
2. Create `.env` from `.env.example` and generate `SECRET_KEY`.
3. Build and start the application and supporting services.
4. Wait for PostgreSQL and apply Alembic migrations.
5. Seed development data, including eight districts, four demo accounts, approximately 200 assets, and 20 sample reports.
6. Display local service URLs and demo account details.

For first-time Windows environment setup, see [SETUP-ROADMAP.md](./SETUP-ROADMAP.md).

### Local Services

| Service | URL |
| --- | --- |
| Web application | [http://localhost:3000](http://localhost:3000) |
| Backend API documentation | [http://localhost:8000/docs](http://localhost:8000/docs) |
| AI service documentation | [http://localhost:8001/docs](http://localhost:8001/docs) |
| MinIO Console | [http://localhost:9001](http://localhost:9001) |
| MailHog | [http://localhost:8025](http://localhost:8025) |
| Meilisearch | [http://localhost:7700](http://localhost:7700) |

### Docker Compose Management

Inspect running services:

```bash
docker compose -f infra/docker-compose.yml ps
```

Follow service logs:

```bash
docker compose -f infra/docker-compose.yml logs -f
```

Stop the stack without removing persistent volumes:

```bash
docker compose -f infra/docker-compose.yml down
```

The repository also provides platform-specific management commands:

| Action | Windows (PowerShell) | macOS / Linux |
| --- | --- | --- |
| Start services | `.\scripts\start.ps1` | `make start` |
| Stop services | `.\scripts\stop.ps1` | `make stop` |
| Follow logs | `.\scripts\logs.ps1` | `make logs` |

### Environment Configuration

Use `.env.example` as the configuration reference. The startup scripts generate the local `.env` file automatically.

Keep `.env` out of version control. Replace development credentials and generated secrets before deploying to a shared or production environment.

## Local Development

To run application services outside Docker, install Python 3.12+, Node.js compatible with Next.js 16, and npm. Use separate Python virtual environments for the backend and AI service because both expose an `app` package.

Configure the local environment to connect to the Docker-hosted data services. Start each application service in a separate terminal from the repository root.

### 1. Start Supporting Services

```bash
docker compose -f infra/docker-compose.yml up -d db redis minio meilisearch
```

### 2. Backend

With the backend virtual environment activated:

```bash
cd backend
python -m pip install -e ".[dev]"
alembic upgrade head
python -m app.scripts.seed_danang
uvicorn app.main:app --port 8000 --reload
```

Run the seed command when initializing a development database.

### 3. AI Service

With the AI service virtual environment activated:

```bash
cd ai-service
python -m pip install -e .
uvicorn app.main:app --port 8001 --reload
```

### 4. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

This development configuration starts the web and API services independently. Use the full Docker stack when testing Celery workers, scheduled tasks, or other infrastructure integrations.

## Verification and Testing

Run each test suite from its corresponding service directory with the appropriate virtual environment activated.

### Backend

Install development dependencies and run the test suite:

```bash
cd backend
python -m pip install -e ".[dev]"
pytest
```

Run linting and coverage checks:

```bash
ruff check app tests
pytest --cov=app --cov-report=term-missing
```

The backend configuration defines an 80% minimum coverage threshold. Integration tests that depend on PostgreSQL or containerized services require the corresponding infrastructure to be available.

### AI Service

Install the service and test runner, then execute the test suite:

```bash
cd ai-service
python -m pip install -e . pytest
pytest
```

### Frontend

```bash
cd frontend
npm install
npm run typecheck
npm run test -- --run
npm run build
```

Run end-to-end tests with the application and required Playwright browsers available:

```bash
npm run test:e2e
```

### Smoke Checks

After starting the Docker stack, verify that the containers are running and both API documentation endpoints respond:

```bash
docker compose -f infra/docker-compose.yml ps
curl -fsS -o /dev/null http://localhost:8000/docs
curl -fsS -o /dev/null http://localhost:8001/docs
```

Open the web application and confirm that the map loads, seeded infrastructure assets are visible, and a demo account can sign in.

## Documentation

- [Architecture](./docs/architecture.md)
- [Revival Plan and Verification Gates](./docs/REVIVAL_PLAN.md)
- [Environment Setup Roadmap](./SETUP-ROADMAP.md)

## License

Internal — Đà Nẵng Smart City Project.