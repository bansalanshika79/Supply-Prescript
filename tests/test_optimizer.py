
import numpy as np
import pandas as pd
import pytest

from src.optimizer import (
    DEFAULT_CONSTRAINTS,
    OFFICIAL_ACTIONS,
    optimize_shipment,
    validate_constraints,
)


@pytest.fixture
def sample_shipment():
    """Build an isolated shipment fixture for optimizer tests."""
    return pd.DataFrame(
        [
            {
                "shipment_id": "TEST001",
                "supplier": "Supplier_A",
                "product": "Sensor",
                "region": "Central",
                "transport_mode": "Road",
                "quantity": 100,
                "demand": 150,
                "inventory": 500,
                "lead_time_days": 12,
                "shipping_cost": 500,
                "weather_risk": "Low",
                "supplier_reliability": 0.9,
                "supplier_capacity": 500,
            }
        ]
    )


@pytest.fixture
def constraints():
    return DEFAULT_CONSTRAINTS.copy()


def test_only_official_actions_are_returned(
    sample_shipment, constraints
):
    results = optimize_shipment(
        sample_shipment, 0.70, constraints
    )

    assert all(
        result["action"] in OFFICIAL_ACTIONS
        for result in results
    )


def test_at_most_three_alternatives_are_returned(
    sample_shipment, constraints
):
    results = optimize_shipment(
        sample_shipment, 0.70, constraints
    )

    assert len(results) <= 3


def test_feasible_options_respect_budget(
    sample_shipment, constraints
):
    constraints["max_budget"] = 600

    results = optimize_shipment(
        sample_shipment, 0.70, constraints
    )

    assert results
    assert all(
        result["estimated_cost"] <= constraints["max_budget"]
        for result in results
    )


def test_inventory_constraint_is_enforced(
    sample_shipment, constraints
):
    constraints["min_inventory"] = 600

    results = optimize_shipment(
        sample_shipment, 0.70, constraints
    )

    assert results == []


def test_lead_time_constraint_is_enforced(
    sample_shipment, constraints
):
    constraints["max_lead_time"] = 5

    results = optimize_shipment(
        sample_shipment, 0.70, constraints
    )

    assert all(
        result["resulting_lead_time"] <= 5
        for result in results
    )


def test_supplier_capacity_constraint_is_enforced(
    sample_shipment, constraints
):
    sample_shipment.loc[0, "quantity"] = 600
    sample_shipment.loc[0, "supplier_capacity"] = 500

    results = optimize_shipment(
        sample_shipment, 0.70, constraints
    )

    assert results == []


@pytest.mark.parametrize(
    "probability",
    [-0.01, 1.01, -1, 2],
)
def test_invalid_delay_probabilities_are_rejected(
    sample_shipment, constraints, probability
):
    with pytest.raises(ValueError):
        optimize_shipment(
            sample_shipment, probability, constraints
        )


def test_invalid_budget_is_rejected(constraints):
    constraints["max_budget"] = 0

    with pytest.raises(ValueError):
        validate_constraints(constraints)


def test_negative_inventory_requirement_is_rejected(
    constraints,
):
    constraints["min_inventory"] = -1

    with pytest.raises(ValueError):
        validate_constraints(constraints)


def test_missing_constraint_is_rejected(constraints):
    del constraints["max_budget"]

    with pytest.raises(ValueError):
        validate_constraints(constraints)


def test_results_are_ranked_by_expected_business_cost(
    sample_shipment, constraints
):
    results = optimize_shipment(
        sample_shipment, 0.70, constraints
    )

    costs = [
        result["expected_business_cost"]
        for result in results
    ]

    assert costs == sorted(costs)


def test_results_have_sequential_ranks(
    sample_shipment, constraints
):
    results = optimize_shipment(
        sample_shipment, 0.70, constraints
    )

    assert [
        result["rank"] for result in results
    ] == list(range(1, len(results) + 1))


def test_valid_high_risk_shipment_returns_three_alternatives(
    sample_shipment, constraints
):
    results = optimize_shipment(
        sample_shipment, 0.70, constraints
    )

    assert len(results) == 3
    assert {result["action"] for result in results} == set(
        OFFICIAL_ACTIONS
    )
    assert all(result["feasible"] is True for result in results)
    assert all(
        result["expected_business_cost"] >= 0
        for result in results
    )


def test_low_risk_shipment_does_not_trigger_intervention(
    sample_shipment, constraints
):
    results = optimize_shipment(
        sample_shipment, 0.10, constraints
    )

    assert results
    assert all(
        result["risk_status"] == "Monitor current plan"
        for result in results
    )
    assert all(
        result["recommended_action"] is None
        for result in results
    )
    assert all(
        result["is_recommended"] is False
        for result in results
    )


