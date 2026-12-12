# Read the API URL from the environment.
import os

# Use Requests to send HTTP calls to FastAPI.
import requests
# Use Streamlit to render the form and prediction history.
import streamlit as st

from src.catalog import brand_model_map

# Compose uses the API service name. A local run uses port 8000.
API_URL = os.getenv("API_URL", "http://localhost:8000").rstrip("/")

# Give the browser tab and page a descriptive name.
st.set_page_config(page_title="Used Car Price")
st.title("Used Car Price")
BRAND_MODELS = brand_model_map()
BRANDS = list(BRAND_MODELS)

# Keep the brand selector outside the form so changing it refreshes the model list.
brand = st.selectbox("Brand", BRANDS, index=BRANDS.index("Maruti Suzuki"))

# Send all model inputs together when the visitor submits the form.
with st.form("car_details"):
    # Offer only brands and models found in the dataset.
    model = st.selectbox("Model", BRAND_MODELS[brand])
    # Take the age in whole years and the odometer as a decimal number.
    age = st.number_input("Car age (years)", min_value=0, value=5, step=1)
    mileage = st.number_input("Odometer (km)", 0.0, 2_147_483_647.0, 50_000.0, step=0.01)
    # The dropdown values match the trained pipeline's categories.
    transmission = st.selectbox("Transmission", ["Manual", "Automatic"])
    owner = st.selectbox("Ownership", ["first", "second"])
    fuel_type = st.selectbox("Fuel type", ["Petrol", "Diesel", "hybrid", "Hybrid/CNG"])
    body_type = st.selectbox(
        "Body type", ["Sedan", "Hatchback", "SUV", "MPV", "Van", "Pickup", "Wagon", "Convertible", "Unknown"]
    )
    # An empty capacity lets the saved pipeline estimate engine size.
    engine_cc = st.number_input("Engine size (cc, optional)", min_value=0.01, value=None, step=0.01)
    # The button is true on the run triggered by submitting this form.
    submitted = st.form_submit_button("Estimate price")

# Only send a prediction request after a form submission.
if submitted:
    # Clear any previous result so a failed request cannot leave a stale price.
    st.session_state.pop("estimated_price", None)
    # Handle HTTP errors and connections that time out.
    try:
        # Send the car details as JSON and set a timeout for the HTTP request.
        response = requests.post(
            f"{API_URL}/predict",
            json={
                "Brand": brand,
                "model": model,
                "kmDriven": mileage,
                "Transmission": transmission,
                "Owner": owner,
                "FuelType": fuel_type,
                "BodyType": body_type,
                "Engine_CC": engine_cc,
                "Car_Age": age,
            },
            timeout=10,
        )
        # Treat a non-success response as an error.
        response.raise_for_status()
        # Keep the price visible if the history refreshes.
        st.session_state.estimated_price = response.json()["price_inr"]
    # Show a readable message if FastAPI cannot return a prediction.
    except requests.RequestException as error:
        # Give input validation failures a different message from connection failures.
        if error.response is not None and error.response.status_code == 422:
            st.error("Check that the brand and model are filled in and the car details are valid.")
        else:
            st.error("Could not get a price estimate. Try again in a moment.")

# Show the latest successful estimate for this browser session.
if "estimated_price" in st.session_state:
    st.metric("Estimated price", f"₹{st.session_state.estimated_price:,}")

# Display the ten most recent entries saved by the API.
st.subheader("Recent predictions")
# Clicking this button reruns the page and reloads history.
st.button("Refresh history")

# Ask the API for history on each run, including right after a successful estimate.
try:
    # Set a timeout for the history request.
    response = requests.get(f"{API_URL}/predictions", timeout=5)
    # Stop before rendering the table if the API returns an error.
    response.raise_for_status()
    # Read the list of saved records.
    rows = response.json()
    # Display saved entries using human-readable column names.
    if rows:
        # Read saved inputs and fall back to old field names for earlier estimates.
        table = []
        for row in rows:
            details = row["car_details"] or {}
            table.append({
                "Brand": details.get("Brand", details.get("brand")),
                "Model": details.get("model"),
                "Car age (years)": details.get("Car_Age", details.get("car_age")),
                "Odometer (km)": details.get("kmDriven", row["mileage_km"]),
                "Price (₹)": row["price_inr"],
                "Source": row["source"],
            })
        # Hide row numbers and give screen readers a description of the table.
        st.dataframe(table, hide_index=True, alt="Saved car price estimates, newest first")
    # Explain the empty state before the first prediction.
    else:
        st.info("Submit a car to start your prediction history.")
# Give the visitor feedback if history cannot be loaded.
except requests.RequestException:
    st.warning("Prediction history is temporarily unavailable.")
