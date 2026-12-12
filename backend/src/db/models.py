# Import the PostgreSQL column types and SQLAlchemy mapping helpers.
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Identity, Integer, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

# Register this model with the shared declarative base.
from src.db.session import Base


# Map the existing PostgreSQL history table to a Python class.
class Prediction(Base):
    __tablename__ = "predictions"

    # PostgreSQL generates the record ID and creation time.
    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Store the price in rupees and the predictor that produced it.
    price_inr: Mapped[int] = mapped_column(BigInteger)
    source: Mapped[str] = mapped_column(Text)
    # Earlier versions saved year and mileage as separate columns.
    year: Mapped[int | None] = mapped_column(Integer)
    mileage_km: Mapped[int | None] = mapped_column(Integer)
    # New records store all nine inputs together, including fractional values.
    car_details: Mapped[dict | None] = mapped_column(JSONB)

    # Keep the API response consistent for old and new rows.
    def as_dict(self) -> dict:
        return {
            "id": self.id,
            "year": self.year,
            "mileage_km": self.mileage_km,
            "price_inr": self.price_inr,
            "source": self.source,
            "created_at": self.created_at,
            "car_details": self.car_details,
        }
