# Read the PostgreSQL connection URL from the environment.
import os
from collections.abc import Iterator
from pathlib import Path

# Read .env and use SQLAlchemy with the installed Psycopg 3 driver.
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import Session, declarative_base, sessionmaker


# Share database settings between FastAPI and Alembic.
def database_url() -> URL:
    # Read one connection URL for both local and Docker runs.
    load_dotenv(Path(__file__).resolve().parents[2] / ".env", interpolate=False)
    value = os.getenv("DATABASE_URL")
    if not value:
        raise RuntimeError("Set DATABASE_URL in .env or the container environment.")
    return make_url(value).set(drivername="postgresql+psycopg")


# Create the database engine and bind a session factory to it.
engine = create_engine(database_url(), pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False)

# Let all ORM models share the same metadata.
Base = declarative_base()


# FastAPI calls this dependency once per request that needs the database.
def get_db() -> Iterator[Session]:
    # Open a SQLAlchemy session for this request.
    db = SessionLocal()
    try:
        # Give the session to the endpoint.
        yield db
    finally:
        # Close the session even if the endpoint raises an error.
        db.close()
