import os
from typing import Any, Dict, List

import dlt
import requests
from dlt.destinations import postgres
from datetime import datetime, date


def fetch_customers(mock_server_url: str, page_size: int = 50) -> List[Dict[str, Any]]:
    """Pull all customers from the mock Flask server using its pagination."""
    customers: List[Dict[str, Any]] = []
    page = 1

    while True:
        resp = requests.get(
            f"{mock_server_url}/api/customers",
            params={"page": page, "limit": page_size},
            timeout=10,
        )
        resp.raise_for_status()
        payload = resp.json()
        data = payload.get("data", [])

        if not data:
            break

        customers.extend(data)

        if len(data) < page_size:
            break

        page += 1

    return customers


def _coerce_types(customer: Dict[str, Any]) -> Dict[str, Any]:
    """Ensure values align with the database schema (date/timestamp)."""
    customer = dict(customer)

    dob = customer.get("date_of_birth")
    if isinstance(dob, str):
        try:
            customer["date_of_birth"] = datetime.fromisoformat(dob).date()
        except ValueError:
            # fallback: leave as None if parsing fails
            customer["date_of_birth"] = None
    elif isinstance(dob, datetime):
        customer["date_of_birth"] = dob.date()
    elif isinstance(dob, date):
        pass

    created_at = customer.get("created_at")
    if isinstance(created_at, str):
        try:
            customer["created_at"] = datetime.fromisoformat(created_at)
        except ValueError:
            customer["created_at"] = None

    return customer


def ingest_to_postgres(customers: List[Dict[str, Any]], database_url: str) -> int:
    """Ingest (upsert) customer records into Postgres using dlt."""
    if not customers:
        return 0

    customers = [_coerce_types(c) for c in customers]

    columns = {
        "customer_id": {"data_type": "text", "primary_key": True},
        "first_name": {"data_type": "text"},
        "last_name": {"data_type": "text"},
        "email": {"data_type": "text"},
        "phone": {"data_type": "text"},
        "address": {"data_type": "text"},
        "date_of_birth": {"data_type": "text"},
        "account_balance": {"data_type": "decimal"},
        "created_at": {"data_type": "timestamp"},
    }

    # dlt expects credentials via config; pass the connection string directly.
    pipeline = dlt.pipeline(
        pipeline_name="customer_ingestion",
        destination=postgres(credentials=database_url),
        dataset_name="public",
    )

    resource = dlt.resource(
        customers,
        name="customers",
        primary_key="customer_id",
        write_disposition="merge",
        columns=columns,
    )

    load_info = pipeline.run(resource, table_name="customers")

    metrics = getattr(load_info, "metrics", {}) or {}
    return int(
        metrics.get("rows_written")
        or metrics.get("rows_loaded")
        or metrics.get("inserted_rows", 0)
        or len(customers)
    )
