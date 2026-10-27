import pandas as pd
import joblib
from scipy.optimize import minimize
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent

MODEL_PATH = PROJECT_ROOT / "models" / "supply_delay_model.pkl"
FEATURES_PATH = PROJECT_ROOT / "models" / "model_features.pkl"
DATA_PATH = PROJECT_ROOT / "data" / "Supply Dataset Cleaned.csv"


CURRENCY = "INR"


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
    "supplier_capacity"
]


CATEGORICAL_COLUMNS = [
    "supplier",
    "product",
    "region",
    "transport_mode",
    "weather_risk"
]


DEFAULT_CONSTRAINTS = {
    "max_budget": 1250000.0,
    "min_inventory": 100.0,
    "max_lead_time": 30.0,
    "air_freight_cost": 1250000.0,
    "secondary_supplier_premium": 0.10,
    "launch_delay_cost": 1000000.0,
    "delay_penalty_per_day": 50000.0
}


SCENARIO_FACTORS = {
    "Air Freight": {
        "delay_factor": 0.20,
        "lead_time_factor": 0.40
    },
    "Secondary Supplier": {
        "delay_factor": 0.45,
        "lead_time_factor": 0.65
    },
    "Delay Final Product Launch": {
        "delay_factor": 0.20,
        "lead_time_factor": 1.00
    }
}


def format_inr(value):
    value = float(value)

    if value >= 10000000:
        return f"₹{value / 10000000:.2f} Cr"

    if value >= 100000:
        return f"₹{value / 100000:.2f} L"

    if value >= 1000:
        return f"₹{value:,.0f}"

    return f"₹{value:.2f}"


def load_resources():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Model file not found: {MODEL_PATH}"
        )

    if not FEATURES_PATH.exists():
        raise FileNotFoundError(
            f"Model feature file not found: {FEATURES_PATH}"
        )

    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Cleaned dataset not found: {DATA_PATH}"
        )

    model = joblib.load(MODEL_PATH)
    model_features = joblib.load(FEATURES_PATH)
    data = pd.read_csv(DATA_PATH)

    return model, model_features, data


def prepare_shipment(shipment, model_features):
    missing_columns = [
        column
        for column in FEATURE_COLUMNS
        if column not in shipment.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing shipment columns: {missing_columns}"
        )

    shipment_data = shipment[
        FEATURE_COLUMNS
    ].copy()

    shipment_data = pd.get_dummies(
        shipment_data,
        columns=CATEGORICAL_COLUMNS
    )

    shipment_data = shipment_data.reindex(
        columns=model_features,
        fill_value=False
    )

    return shipment_data


def predict_delay_probability(
    model,
    shipment,
    model_features
):
    shipment_data = prepare_shipment(
        shipment,
        model_features
    )

    probability = model.predict_proba(
        shipment_data
    )[0][1]

    probability = float(probability)

    if probability < 0 or probability > 1:
        raise ValueError(
            "Model returned an invalid delay probability."
        )

    return probability


def validate_constraints(constraints):
    required = [
        "max_budget",
        "min_inventory",
        "max_lead_time",
        "air_freight_cost",
        "secondary_supplier_premium",
        "launch_delay_cost",
        "delay_penalty_per_day"
    ]

    for key in required:
        if key not in constraints:
            raise ValueError(
                f"Missing optimization constraint: {key}"
            )

    if constraints["max_budget"] <= 0:
        raise ValueError(
            "Maximum budget must be greater than zero."
        )

    if constraints["min_inventory"] < 0:
        raise ValueError(
            "Minimum inventory cannot be negative."
        )

    if constraints["max_lead_time"] <= 0:
        raise ValueError(
            "Maximum lead time must be greater than zero."
        )

    if constraints["air_freight_cost"] <= 0:
        raise ValueError(
            "Air freight cost must be greater than zero."
        )

    if constraints["secondary_supplier_premium"] < 0:
        raise ValueError(
            "Secondary supplier premium cannot be negative."
        )

    if constraints["launch_delay_cost"] < 0:
        raise ValueError(
            "Launch delay cost cannot be negative."
        )

    if constraints["delay_penalty_per_day"] < 0:
        raise ValueError(
            "Delay penalty cannot be negative."
        )


