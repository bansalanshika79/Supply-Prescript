
import numpy as np
import pandas as pd
import joblib

from pathlib import Path
from scipy.optimize import Bounds, LinearConstraint, milp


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
    "supplier_capacity",
]

CATEGORICAL_COLUMNS = [
    "supplier",
    "product",
    "region",
    "transport_mode",
    "weather_risk",
]

# Configurable project assumptions, not learned ML outputs.
DEFAULT_CONSTRAINTS = {
    "max_budget": 1250000.0,
    "min_inventory": 100.0,
    "max_lead_time": 30.0,
    "air_freight_cost": 1250000.0,
    "secondary_supplier_premium": 0.10,
    "launch_delay_cost": 1000000.0,
    "delay_penalty_per_day": 50000.0,
    "review_risk_threshold": 0.30,
    "intervention_risk_threshold": 0.60,
    "critical_risk_threshold": 0.80,
}

# Scenario assumptions. Calibrate against actual outcomes before production use.
SCENARIO_FACTORS = {
    "Air Freight": {
        "delay_factor": 0.20,
        "lead_time_factor": 0.40,
    },
    "Secondary Supplier": {
        "delay_factor": 0.45,
        "lead_time_factor": 0.65,
    },
    "Delay Final Product Launch": {
        "delay_factor": 0.20,
        "lead_time_factor": 1.00,
    },
}

OFFICIAL_ACTIONS = (
    "Air Freight",
    "Secondary Supplier",
    "Delay Final Product Launch",
)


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
    for path in (MODEL_PATH, FEATURES_PATH, DATA_PATH):
        if not path.exists():
            raise FileNotFoundError(
                f"Required project file not found: {path}"
            )

    model = joblib.load(MODEL_PATH)
    model_features = joblib.load(FEATURES_PATH)
    data = pd.read_csv(DATA_PATH)

    return model, model_features, data


def prepare_shipment(shipment, model_features):
    if not isinstance(shipment, pd.DataFrame):
        raise ValueError(
            "Shipment must be a pandas DataFrame."
        )

    if len(shipment) != 1:
        raise ValueError(
            "Exactly one shipment must be provided."
        )

    missing_columns = [
        column
        for column in FEATURE_COLUMNS
        if column not in shipment.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing shipment columns: {missing_columns}"
        )

    shipment_data = shipment[FEATURE_COLUMNS].copy()

    shipment_data = pd.get_dummies(
        shipment_data,
        columns=CATEGORICAL_COLUMNS,
    )

    return shipment_data.reindex(
        columns=model_features,
        fill_value=False,
    )


def predict_delay_probability(
    model,
    shipment,
    model_features,
):
    features = prepare_shipment(
        shipment,
        model_features,
    )

    probabilities = model.predict_proba(features)

    if probabilities.ndim != 2 or probabilities.shape[1] < 2:
        raise ValueError(
            "Model does not provide a delayed-class probability."
        )

    probability = float(probabilities[0][1])

    if not np.isfinite(probability) or not 0 <= probability <= 1:
        raise ValueError(
            "Model returned an invalid delay probability."
        )

    return probability


def validate_constraints(constraints):
    required = (
        "max_budget",
        "min_inventory",
        "max_lead_time",
        "air_freight_cost",
        "secondary_supplier_premium",
        "launch_delay_cost",
        "delay_penalty_per_day",
        "review_risk_threshold",
        "intervention_risk_threshold",
        "critical_risk_threshold",
    )

    normalized = {}

    for key in required:
        if key not in constraints:
            raise ValueError(
                f"Missing optimization constraint: {key}"
            )

        try:
            value = float(constraints[key])
        except (TypeError, ValueError):
            raise ValueError(
                f"Constraint '{key}' must be numeric."
            ) from None

        if not np.isfinite(value):
            raise ValueError(
                f"Constraint '{key}' must be finite."
            )

        normalized[key] = value

    positive_fields = (
        "max_budget",
        "max_lead_time",
        "air_freight_cost",
    )

    for key in positive_fields:
        if normalized[key] <= 0:
            raise ValueError(
                f"{key} must be greater than zero."
            )

    non_negative_fields = (
        "min_inventory",
        "secondary_supplier_premium",
        "launch_delay_cost",
        "delay_penalty_per_day",
    )

    for key in non_negative_fields:
        if normalized[key] < 0:
            raise ValueError(
                f"{key} cannot be negative."
            )

    thresholds = [
        normalized["review_risk_threshold"],
        normalized["intervention_risk_threshold"],
        normalized["critical_risk_threshold"],
    ]

    if any(not 0 <= value <= 1 for value in thresholds):
        raise ValueError(
            "Risk thresholds must be between 0 and 1."
        )

    if thresholds != sorted(thresholds):
        raise ValueError(
            "Risk thresholds must be in ascending order."
        )

    # Validate successfully without silently mutating caller data.
    return normalized


