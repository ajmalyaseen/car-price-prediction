# Import the same libraries the experiment used for feature engineering.
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin


# Recreate the notebook function referenced by the saved pipeline.
def enrich_features(df_input):
    # Copy the inputs so this step never edits the caller's DataFrame.
    df = df_input.copy()
    # Build the three age and mileage features used during training.
    df["Log_Age"] = np.log1p(df["Car_Age"])
    df["Usage_Rate"] = df["kmDriven"] / (df["Car_Age"] + 1)
    df["Age_Km_Interaction"] = df["Car_Age"] * df["kmDriven"]
    return df


# Restore the notebook's fitted engine transformer when loading the model.
class EngineFeatureTransformer(BaseEstimator, TransformerMixin):
    def fit(self, X, y=None):
        # Learn fallback engine sizes by model, by brand, and across all cars.
        self.model_medians_ = X.groupby(["Brand", "model"])["Engine_CC"].median()
        self.brand_medians_ = X.groupby("Brand")["Engine_CC"].median()
        self.overall_median_ = X["Engine_CC"].median()
        return self

    def transform(self, X):
        # Fill only missing engine sizes using the medians stored in the model.
        X = X.copy()
        for idx in X.index[X["Engine_CC"].isna()]:
            brand = X.loc[idx, "Brand"]
            model = X.loc[idx, "model"]
            value = self.model_medians_.get((brand, model), np.nan)
            if pd.isna(value):
                value = self.brand_medians_.get(brand, np.nan)
            if pd.isna(value):
                value = self.overall_median_
            X.loc[idx, "Engine_CC"] = value

        # Use the same engine capacity ranges as the training notebook.
        X["Engine_Category"] = pd.cut(
            X["Engine_CC"],
            bins=[0, 1200, 2000, np.inf],
            labels=["Small", "Medium", "Large"],
        )
        return X


# Restore the notebook's fitted mileage transformer when loading the model.
class MileagePerYearImputer(BaseEstimator, TransformerMixin):
    def fit(self, X, y=None):
        # Avoid dividing by zero and learn the fallback mileage rates.
        mileage_per_year = X["kmDriven"] / X["Car_Age"].replace(0, np.nan)
        with_mileage = X.assign(Mileage_Per_Year=mileage_per_year)
        self.model_medians_ = with_mileage.groupby(["Brand", "model"])["Mileage_Per_Year"].median()
        self.brand_medians_ = with_mileage.groupby("Brand")["Mileage_Per_Year"].median()
        self.overall_median_ = mileage_per_year.median()
        return self

    def transform(self, X):
        # Compute annual mileage and use the saved medians for missing rates.
        X = X.copy()
        X["Mileage_Per_Year"] = X["kmDriven"] / X["Car_Age"].replace(0, np.nan)
        for idx in X.index[X["Mileage_Per_Year"].isna()]:
            brand = X.loc[idx, "Brand"]
            model = X.loc[idx, "model"]
            value = self.model_medians_.get((brand, model), np.nan)
            if pd.isna(value):
                value = self.brand_medians_.get(brand, np.nan)
            if pd.isna(value):
                value = self.overall_median_
            X.loc[idx, "Mileage_Per_Year"] = value
        return X
