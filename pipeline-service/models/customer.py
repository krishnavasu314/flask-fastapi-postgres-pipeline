from sqlalchemy import Column, String, Text, Numeric, TIMESTAMP

from database import Base


class Customer(Base):  # type: ignore[misc]
    __tablename__ = "customers"

    customer_id = Column(String(50), primary_key=True, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), nullable=False)
    phone = Column(String(20))
    address = Column(Text)
    date_of_birth = Column(String(20))
    account_balance = Column(Numeric(15, 2))
    created_at = Column(TIMESTAMP(timezone=False))