def validate_shipment(shipment):
    """Validate shipment structure and numeric business inputs."""

    if not isinstance(shipment, pd.DataFrame):
        raise ValueError(
            "Shipment must be a pandas DataFrame."
        )

    if len(shipment) != 1:
        raise ValueError(
            "Exactly one shipment must be provided."
        )

    missing_columns = [
        column
        for column in FEATURE_COLUMNS
        if column not in shipment.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing shipment columns: {missing_columns}"
        )

    numeric_columns = [
        "quantity",
        "demand",
        "inventory",
        "lead_time_days",
        "shipping_cost",
        "supplier_reliability",
        "supplier_capacity",
    ]

    for column in numeric_columns:
        value = pd.to_numeric(
            shipment[column],
            errors="coerce",
        ).iloc[0]

        if pd.isna(value) or not np.isfinite(float(value)):
            raise ValueError(
                f"Shipment field '{column}' must be numeric and finite."
            )

        if float(value) < 0:
            raise ValueError(
                f"Shipment field '{column}' cannot be negative."
            )

    reliability = float(
        shipment["supplier_reliability"].iloc[0]
    )

    if reliability > 1:
        raise ValueError(
            "Supplier reliability must be between 0 and 1."
        )


def calculate_scenario(
    action,
    shipment,
    delay_probability,
    constraints,
):
    if action not in OFFICIAL_ACTIONS:
        raise ValueError(
            f"Unsupported action: {action}"
        )

    factors = SCENARIO_FACTORS[action]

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

    if action == "Air Freight":
        action_cost = constraints["air_freight_cost"]
    elif action == "Secondary Supplier":
        action_cost = (
            current_shipping_cost
            * (1 + constraints["secondary_supplier_premium"])
        )
    else:
        action_cost = constraints["launch_delay_cost"]

    scenario_probability = (
        delay_probability * factors["delay_factor"]
    )
    scenario_lead_time = (
        current_lead_time * factors["lead_time_factor"]
    )

    return {
        "action": action,
        "estimated_cost": float(action_cost),
        "baseline_delay_probability": float(delay_probability),
        "scenario_delay_probability": float(
            scenario_probability
        ),
        "resulting_lead_time": float(scenario_lead_time),
        "resulting_inventory": current_inventory,
        "quantity": quantity,
        "supplier_capacity": supplier_capacity,
        "estimate_basis": "Configured scenario assumptions",
    }


def check_hard_constraints(scenario, constraints):
    checks = [
        (
            scenario["estimated_cost"] <= constraints["max_budget"],
            "Maximum budget exceeded.",
        ),
        (
            scenario["resulting_lead_time"]
            <= constraints["max_lead_time"],
            "Maximum lead-time constraint violated.",
        ),
        (
            scenario["resulting_inventory"]
            >= constraints["min_inventory"],
            "Minimum inventory constraint violated.",
        ),
        (
            scenario["quantity"]
            <= scenario["supplier_capacity"],
            "Supplier capacity constraint violated.",
        ),
    ]

    for passed, message in checks:
        if not passed:
            return False, message

    return True, "All hard constraints satisfied."


def calculate_expected_business_cost(
    scenario,
    constraints,
):
    expected_delay_exposure = (
        scenario["scenario_delay_probability"]
        * scenario["resulting_lead_time"]
    )

    expected_delay_penalty = (
        expected_delay_exposure
        * constraints["delay_penalty_per_day"]
    )

    return (
        scenario["estimated_cost"]
        + expected_delay_penalty
    )


def determine_risk_status(probability, constraints):
    if probability >= constraints["critical_risk_threshold"]:
        return "Critical intervention"
    if probability >= constraints["intervention_risk_threshold"]:
        return "Active intervention"
    if probability >= constraints["review_risk_threshold"]:
        return "Review alternatives"

    return "Monitor current plan"


def solve_best_action(feasible_options, constraints):
    """Select one minimum-cost feasible action using binary MILP."""

    if not feasible_options:
        return None

    costs = np.array(
        [
            option["expected_business_cost"]
            for option in feasible_options
        ],
        dtype=float,
    )

    action_costs = np.array(
        [
            option["estimated_cost"]
            for option in feasible_options
        ],
        dtype=float,
    )

    number_of_actions = len(feasible_options)

    matrix = np.vstack(
        [
            np.ones(number_of_actions),
            action_costs,
        ]
    )

    linear_constraints = LinearConstraint(
        matrix,
        lb=np.array([1.0, -np.inf]),
        ub=np.array([1.0, constraints["max_budget"]]),
    )

    result = milp(
        c=costs,
        integrality=np.ones(number_of_actions),
        bounds=Bounds(
            np.zeros(number_of_actions),
            np.ones(number_of_actions),
        ),
        constraints=linear_constraints,
        options={"disp": False},
    )

    if not result.success or result.x is None:
        raise RuntimeError(
            f"Prescriptive solver failed: {result.message}"
        )

    selected_index = int(np.argmax(result.x))

    if result.x[selected_index] < 0.5:
        raise RuntimeError(
            "Solver did not select a valid business action."
        )

    return feasible_options[selected_index]["action"]


