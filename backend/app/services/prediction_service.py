
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[3]

MODEL_PATH = PROJECT_ROOT / "models" / "supply_delay_model.pkl"
FEATURES_PATH = PROJECT_ROOT / "models" / "model_features.pkl"

FEATURE_COLUMNS = [
    "supplier",
    "product",
    "region",
    "transport_mode",
    "quantity",
    "demand",
    "inventory",
    "lead_time_days",
    "shipping_cost",
    "weather_risk",
    "supplier_reliability",
    "supplier_capacity",
]

CATEGORICAL_COLUMNS = [
    "supplier",
    "product",
    "region",
    "transport_mode",
    "weather_risk",
]


@lru_cache(maxsize=1)
def load_prediction_resources():
    """Load the trained model and its expected feature columns."""

    if not MODEL_PATH.is_file():
        raise FileNotFoundError(
            "Trained shipment delay model was not found."
        )

    if not FEATURES_PATH.is_file():
        raise FileNotFoundError(
            "Model feature configuration was not found."
        )

    try:
        model = joblib.load(MODEL_PATH)
        model_features = joblib.load(FEATURES_PATH)

    except (OSError, ValueError, EOFError) as exc:
        raise RuntimeError(
            "Unable to load prediction model resources."
        ) from exc

    if not hasattr(model, "predict_proba"):
        raise RuntimeError(
            "Loaded model does not support probability predictions."
        )

    if not isinstance(model_features, (list, tuple)):
        raise RuntimeError(
            "Model feature configuration is invalid."
        )

    if not model_features:
        raise RuntimeError(
            "Model feature configuration is empty."
        )

    if len(model_features) != len(set(model_features)):
        raise RuntimeError(
            "Model feature configuration contains duplicates."
        )

    return model, list(model_features)


def prepare_prediction_features(shipment: pd.DataFrame):
    """Transform one shipment into the model's expected features."""

    if not isinstance(shipment, pd.DataFrame):
        raise ValueError("Shipment must be a pandas DataFrame.")

    if len(shipment) != 1:
        raise ValueError(
            "Prediction requires exactly one shipment."
        )

    missing_columns = [
        column
        for column in FEATURE_COLUMNS
        if column not in shipment.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Shipment is missing required features: {missing_columns}"
        )

    features = shipment[FEATURE_COLUMNS].copy()

    for column in FEATURE_COLUMNS:
        if features[column].isna().any():
            raise ValueError(
                f"Shipment feature '{column}' contains missing values."
            )

    numeric_columns = [
        column
        for column in FEATURE_COLUMNS
        if column not in CATEGORICAL_COLUMNS
    ]

    for column in numeric_columns:
        features[column] = pd.to_numeric(
            features[column],
            errors="raise"
        )

        if not features[column].map(
            lambda value: pd.notna(value) and abs(float(value)) != float("inf")
        ).all():
            raise ValueError(
                f"Shipment feature '{column}' contains invalid numeric values."
            )

    encoded = pd.get_dummies(
        features,
        columns=CATEGORICAL_COLUMNS
    )

    _, model_features = load_prediction_resources()

    encoded = encoded.reindex(
        columns=model_features,
        fill_value=0
    )

    return encoded


def predict_shipment_delay(shipment: pd.DataFrame):
    """Return the trained model's delay prediction and probability."""

    model, _ = load_prediction_resources()

    model_input = prepare_prediction_features(shipment)

    prediction = int(model.predict(model_input)[0])

    probabilities = model.predict_proba(model_input)[0]

    classes = list(model.classes_)

    if 1 not in classes:
        raise RuntimeError(
            "Trained model does not contain the delayed class."
        )

    delay_probability = float(probabilities[classes.index(1)])

    if not 0 <= delay_probability <= 1:
        raise RuntimeError(
            "Model returned an invalid delay probability."
        )

    return {
        "prediction": prediction,
        "prediction_label": (
            "Likely to be delayed"
            if prediction == 1
            else "Likely to arrive on time"
        ),
        "delay_probability": round(delay_probability, 6),
        "delay_probability_percentage": round(
            delay_probability * 100, 2
        ),
    }
