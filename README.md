# Backend Data Pipeline

A three-service stack:
- **mock-server (Flask)** serves mock customer data from JSON on port 5000.
- **pipeline-service (FastAPI)** ingests data via `dlt` into PostgreSQL and exposes read APIs on port 8000.
- **postgres** stores customers.

## Prerequisites
- Docker Desktop running
- Python 3.10+ (only needed for local runs)
- Git

## Run the stack
```bash
docker-compose up --build
```

Services:
- Flask: http://localhost:5000/api/customers?page=1&limit=5
- FastAPI docs: http://localhost:8000/docs

## Workflow
1. Start services: `docker-compose up -d`
2. Verify mock data: `curl "http://localhost:5000/api/customers?page=1&limit=5"`
3. Ingest into Postgres: `curl -X POST http://localhost:8000/api/ingest`
4. Query stored data: `curl "http://localhost:8000/api/customers?page=1&limit=5"`

## Project layout
```
docker-compose.yml
mock-server/
  app.py
  data/customers.json
  Dockerfile
  requirements.txt
pipeline-service/
  main.py
  database.py
  models/customer.py
  services/ingestion.py
  Dockerfile
  requirements.txt
```

## Notes
- Pagination params: `page` (>=1) and `limit` (1..100).
- `/api/ingest` auto-paginates through the mock server and performs an upsert (merge) keyed on `customer_id`.
- `date_of_birth` is stored as an ISO date string to keep ingestion simple and avoid driver casting issues; all other fields follow the spec types.
- Environment variables:
  - `DATABASE_URL` (provided in `docker-compose.yml`)
  - `MOCK_SERVER_URL` (defaults to `http://localhost:5000`, overridden in compose for container-to-container calls)
