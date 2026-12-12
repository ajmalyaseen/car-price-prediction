"""Dataset-backed brand and model choices shared by the API and frontend."""

import csv
from functools import lru_cache
from pathlib import Path


MIN_MODELS_PER_BRAND = 2
# Use the cleaned training data, not the original messy source export.
DATASET_PATH = Path(__file__).resolve().parents[1] / "artifacts" / "v1.0.0" / "Used_car_Traind_data.csv"


@lru_cache(maxsize=1)
def brand_model_map() -> dict[str, tuple[str, ...]]:
    """Return dataset brands with at least two distinct models."""
    models_by_brand: dict[str, set[str]] = {}

    with DATASET_PATH.open(newline="", encoding="utf-8-sig") as dataset:
        for row in csv.DictReader(dataset):
            brand = (row.get("Brand") or "").strip()
            model = (row.get("model") or "").strip()
            if brand and model:
                models_by_brand.setdefault(brand, set()).add(model)

    return {
        brand: tuple(sorted(models))
        for brand, models in sorted(models_by_brand.items())
        if len(models) >= MIN_MODELS_PER_BRAND
    }


def is_supported_pair(brand: str, model: str) -> bool:
    """Return whether the brand/model pair exists in the filtered dataset map."""
    return model in brand_model_map().get(brand, ())
