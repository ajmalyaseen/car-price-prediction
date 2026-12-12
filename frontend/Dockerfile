# Build the Streamlit frontend image.
FROM python:3.12-slim-bookworm

# Keep all application files inside /app.
WORKDIR /app

# Install Python packages used by Streamlit and the frontend request client.
COPY frontend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy the Streamlit app.
COPY frontend ./frontend

# The frontend uses this shared module for the brand/model dropdowns.
COPY backend/src/catalog.py ./src/catalog.py
COPY backend/artifacts/v1.0.0/Used_car_Traind_data.csv ./artifacts/v1.0.0/

# Start Streamlit and listen on the container network.
CMD ["python", "-m", "streamlit", "run", "frontend/app.py", "--server.address=0.0.0.0", "--server.headless=true"]