def optimize_shipment(
    shipment,
    delay_probability,
    constraints=None,
):
    if constraints is None:
        active_constraints = DEFAULT_CONSTRAINTS.copy()
    else:
        active_constraints = constraints.copy()

    active_constraints = validate_constraints(
        active_constraints
    )

    validate_shipment(shipment)

    try:
        probability = float(delay_probability)
    except (TypeError, ValueError):
        raise ValueError(
            "Delay probability must be numeric and between 0 and 1."
        ) from None

    if (
        not np.isfinite(probability)
        or not 0 <= probability <= 1
    ):
        raise ValueError(
            "Delay probability must be between 0 and 1."
        )

    risk_status = determine_risk_status(
        probability,
        active_constraints,
    )

    scenarios = []

    for action in OFFICIAL_ACTIONS:
        scenario = calculate_scenario(
            action,
            shipment,
            probability,
            active_constraints,
        )

        feasible, reason = check_hard_constraints(
            scenario,
            active_constraints,
        )

        scenario["feasible"] = feasible
        scenario["constraint_status"] = reason

        if not feasible:
            continue

        scenario["expected_business_cost"] = round(
            calculate_expected_business_cost(
                scenario,
                active_constraints,
            ),
            2,
        )

        risk_reduction = (
            probability
            - scenario["scenario_delay_probability"]
        )

        scenario["risk_reduction"] = round(
            risk_reduction,
            6,
        )
        scenario["risk_reduction_percentage_points"] = round(
            risk_reduction * 100,
            2,
        )

        if risk_reduction > 0:
            cost_per_percentage_point = (
                scenario["estimated_cost"]
                / (risk_reduction * 100)
            )
            scenario["cost_per_1_percent_risk_reduction"] = round(
                cost_per_percentage_point,
                2,
            )
        else:
            scenario["cost_per_1_percent_risk_reduction"] = None

        scenarios.append(scenario)

    scenarios.sort(
        key=lambda option: (
            option["expected_business_cost"],
            option["estimated_cost"],
            option["action"],
        )
    )

    recommended_action = None

    if risk_status != "Monitor current plan":
        recommended_action = solve_best_action(
            scenarios,
            active_constraints,
        )

    for rank, scenario in enumerate(scenarios, start=1):
        scenario["rank"] = rank
        scenario["risk_status"] = risk_status
        scenario["recommended_action"] = recommended_action
        scenario["is_recommended"] = (
            scenario["action"] == recommended_action
        )

    return scenarios[:3]


def print_recommendations(
    shipment,
    delay_probability,
    recommendations,
):
    print("\n" + "=" * 72)
    print("SUPPLYPRESCRIPT - PRESCRIPTIVE DECISION ENGINE")
    print("=" * 72)

    print("Currency:", CURRENCY)
    print("Shipment ID:", shipment["shipment_id"].iloc[0])
    print("Supplier:", shipment["supplier"].iloc[0])
    print("Product:", shipment["product"].iloc[0])
    print("Region:", shipment["region"].iloc[0])
    print("Transport mode:", shipment["transport_mode"].iloc[0])
    print(
        "Baseline XGBoost delay probability:",
        f"{delay_probability * 100:.2f}%",
    )

    if recommendations:
        print("Risk status:", recommendations[0]["risk_status"])

    if not recommendations:
        print(
            "\nNo feasible alternative satisfies the configured constraints."
        )
        print("=" * 72)
        return

    if recommendations[0]["recommended_action"] is None:
        print(
            "Decision: Monitor the current plan; "
            "intervention is not justified."
        )
        print(
            "The alternatives below are scenario comparisons, "
            "not recommendations."
        )
    else:
        print(
            "Selected action:",
            recommendations[0]["recommended_action"],
        )

    print("\nFEASIBLE SCENARIO ALTERNATIVES")
    print("-" * 72)

    for option in recommendations:
        print(f"\nOPTION {option['rank']}: {option['action']}")
        print(
            "Estimated action cost:",
            format_inr(option["estimated_cost"]),
        )
        print(
            "Scenario delay probability:",
            f"{option['scenario_delay_probability'] * 100:.2f}%",
        )
        print(
            "Resulting lead time:",
            f"{option['resulting_lead_time']:.2f} days",
        )
        print(
            "Risk reduction:",
            f"{option['risk_reduction_percentage_points']:.2f} "
            "percentage points",
        )
        print(
            "Expected business cost:",
            format_inr(option["expected_business_cost"]),
        )
        print("Constraint audit:", option["constraint_status"])
        print("Estimate basis:", option["estimate_basis"])

        if option["is_recommended"]:
            print(
                "Decision status: Selected by the optimization solver"
            )

    print("\n" + "=" * 72)


def main():
    model, model_features, data = load_resources()

    print("Total shipments available:", len(data))

    shipment_number = int(
        input(
            f"Enter shipment number (1-{len(data)}): "
        )
    )

    if not 1 <= shipment_number <= len(data):
        raise ValueError(
            "Shipment number is outside the available range."
        )

    shipment = data.iloc[
        [shipment_number - 1]
    ].copy()

    delay_probability = predict_delay_probability(
        model,
        shipment,
        model_features,
    )

    recommendations = optimize_shipment(
        shipment,
        delay_probability,
    )

    print_recommendations(
        shipment,
        delay_probability,
        recommendations,
    )


if __name__ == "__main__":
    main()
