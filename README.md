# Used Car Price Prediction API

A Dockerized used-car price prediction application with:

- **FastAPI** backend for prediction and prediction history.
- **Streamlit** frontend with dataset-backed brand/model dropdowns.
- **PostgreSQL** database for saved predictions.
- A saved **tuned XGBoost regression pipeline** that estimates prices in Indian rupees.

The frontend sends nine car attributes to the API. The API validates the input, runs the saved model, stores the prediction in PostgreSQL, and returns the estimated price.

## Features

- Brand/model mapping built from the cleaned training data in [Used_car_Traind_data.csv](backend/artifacts/v1.0.0/Used_car_Traind_data.csv).
- Selecting a brand shows only that brand's models.
- Brands are included when they have at least two distinct models in the cleaned dataset.
- Unsupported brand/model combinations are rejected by the API.
- Optional engine capacity imputation when Engine_CC is unknown.
- Recent prediction history stored in PostgreSQL.
- Docker Compose setup for the database, API, and frontend.

## Model details

The deployed artifact is [best_xgb_model.pkl](backend/artifacts/v1.0.0/best_xgb_model.pkl), saved from the final XGBoost tuning stage in the experiment notebook.

### Model inputs

| Input | Description |
| --- | --- |
| Brand | Manufacturer, such as Honda or Toyota |
| model | Dataset-supported model name |
| kmDriven | Odometer reading in kilometres |
| Transmission | Manual or Automatic |
| Owner | Ownership category used by the training data |
| FuelType | Fuel category used by the training data |
| BodyType | Body category used by the training data |
| Engine_CC | Engine capacity; may be null |
| Car_Age | Vehicle age in whole years |

### Preprocessing and prediction

The pipeline:

1. Creates age, usage-rate, and age/mileage interaction features.
2. Fills missing engine capacity and mileage-per-year values using model, brand, and overall medians.
3. Encodes categorical values, including target encoding for the high-cardinality model field.
4. Trains XGBoost on log1p(price) and converts predictions back with expm1.

The model estimates a market price from patterns in the training data. It is not a guaranteed listing price or professional valuation.

## Model evaluation

The final model was evaluated on a held-out test set after the training data was split with test_size=0.2 and random_state=42.

| Metric | Test result |
| --- | ---: |
| R-squared | 0.8827 |
| Mean Absolute Error | ₹119,469.09 |

An MAE of approximately ₹119k means that, across the test set, the average absolute difference between predicted and actual prices was about ₹119k. Individual errors can be larger, especially for expensive cars.

### Performance by price range

The following results were calculated from the same held-out test predictions:

| Actual-price range | Test cars | MAE | MAPE |
| --- | ---: | ---: | ---: |
| Below ₹5 lakh | 1,184 | ₹57,076.88 | 22.93% |
| ₹5–15 lakh | 1,128 | ₹106,342.44 | 12.73% |
| ₹15 lakh and above | 315 | ₹400,990.56 | 15.77% |

The model has a lower absolute error on budget cars because their prices are smaller. Premium cars have a larger rupee error even when the percentage error is reasonable. These numbers describe the experiment test set and are not a guarantee for every future car.

## Run with Docker

Create a local .env file. Keep it private and do not commit it:

~~~dotenv
DOCKER_POSTGRES_DB=car_db
DOCKER_POSTGRES_USER=cars
DOCKER_POSTGRES_PASSWORD=replace-with-a-strong-password
~~~

Compose uses these values to create the Docker database and injects one API connection URL using the Docker host name `db`.

From the project folder, build and start all services:

~~~powershell
docker compose up --build -d
~~~

Check the service status:

~~~powershell
docker compose ps
~~~

View logs:

~~~powershell
docker compose logs -f
~~~

Open the applications:

- Streamlit frontend: <http://localhost:8501>
- FastAPI documentation: <http://localhost:8000/docs>
- API health check: <http://localhost:8000/health>

Stop the services without deleting the database volume:

~~~powershell
docker compose down
~~~

The postgres_data volume preserves prediction history between container restarts. docker compose down -v deletes that database volume and should only be used when the stored data is no longer needed.

## Run locally with Docker Compose

For local development, use the same Compose setup. It starts PostgreSQL, applies migrations, and starts both application services:

~~~powershell
docker compose up --build -d
~~~

## Run locally without Docker (optional)

Install PostgreSQL and create a database. Then set the single connection variable in .env:

~~~dotenv
DATABASE_URL="postgresql://USER:PASSWORD@localhost:5432/DBNAME"
~~~

With Python 3.12:

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
$env:PYTHONPATH="$PWD\backend"
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn src.api.main:app
~~~

In a second terminal, start the frontend:

~~~powershell
$env:PYTHONPATH="$PWD\backend"
.\.venv\Scripts\python.exe -m pip install -r frontend\requirements.txt
.\.venv\Scripts\python.exe -m streamlit run frontend/app.py
~~~

## API example

Send this JSON to POST /predict:

~~~json
{
  "Brand": "Maruti Suzuki",
  "model": "Swift Dzire",
  "kmDriven": 50000.0,
  "Transmission": "Manual",
  "Owner": "first",
  "FuelType": "Petrol",
  "BodyType": "Sedan",
  "Engine_CC": null,
  "Car_Age": 6
}
~~~

Available models must match the cleaned dataset mapping. Use null for an unknown engine capacity so the fitted pipeline can fill it.

## API endpoints

- GET /health — confirms that the API process is responding.
- POST /predict — validates inputs, predicts a price, and saves the result.
- GET /predictions?limit=10 — returns recent saved predictions.

## Project structure

- [frontend/app.py](frontend/app.py) — Streamlit form and prediction history.
- [backend/Dockerfile](backend/Dockerfile) — FastAPI backend image.
- [frontend/Dockerfile](frontend/Dockerfile) — Streamlit frontend image.
- [backend/src/api/main.py](backend/src/api/main.py) — FastAPI endpoints.
- [backend/src/api/schemas/car.py](backend/src/api/schemas/car.py) — request validation.
- [backend/src/catalog.py](backend/src/catalog.py) — cleaned dataset brand/model mapping.
- [backend/src/inference/predictor.py](backend/src/inference/predictor.py) — model loading and prediction.
- [backend/src/inference/features.py](backend/src/inference/features.py) — saved pipeline feature transformers.
- [backend/src/db](backend/src/db) — PostgreSQL models and sessions.
- [backend/requirements.txt](backend/requirements.txt) — backend dependencies.
- [backend/alembic](backend/alembic) — database migrations.
- [backend/artifacts/v1.0.0](backend/artifacts/v1.0.0) — model and datasets.
- [frontend/requirements.txt](frontend/requirements.txt) — frontend dependencies.
- [notebooks/used_car_price_experiment_notebook.ipynb](notebooks/used_car_price_experiment_notebook.ipynb) — training and evaluation experiment.

## Deployment notes

Docker Compose is suitable for a VM or server where Docker and persistent storage are available. The current Compose port bindings use 127.0.0.1, which is appropriate for local use. For public hosting, place the services behind a reverse proxy with HTTPS, or deliberately change the published bindings and configure firewall access. Do not expose PostgreSQL publicly.