def calculate_scenario(
    action,
    shipment,
    delay_probability,
    constraints
):
    current_lead_time = float(
        shipment["lead_time_days"].iloc[0]
    )

    current_shipping_cost = float(
        shipment["shipping_cost"].iloc[0]
    )

    current_inventory = float(
        shipment["inventory"].iloc[0]
    )

    quantity = float(
        shipment["quantity"].iloc[0]
    )

    supplier_capacity = float(
        shipment["supplier_capacity"].iloc[0]
    )

    scenario = SCENARIO_FACTORS[action]

    if action == "Air Freight":

        action_cost = constraints[
            "air_freight_cost"
        ]

    elif action == "Secondary Supplier":

        action_cost = (
            current_shipping_cost
            * (
                1
                + constraints[
                    "secondary_supplier_premium"
                ]
            )
        )

    elif action == "Delay Final Product Launch":

        action_cost = constraints[
            "launch_delay_cost"
        ]

    else:
        raise ValueError(
            f"Unsupported action: {action}"
        )

    scenario_probability = (
        delay_probability
        * scenario["delay_factor"]
    )

    scenario_lead_time = (
        current_lead_time
        * scenario["lead_time_factor"]
    )

    return {
        "action": action,
        "estimated_cost": float(action_cost),
        "resulting_lead_time": float(
            scenario_lead_time
        ),
        "scenario_delay_probability": float(
            scenario_probability
        ),
        "resulting_inventory": current_inventory,
        "quantity": quantity,
        "supplier_capacity": supplier_capacity
    }


def check_hard_constraints(
    scenario,
    constraints
):
    if (
        scenario["estimated_cost"]
        > constraints["max_budget"]
    ):
        return (
            False,
            "Maximum budget exceeded."
        )

    if (
        scenario["resulting_lead_time"]
        > constraints["max_lead_time"]
    ):
        return (
            False,
            "Maximum lead-time constraint violated."
        )

    if (
        scenario["resulting_inventory"]
        < constraints["min_inventory"]
    ):
        return (
            False,
            "Minimum inventory constraint violated."
        )

    if (
        scenario["quantity"]
        > scenario["supplier_capacity"]
    ):
        return (
            False,
            "Supplier capacity constraint violated."
        )

    return (
        True,
        "All hard constraints satisfied."
    )


def calculate_expected_business_cost(
    scenario,
    constraints
):
    delay_probability = (
        scenario["scenario_delay_probability"]
    )

    lead_time = (
        scenario["resulting_lead_time"]
    )

    delay_exposure = (
        delay_probability
        * lead_time
    )

    delay_penalty = (
        delay_exposure
        * constraints[
            "delay_penalty_per_day"
        ]
    )

    return (
        scenario["estimated_cost"]
        + delay_penalty
    )


def optimize_action(
    action,
    shipment,
    delay_probability,
    constraints
):
    scenario = calculate_scenario(
        action,
        shipment,
        delay_probability,
        constraints
    )

    feasible, reason = check_hard_constraints(
        scenario,
        constraints
    )

    scenario["constraint_status"] = reason
    scenario["feasible"] = feasible

    if not feasible:
        return scenario

    def objective(x):
        action_cost = (
            scenario["estimated_cost"]
        )

        delay_probability_value = (
            scenario[
                "scenario_delay_probability"
            ]
        )

        lead_time = (
            scenario["resulting_lead_time"]
        )

        risk_cost = (
            delay_probability_value
            * lead_time
            * constraints[
                "delay_penalty_per_day"
            ]
        )

        return (
            action_cost
            + risk_cost
            + x[0] ** 2
        )

    result = minimize(
        objective,
        x0=[0.0],
        bounds=[
            (0.0, 0.0)
        ],
        method="SLSQP"
    )

    if not result.success:
        scenario["feasible"] = False
        scenario["constraint_status"] = (
            "Optimization solver failed."
        )
        return scenario

    scenario["expected_business_cost"] = round(
        calculate_expected_business_cost(
            scenario,
            constraints
        ),
        2
    )

    scenario["risk_reduction"] = round(
        delay_probability
        - scenario[
            "scenario_delay_probability"
        ],
        4
    )

    scenario["cost_per_risk_reduction"] = round(
        scenario["estimated_cost"]
        / max(
            scenario["risk_reduction"],
            0.0001
        ),
        2
    )

    return scenario


