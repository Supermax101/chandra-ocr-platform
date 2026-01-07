.PHONY: help build up down logs shell migrate test clean

help:
	@echo "Chandra OCR - Available commands:"
	@echo "  make build    - Build Docker images"
	@echo "  make up       - Start all services"
	@echo "  make up-gpu   - Start all services with GPU support"
	@echo "  make down     - Stop all services"
	@echo "  make logs     - View logs"
	@echo "  make shell    - Open shell in API container"
	@echo "  make migrate  - Run database migrations"
	@echo "  make test     - Run tests"
	@echo "  make clean    - Remove all containers and volumes"

build:
	docker compose build

up:
	docker compose up -d

up-gpu:
	docker compose --profile gpu up -d

down:
	docker compose down

logs:
	docker compose logs -f

shell:
	docker compose exec api bash

migrate:
	docker compose exec api alembic upgrade head

test:
	docker compose exec api pytest

clean:
	docker compose down -v --remove-orphans
