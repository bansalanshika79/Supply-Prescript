
from functools import lru_cache
from pathlib import Path
import math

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

NUMERIC_COLUMNS = [
    "quantity",
    "demand",
    "inventory",
    "lead_time_days",
    "shipping_cost",
    "supplier_reliability",
    "supplier_capacity",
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

    except Exception as exc:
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
    """Transform one shipment into the model's expected feature format."""

    if not isinstance(shipment, pd.DataFrame):
        raise ValueError(
            "Shipment must be a pandas DataFrame."
        )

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

    for column in NUMERIC_COLUMNS:
        try:
            features[column] = pd.to_numeric(
                features[column],
                errors="raise"
            )
        except (ValueError, TypeError) as exc:
            raise ValueError(
                f"Shipment feature '{column}' must be numeric."
            ) from exc

        values = features[column].astype(float)

        if not values.map(math.isfinite).all():
            raise ValueError(
                f"Shipment feature '{column}' contains invalid numeric values."
            )

    if not features["supplier_reliability"].between(0, 1).all():
        raise ValueError(
            "Supplier reliability must be between 0 and 1."
        )

    for column in [
        "quantity",
        "demand",
        "inventory",
        "lead_time_days",
        "shipping_cost",
        "supplier_capacity",
    ]:
        if (features[column] < 0).any():
            raise ValueError(
                f"Shipment feature '{column}' cannot be negative."
            )

    for column in CATEGORICAL_COLUMNS:
        features[column] = features[column].astype(str).str.strip()

        if features[column].eq("").any():
            raise ValueError(
                f"Shipment feature '{column}' cannot be empty."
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


def classify_risk(delay_probability: float) -> str:
    """Classify shipment risk using the project's risk thresholds."""

    if not math.isfinite(delay_probability):
        raise ValueError(
            "Delay probability must be a finite number."
        )

    if not 0 <= delay_probability <= 1:
        raise ValueError(
            "Delay probability must be between 0 and 1."
        )

    if delay_probability < 0.30:
        return "MONITOR"

    elif delay_probability < 0.60:
        return "REVIEW"

    elif delay_probability < 0.80:
        return "INTERVENTION"

    return "CRITICAL"


def predict_shipment_delay(shipment: pd.DataFrame):
    """Generate a delay prediction and operational risk classification."""

    model, _ = load_prediction_resources()

    model_input = prepare_prediction_features(shipment)

    prediction = int(model.predict(model_input)[0])

    probabilities = model.predict_proba(model_input)[0]

    classes = list(model.classes_)

    if 1 not in classes:
        raise RuntimeError(
            "Trained model does not contain the delayed class."
        )

    delay_probability = float(
        probabilities[classes.index(1)]
    )

    if not math.isfinite(delay_probability):
        raise RuntimeError(
            "Model returned a non-finite delay probability."
        )

    if not 0 <= delay_probability <= 1:
        raise RuntimeError(
            "Model returned an invalid delay probability."
        )

    risk_status = classify_risk(delay_probability)

    return {
        "prediction": prediction,
        "prediction_label": (
            "Likely to be delayed"
            if prediction == 1
            else "Likely to arrive on time"
        ),
        "delay_probability": round(
            delay_probability, 6
        ),
        "delay_probability_percentage": round(
            delay_probability * 100, 2
        ),
        "risk_status": risk_status,
    }

def prepare_batch_prediction_features(shipments: pd.DataFrame):
    """Validate and encode multiple shipments for batch prediction."""

    if not isinstance(shipments, pd.DataFrame):
        raise ValueError("Shipments must be a pandas DataFrame.")

    if shipments.empty:
        raise ValueError("Shipment dataset cannot be empty.")

    missing_columns = [
        column
        for column in FEATURE_COLUMNS
        if column not in shipments.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Shipment dataset is missing features: {missing_columns}"
        )

    features = shipments[FEATURE_COLUMNS].copy()

    if features.isna().any().any():
        raise ValueError(
            "Shipment dataset contains missing model feature values."
        )

    for column in NUMERIC_COLUMNS:
        try:
            features[column] = pd.to_numeric(
                features[column],
                errors="raise",
            )
        except (ValueError, TypeError) as exc:
            raise ValueError(
                f"Shipment feature '{column}' must be numeric."
            ) from exc

        if not features[column].map(
            lambda value: math.isfinite(float(value))
        ).all():
            raise ValueError(
                f"Shipment feature '{column}' contains invalid values."
            )

    if not features["supplier_reliability"].between(0, 1).all():
        raise ValueError(
            "Supplier reliability must be between 0 and 1."
        )

    non_negative_columns = [
        "quantity",
        "demand",
        "inventory",
        "lead_time_days",
        "shipping_cost",
        "supplier_capacity",
    ]

    for column in non_negative_columns:
        if (features[column] < 0).any():
            raise ValueError(
                f"Shipment feature '{column}' cannot be negative."
            )

    for column in CATEGORICAL_COLUMNS:
        features[column] = (
            features[column].astype(str).str.strip()
        )

        if features[column].eq("").any():
            raise ValueError(
                f"Shipment feature '{column}' cannot be empty."
            )

    encoded = pd.get_dummies(
        features,
        columns=CATEGORICAL_COLUMNS,
    )

    _, model_features = load_prediction_resources()

    return encoded.reindex(
        columns=model_features,
        fill_value=0,
    )


def predict_shipment_delays_batch(shipments: pd.DataFrame) -> list:
    """Predict delay probabilities and risk categories for multiple shipments."""

    model, _ = load_prediction_resources()

    model_input = prepare_batch_prediction_features(shipments)

    classes = list(model.classes_)

    if 1 not in classes:
        raise RuntimeError(
            "Trained model does not contain the delayed class."
        )

    probabilities = model.predict_proba(model_input)

    if probabilities.shape != (len(shipments), len(classes)):
        raise RuntimeError(
            "Model returned an unexpected probability matrix."
        )

    delay_probabilities = probabilities[:, classes.index(1)]

    if not all(
        math.isfinite(float(value))
        and 0 <= float(value) <= 1
        for value in delay_probabilities
    ):
        raise RuntimeError(
            "Model returned invalid delay probabilities."
        )

    predictions = model.predict(model_input)

    results = []

    for shipment_id, prediction, probability in zip(
        shipments["shipment_id"],
        predictions,
        delay_probabilities,
    ):
        probability = float(probability)

        results.append({
            "shipment_id": str(shipment_id),
            "prediction": int(prediction),
            "delay_probability": round(probability, 6),
            "delay_probability_percentage": round(
                probability * 100, 2
            ),
            "risk_status": classify_risk(probability),
        })

    return results
