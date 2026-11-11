
from unittest.mock import MagicMock

import pytest

from backend.app.services.decision_history_service import (
    get_decision_history,
)


@pytest.fixture
def db():
    database = MagicMock()
    return database


@pytest.fixture
def sample_decisions():
    return [
        MagicMock(
            shipment_id="SH00001",
            selected_action="Secondary Supplier",
            status="EXECUTED",
        ),
        MagicMock(
            shipment_id="SH00002",
            selected_action="Air Freight",
            status="EXECUTED",
        ),
    ]


def configure_database(db, total, decisions):
    db.execute.side_effect = [
        MagicMock(scalar_one=MagicMock(return_value=total)),
        MagicMock(
            scalars=MagicMock(
                return_value=MagicMock(all=MagicMock(return_value=decisions))
            )
        ),
    ]


def test_retrieve_all_decisions(db, sample_decisions):
    configure_database(db, 2, sample_decisions)

    result = get_decision_history(db)

    assert result["total"] == 2
    assert result["items"] == sample_decisions
    assert result["page"] == 1
    assert result["page_size"] == 20
    assert result["total_pages"] == 1
    assert db.execute.call_count == 2


def test_filter_by_shipment_id(db, sample_decisions):
    configure_database(db, 1, sample_decisions[:1])

    result = get_decision_history(
        db,
        shipment_id="SH00001",
    )

    assert result["total"] == 1
    assert result["items"] == sample_decisions[:1]


def test_filter_by_selected_action(db, sample_decisions):
    configure_database(db, 1, sample_decisions[:1])

    result = get_decision_history(
        db,
        selected_action="Secondary Supplier",
    )

    assert result["total"] == 1
    assert result["items"] == sample_decisions[:1]


def test_filter_by_status(db, sample_decisions):
    configure_database(db, 2, sample_decisions)

    result = get_decision_history(
        db,
        decision_status="EXECUTED",
    )

    assert result["total"] == 2
    assert result["items"] == sample_decisions


def test_combined_filters(db, sample_decisions):
    configure_database(db, 1, sample_decisions[:1])

    result = get_decision_history(
        db,
        shipment_id="SH00001",
        selected_action="Secondary Supplier",
        decision_status="EXECUTED",
    )

    assert result["total"] == 1
    assert result["items"] == sample_decisions[:1]


def test_pagination(db, sample_decisions):
    configure_database(db, 45, sample_decisions)

    result = get_decision_history(
        db,
        page=2,
        page_size=20,
    )

    assert result["page"] == 2
    assert result["page_size"] == 20
    assert result["total"] == 45
    assert result["total_pages"] == 3
    assert len(result["items"]) == 2


def test_invalid_page(db):
    with pytest.raises(ValueError):
        get_decision_history(db, page=0)

    db.execute.assert_not_called()


def test_invalid_page_size(db):
    with pytest.raises(ValueError):
        get_decision_history(db, page_size=101)

    db.execute.assert_not_called()
