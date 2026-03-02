import os
from decimal import Decimal
from typing import List, Optional
from datetime import date, datetime

from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from models.customer import Customer
from services.ingestion import fetch_customers, ingest_to_postgres


app = FastAPI(title="Customer Pipeline Service", version="1.0.0")


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)


class CustomerResponse(BaseModel):
    customer_id: str
    first_name: str
    last_name: str
    email: str
    phone: Optional[str] = None
    address: Optional[str] = None
    date_of_birth: Optional[str] = Field(
        None, description="Date in YYYY-MM-DD format"
    )
    account_balance: Optional[float] = None
    created_at: Optional[str] = None


class PaginatedCustomers(BaseModel):
    data: List[CustomerResponse]
    total: int
    page: int
    limit: int


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/ingest")
def ingest_data(db: Session = Depends(get_db)) -> dict:
    mock_server_url = os.getenv("MOCK_SERVER_URL", "http://localhost:5000")
    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise HTTPException(status_code=500, detail="DATABASE_URL not configured")

    try:
        customers = fetch_customers(mock_server_url)
        records_processed = ingest_to_postgres(customers, database_url)
        return {"status": "success", "records_processed": records_processed}
    except Exception as exc:  # pragma: no cover - surface the error
        raise HTTPException(status_code=500, detail=str(exc)) from exc


def _serialize_customer(customer: Customer) -> CustomerResponse:
    dob = customer.date_of_birth
    if isinstance(dob, (date, datetime)):
        dob_val: Optional[str] = dob.isoformat()
    else:
        dob_val = dob

    created = customer.created_at
    if isinstance(created, datetime):
        created_val: Optional[str] = created.isoformat()
    else:
        created_val = None if created is None else str(created)

    return CustomerResponse(
        customer_id=customer.customer_id,
        first_name=customer.first_name,
        last_name=customer.last_name,
        email=customer.email,
        phone=customer.phone,
        address=customer.address,
        date_of_birth=dob_val,
        account_balance=float(customer.account_balance)
        if isinstance(customer.account_balance, Decimal)
        else customer.account_balance,
        created_at=created_val,
    )


@app.get("/api/customers", response_model=PaginatedCustomers)
def list_customers(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    total = db.query(Customer).count()
    customers = (
        db.query(Customer)
        .order_by(Customer.created_at.desc().nullslast(), Customer.customer_id)
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    data = [_serialize_customer(c) for c in customers]

    return PaginatedCustomers(data=data, total=total, page=page, limit=limit)


@app.get("/api/customers/{customer_id}", response_model=CustomerResponse)
def get_customer(customer_id: str, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(Customer.customer_id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return _serialize_customer(customer)
