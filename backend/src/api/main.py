# Use a lifespan function to load the predictor before the API accepts requests.
from contextlib import asynccontextmanager

# Import the API class and helpers for dependencies and validation.
from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
# Use SQLAlchemy for database queries and connection errors.
from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

# Import the request schema, the database model, and the session dependency.
from src.api.schemas.car import CarInput
from src.db.models import Prediction
from src.db.session import get_db
# Load and call the original trained pipeline.
from src.inference.predictor import load_model, predict_price


# Register the function that FastAPI runs during startup.
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load the model before declaring the API ready.
    app.state.pipeline = load_model()
    # Keep the API running until the server starts shutting down.
    yield


# Build the API and its interactive documentation at /docs.
app = FastAPI(title="Used Car Price API", lifespan=lifespan)


# Offer a quick check that the API process is responding.
@app.get("/health")
def health() -> dict[str, str]:
    # Return a small JSON response.
    return {"status": "ok"}


# Accept car details and return HTTP 201 after creating a history entry.
@app.post("/predict", status_code=status.HTTP_201_CREATED)
def predict(car: CarInput, request: Request, db: Session = Depends(get_db)) -> dict:
    # Use the same nine inputs for inference and the saved history.
    details = car.model_dump()
    # Run the already-loaded model and return a price in whole rupees.
    price = predict_price(request.app.state.pipeline, details)
    # Save the price before returning it to the frontend.
    try:
        # Open a transaction that commits on success and rolls back on error.
        with db.begin():
            prediction = Prediction(price_inr=price, source="xgboost", car_details=details)
            db.add(prediction)
            # Write the row and obtain its generated ID and timestamp.
            db.flush()
            result = prediction.as_dict()
        # Return the record only after the transaction commits.
        return result
    # Tell the frontend when the database connection fails.
    except OperationalError as error:
        # Return an HTTP error without exposing connection details.
        raise HTTPException(status_code=503, detail="Prediction database is unavailable.") from error


# Return the latest saved results for the Streamlit history table.
@app.get("/predictions")
def history(db: Session = Depends(get_db), limit: int = Query(10, ge=1, le=100)) -> list[dict]:
    # Order by generated ID to show the newest rows first.
    query = select(Prediction).order_by(Prediction.id.desc()).limit(limit)
    try:
        # Convert the saved rows to the JSON shape the frontend expects.
        return [prediction.as_dict() for prediction in db.scalars(query)]
    except OperationalError as error:
        # Show a readable error if PostgreSQL is unavailable.
        raise HTTPException(status_code=503, detail="Prediction database is unavailable.") from error



