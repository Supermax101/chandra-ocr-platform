# Chandra OCR Platform - Technical Specification

## Overview
A production-grade OCR platform built on Chandra OCR that provides PDF to Markdown conversion with enterprise features.

## Tech Stack
- **Backend**: FastAPI (Python 3.11+)
- **Database**: PostgreSQL with SQLAlchemy ORM
- **Queue**: Redis + Celery for async job processing
- **OCR Engine**: Chandra OCR with vLLM backend
- **Frontend**: React + TypeScript + Tailwind CSS
- **Containerization**: Docker Compose
- **Authentication**: API Key based

## Architecture

### Services
1. **API Service** (FastAPI) - Port 8000
2. **Worker Service** (Celery) - Background job processing
3. **vLLM Service** - Chandra OCR inference
4. **PostgreSQL** - Port 5432
5. **Redis** - Port 6379
6. **Frontend** (React) - Port 3000

### Directory Structure
```
/backend
  /app
    /api/v1          # API routes
    /core            # Config, security, database
    /models          # SQLAlchemy models
    /schemas         # Pydantic schemas
    /services        # Business logic
    /workers         # Celery tasks
  /migrations        # Alembic migrations
  /tests

/frontend
  /src
    /components      # React components
    /pages           # Page components
    /hooks           # Custom hooks
    /services        # API client
    /types           # TypeScript types

/storage
  /uploads           # Uploaded PDFs
  /outputs           # Processed outputs
```

## Database Schema

### Organizations (Multi-tenant)
- id: UUID (PK)
- name: VARCHAR(255)
- created_at: TIMESTAMP
- updated_at: TIMESTAMP

### API Keys
- id: UUID (PK)
- organization_id: UUID (FK)
- key_hash: VARCHAR(255)
- key_prefix: VARCHAR(8) - for identification
- name: VARCHAR(255)
- rate_limit_per_minute: INTEGER (default 60)
- is_active: BOOLEAN
- created_at: TIMESTAMP
- last_used_at: TIMESTAMP

### Jobs
- id: UUID (PK)
- organization_id: UUID (FK)
- status: ENUM(pending, processing, completed, failed)
- input_file_path: VARCHAR(500)
- output_file_path: VARCHAR(500)
- page_count: INTEGER
- pages_processed: INTEGER
- error_message: TEXT
- webhook_url: VARCHAR(500)
- created_at: TIMESTAMP
- started_at: TIMESTAMP
- completed_at: TIMESTAMP

### Usage Records
- id: UUID (PK)
- organization_id: UUID (FK)
- api_key_id: UUID (FK)
- job_id: UUID (FK)
- pages_processed: INTEGER
- processing_time_ms: INTEGER
- created_at: TIMESTAMP

## API Endpoints

### Authentication
All endpoints require `X-API-Key` header.

### Jobs
- `POST /api/v1/jobs` - Create new OCR job (upload PDF)
- `GET /api/v1/jobs` - List jobs (paginated)
- `GET /api/v1/jobs/{id}` - Get job status
- `GET /api/v1/jobs/{id}/result` - Download result (MD/HTML/JSON)
- `DELETE /api/v1/jobs/{id}` - Cancel/delete job

### Organizations
- `GET /api/v1/org` - Get organization info
- `GET /api/v1/org/usage` - Get usage statistics

### API Keys
- `POST /api/v1/keys` - Create new API key
- `GET /api/v1/keys` - List API keys
- `DELETE /api/v1/keys/{id}` - Revoke API key

### Health
- `GET /health` - Health check
- `GET /health/ready` - Readiness check

## Job Processing Flow
1. Client uploads PDF via `POST /api/v1/jobs`
2. API validates file, stores in `/storage/uploads`
3. Job record created with status=pending
4. Celery task queued
5. Worker picks up job, runs Chandra OCR
6. Output saved to `/storage/outputs`
7. Job status updated to completed
8. Webhook called if configured
9. Client polls or receives webhook

## Rate Limiting
- Default: 60 requests/minute per API key
- Configurable per key
- Uses Redis for distributed counting

## Configuration (Environment Variables)
```
# Database
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/chandra_ocr

# Redis
REDIS_URL=redis://localhost:6379/0

# Chandra OCR
CHANDRA_METHOD=vllm
VLLM_API_BASE=http://localhost:8001/v1
VLLM_MODEL_NAME=chandra

# Storage
STORAGE_PATH=/storage
MAX_UPLOAD_SIZE_MB=100

# Security
SECRET_KEY=your-secret-key
API_KEY_LENGTH=32
```

## Docker Services
```yaml
services:
  api:        # FastAPI application
  worker:     # Celery workers
  redis:      # Message broker & cache
  postgres:   # Database
  chandra:    # vLLM inference server
  frontend:   # React application
```
