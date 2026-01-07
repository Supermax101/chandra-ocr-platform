# Chandra OCR Platform

Production-grade OCR API powered by [Chandra OCR](https://github.com/datalab-to/chandra) - one of the best open-source OCR models that handles complex tables, forms, handwriting with full layout preservation.

## Features

- **REST API**: Upload PDFs, process asynchronously, download results
- **Multiple Output Formats**: Markdown, HTML, JSON
- **Async Processing**: Celery-based job queue for reliable processing
- **Multi-tenant**: Organizations with API key authentication
- **Usage Tracking**: Per-organization usage statistics
- **Webhooks**: Get notified when jobs complete
- **Rate Limiting**: Configurable per API key
- **CLI Tool**: Admin commands and direct processing

## Quick Start

### Prerequisites

- Docker & Docker Compose
- GPU (recommended) or CPU with sufficient RAM
- Hugging Face token (for model download)

### Setup

1. Clone and configure:
```bash
cd "CHANDRA OCR"
cp .env.example .env
# Edit .env with your settings
```

2. Start services:
```bash
# Without GPU (uses CPU inference)
make up

# With GPU (recommended)
make up-gpu
```

3. Create organization and API key:
```bash
docker compose exec api chandra-server admin create-org "My Org"
docker compose exec api chandra-server admin create-key <org-id> --name "Production Key"
```

4. Test the API:
```bash
curl -X POST "http://localhost:8000/api/v1/jobs" \
  -H "X-API-Key: YOUR_API_KEY" \
  -F "file=@document.pdf"
```

## API Endpoints

### Jobs
- `POST /api/v1/jobs` - Upload PDF and create OCR job
- `GET /api/v1/jobs` - List jobs (paginated)
- `GET /api/v1/jobs/{id}` - Get job status
- `GET /api/v1/jobs/{id}/result?format=md` - Download result
- `DELETE /api/v1/jobs/{id}` - Cancel/delete job

### API Keys
- `POST /api/v1/keys` - Create new API key
- `GET /api/v1/keys` - List API keys
- `DELETE /api/v1/keys/{id}` - Revoke API key

### Organization
- `GET /api/v1/org` - Get organization info
- `GET /api/v1/org/usage` - Get usage statistics

### Health
- `GET /api/v1/health` - Health check
- `GET /api/v1/health/ready` - Readiness check

## CLI Commands

```bash
# Admin commands
chandra-server admin create-org "Organization Name"
chandra-server admin create-key <org-id> --name "Key Name"
chandra-server admin list-orgs
chandra-server admin stats

# OCR processing
chandra-server ocr process document.pdf --output ./output --format md

# Server commands
chandra-server api start --port 8000
chandra-server api worker --concurrency 4
```

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     Chandra OCR Platform                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│    ┌─────────────┐         ┌─────────────┐                      │
│    │    API      │────────▶│    Redis    │                      │
│    │  (FastAPI)  │         │   (Queue)   │                      │
│    └──────┬──────┘         └──────┬──────┘                      │
│           │                       │                              │
│           │                       ▼                              │
│           │              ┌─────────────┐                        │
│           │              │   Celery    │                        │
│           │              │   Worker    │                        │
│           │              └──────┬──────┘                        │
│           │                     │                                │
│           │                     ▼                                │
│           │              ┌─────────────┐                        │
│           │              │  Chandra    │                        │
│           │              │    OCR      │                        │
│           │              │   (vLLM)    │                        │
│           │              └─────────────┘                        │
│           │                                                      │
│           ▼                                                      │
│    ┌─────────────┐                                              │
│    │ PostgreSQL  │                                              │
│    │ (Jobs, Keys)│                                              │
│    └─────────────┘                                              │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## Configuration

See `.env.example` for all configuration options:

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection | `postgresql+asyncpg://...` |
| `REDIS_URL` | Redis connection | `redis://localhost:6379` |
| `CHANDRA_METHOD` | OCR method (vllm/hf) | `vllm` |
| `MAX_UPLOAD_SIZE_MB` | Max PDF size | `100` |
| `SECRET_KEY` | API secret key | (required) |

## Development

```bash
# Install dependencies
cd backend
pip install -e ".[dev]"

# Run API locally
uvicorn app.main:app --reload

# Run tests
pytest
```

## License

MIT License
