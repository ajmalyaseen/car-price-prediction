# Use one validation rule for the six text inputs.
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from src.catalog import brand_model_map, is_supported_pair

# Trim whitespace and require a non-empty training category.
Category = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]


# Match the trained pipeline's nine case-sensitive column names.
class CarInput(BaseModel):
    # Reject keys that are outside the model's nine inputs.
    model_config = ConfigDict(extra="forbid")

    # Use the training data's spelling for makes and models.
    Brand: Category
    model: Category
    # Keep the odometer reading as a non-negative float.
    kmDriven: float = Field(ge=0, le=2_147_483_647, allow_inf_nan=False, strict=True)
    # Pass these labels to the pipeline's fitted encoders.
    Transmission: Category
    Owner: Category
    FuelType: Category
    BodyType: Category
    # Pass null when the engine capacity is unknown.
    Engine_CC: float | None = Field(gt=0, allow_inf_nan=False, strict=True)
    # Accept the car's age directly as a whole number of years.
    Car_Age: int = Field(ge=0, le=2**63 - 2, strict=True)

    @model_validator(mode="after")
    def validate_brand_model(self) -> "CarInput":
        # Keep API inputs aligned with the same dataset-backed choices as the frontend.
        if not is_supported_pair(self.Brand, self.model):
            supported_brands = ", ".join(brand_model_map())
            raise ValueError(
                f"Unsupported brand/model pair. Choose a model listed for its brand. "
                f"Supported brands: {supported_brands}."
            )
        return self
