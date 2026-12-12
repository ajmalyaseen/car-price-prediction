# Find the saved artifact relative to this project.
from pathlib import Path
# Temporarily expose the notebook definitions while Joblib loads the file.
import sys
from unittest.mock import patch

# Use the same serialization and data libraries as the notebook.
import joblib
import numpy as np
import pandas as pd
from xgboost import Booster

# These definitions match the custom steps saved in the training notebook.
from src.inference.features import EngineFeatureTransformer, MileagePerYearImputer, enrich_features

# The app loads the bundled artifact from this fixed path at startup.
MODEL_PATH = Path(__file__).resolve().parents[2] / "artifacts" / "v1.0.0" / "best_xgb_model.pkl"


# Load the inference model from a 3.4.1 snapshot on Windows.
def restore_windows_booster(booster: Booster, state: dict) -> None:
    # The UBJSON snapshot contains a Config object followed by a native Model object.
    snapshot = state["handle"]
    model_key = b"L" + (5).to_bytes(8, "big") + b"Model"
    _, marker, model = snapshot.partition(model_key)
    # Check the expected envelope before removing its closing brace.
    if not marker or not model.startswith(b"{") or not model.endswith(b"}}"):
        raise ValueError("The bundled XGBoost snapshot has an unexpected format.")
    # Restore the original trees using XGBoost's portable model loader.
    booster.__init__(params={"nthread": 1}, model_file=model[:-1])


# Load the original fitted pipeline once for each API process.
def load_model():
    # Joblib looks in __main__ because these three objects were defined in the notebook.
    with patch.multiple(
        
        sys.modules["__main__"],
        create=True,
        enrich_features=enrich_features,
        EngineFeatureTransformer=EngineFeatureTransformer,
        MileagePerYearImputer=MileagePerYearImputer,
    ):
        # The Linux snapshot's training state can fail to load on Windows.
        if sys.platform == "win32":
            with patch.object(Booster, "__setstate__", restore_windows_booster):
                return joblib.load(MODEL_PATH)
        # On Linux, load the project's bundled Joblib artifact directly.
        return joblib.load(MODEL_PATH)


# Convert one validated car to the notebook's input schema and predict its price.
def predict_price(pipeline, details: dict) -> int:
    # Order the single row exactly as the trained pipeline expects.
    row = pd.DataFrame([details], columns=pipeline.feature_names_in_)
    # Match the numerical dtypes recorded in the training notebook.
    row = row.astype({"kmDriven": "Float64", "Engine_CC": "Float64", "Car_Age": "int64"})
    # The notebook trains on log1p(price), so reverse it to return whole rupees.
    return round(float(np.expm1(pipeline.predict(row)[0])))
