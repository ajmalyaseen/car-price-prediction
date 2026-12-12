# Build the FastAPI backend image.
FROM python:3.12-slim-bookworm

# Keep all application files inside /app.
WORKDIR /app

# XGBoost needs the OpenMP runtime on Debian.
RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources \
    && apt-get -o Acquire::Retries=3 update \
    && apt-get -o Acquire::Retries=3 install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Install Python packages.
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy the backend code and database migration files.
COPY backend/src ./src
COPY backend/alembic.ini .
COPY backend/alembic ./alembic

# Copy the model and cleaned dataset used by the brand/model mapping.
COPY backend/artifacts/v1.0.0/best_xgb_model.pkl ./artifacts/v1.0.0/
COPY backend/artifacts/v1.0.0/Used_car_Traind_data.csv ./artifacts/v1.0.0/

# Run migrations, then start FastAPI.
CMD ["sh", "-c", "python -m alembic upgrade head && exec python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000"]