def optimize_shipment(
    shipment,
    delay_probability,
    constraints=None
):
    if constraints is None:
        constraints = (
            DEFAULT_CONSTRAINTS.copy()
        )

    validate_constraints(
        constraints
    )

    if not 0 <= delay_probability <= 1:
        raise ValueError(
            "Delay probability must be between 0 and 1."
        )

    actions = [
        "Air Freight",
        "Secondary Supplier",
        "Delay Final Product Launch"
    ]

    results = []

    for action in actions:

        result = optimize_action(
            action,
            shipment,
            delay_probability,
            constraints
        )

        if result["feasible"]:
            results.append(result)

    results.sort(
        key=lambda item:
        item["expected_business_cost"]
    )

    for rank, result in enumerate(
        results,
        start=1
    ):
        result["rank"] = rank

    return results[:3]


def print_recommendations(
    shipment,
    delay_probability,
    recommendations
):
    print("\n" + "=" * 72)

    print(
        "SUPPLYPRESCRIPT - "
        "PRESCRIPTIVE DECISION ENGINE"
    )

    print("=" * 72)

    print(
        "\nCurrency:",
        CURRENCY
    )

    print(
        "Shipment ID:",
        shipment["shipment_id"].iloc[0]
    )

    print(
        "Supplier:",
        shipment["supplier"].iloc[0]
    )

    print(
        "Product:",
        shipment["product"].iloc[0]
    )

    print(
        "Region:",
        shipment["region"].iloc[0]
    )

    print(
        "Transport mode:",
        shipment["transport_mode"].iloc[0]
    )

    print(
        "Current inventory:",
        shipment["inventory"].iloc[0]
    )

    print(
        "Lead time:",
        shipment["lead_time_days"].iloc[0],
        "days"
    )

    print(
        "\nXGBoost predicted delay probability:",
        f"{delay_probability * 100:.2f}%"
    )

    print("\n" + "-" * 72)

    print(
        "FEASIBLE PRESCRIPTIVE ALTERNATIVES"
    )

    print("-" * 72)

    if not recommendations:

        print(
            "\nNo feasible alternative satisfies "
            "the configured hard constraints."
        )

        return

    for option in recommendations:

        print(
            f"\nOPTION {option['rank']}: "
            f"{option['action']}"
        )

        print(
            "Estimated action cost:",
            format_inr(
                option["estimated_cost"]
            )
        )

        print(
            "Scenario delay probability:",
            f"{option['scenario_delay_probability'] * 100:.2f}%"
        )

        print(
            "Resulting lead time:",
            f"{option['resulting_lead_time']:.2f}",
            "days"
        )

        print(
            "Risk reduction:",
            f"{option['risk_reduction'] * 100:.2f}%"
        )

        print(
            "Expected business cost:",
            format_inr(
                option[
                    "expected_business_cost"
                ]
            )
        )

        print(
            "Cost per risk reduction:",
            format_inr(
                option[
                    "cost_per_risk_reduction"
                ]
            )
        )

        print(
            "Constraint audit:",
            option["constraint_status"]
        )

    print("\n" + "=" * 72)


def main():

    model, model_features, data = (
        load_resources()
    )

    print(
        "Total shipments available:",
        len(data)
    )

    shipment_number = int(
        input(
            f"Enter shipment number "
            f"(1-{len(data)}): "
        )
    )

    if (
        shipment_number < 1
        or shipment_number > len(data)
    ):
        raise ValueError(
            "Shipment number is outside "
            "the available range."
        )

    shipment = data.iloc[
        [shipment_number - 1]
    ].copy()

    delay_probability = (
        predict_delay_probability(
            model,
            shipment,
            model_features
        )
    )

    recommendations = optimize_shipment(
        shipment,
        delay_probability
    )

    print_recommendations(
        shipment,
        delay_probability,
        recommendations
    )


if __name__ == "__main__":
    main()