def test_high_risk_shipment_selects_one_feasible_action(
    sample_shipment, constraints
):
    results = optimize_shipment(
        sample_shipment, 0.70, constraints
    )

    selected = [
        result for result in results
        if result["is_recommended"]
    ]

    assert results
    assert len(selected) == 1
    assert selected[0]["feasible"] is True
    assert (
        selected[0]["action"]
        == selected[0]["recommended_action"]
    )


def test_selected_action_has_lowest_expected_business_cost(
    sample_shipment, constraints
):
    results = optimize_shipment(
        sample_shipment, 0.70, constraints
    )

    selected = [
        result for result in results
        if result["is_recommended"]
    ]

    assert len(selected) == 1

    minimum_cost = min(
        result["expected_business_cost"]
        for result in results
    )

    assert selected[0]["expected_business_cost"] == pytest.approx(
        minimum_cost
    )


def test_risk_reduction_is_reported_in_percentage_points(
    sample_shipment, constraints
):
    results = optimize_shipment(
        sample_shipment, 0.70, constraints
    )

    assert results

    for result in results:
        expected = round(
            (
                result["baseline_delay_probability"]
                - result["scenario_delay_probability"]
            ) * 100,
            2,
        )

        assert (
            result["risk_reduction_percentage_points"]
            == expected
        )


def test_zero_delay_probability_is_valid(
    sample_shipment, constraints
):
    results = optimize_shipment(
        sample_shipment, 0.0, constraints
    )

    assert results
    assert all(
        result["baseline_delay_probability"] == 0.0
        for result in results
    )
    assert all(
        result["risk_reduction"] == 0.0
        for result in results
    )


def test_probability_of_one_is_valid(
    sample_shipment, constraints
):
    results = optimize_shipment(
        sample_shipment, 1.0, constraints
    )

    assert results
    assert all(
        result["baseline_delay_probability"] == 1.0
        for result in results
    )


def test_restrictive_budget_never_returns_over_budget_action(
    sample_shipment, constraints
):
    constraints["max_budget"] = 1000.0

    results = optimize_shipment(
        sample_shipment, 0.70, constraints
    )

    assert all(
        result["estimated_cost"] <= 1000.0
        for result in results
    )


def test_budget_below_every_action_returns_no_alternatives(
    sample_shipment, constraints
):
    constraints["max_budget"] = 1.0

    results = optimize_shipment(
        sample_shipment, 0.70, constraints
    )

    assert results == []


def test_missing_shipment_field_is_rejected(
    sample_shipment,
):
    sample_shipment = sample_shipment.drop(
        columns=["supplier_capacity"]
    )

    with pytest.raises(ValueError, match="supplier_capacity"):
        optimize_shipment(sample_shipment, 0.70)


@pytest.mark.parametrize(
    "invalid_value",
    [float("nan"), float("inf"), float("-inf")],
)
def test_non_finite_delay_probability_is_rejected(
    sample_shipment, invalid_value
):
    with pytest.raises(ValueError):
        optimize_shipment(
            sample_shipment,
            invalid_value,
        )


@pytest.mark.parametrize(
    "column",
    [
        "quantity",
        "demand",
        "inventory",
        "lead_time_days",
        "shipping_cost",
        "supplier_capacity",
    ],
)
def test_negative_shipment_values_are_rejected(
    sample_shipment, column
):
    sample_shipment.loc[0, column] = -1

    with pytest.raises(ValueError, match=column):
        optimize_shipment(
            sample_shipment,
            0.70,
        )


def test_supplier_reliability_above_one_is_rejected(
    sample_shipment,
):
    sample_shipment.loc[0, "supplier_reliability"] = 1.5

    with pytest.raises(
        ValueError,
        match="Supplier reliability",
    ):
        optimize_shipment(
            sample_shipment,
            0.70,
        )


def test_non_numeric_shipment_value_is_rejected(
    sample_shipment,
):
    sample_shipment["quantity"] = (
        sample_shipment["quantity"].astype(object)
    )
    sample_shipment.loc[0, "quantity"] = "invalid"

    with pytest.raises(ValueError, match="quantity"):
        optimize_shipment(
            sample_shipment,
            0.70,
        )


def test_unordered_risk_thresholds_are_rejected(
    constraints,
):
    constraints["review_risk_threshold"] = 0.70
    constraints["intervention_risk_threshold"] = 0.30

    with pytest.raises(
        ValueError,
        match="ascending order",
    ):
        validate_constraints(constraints)
