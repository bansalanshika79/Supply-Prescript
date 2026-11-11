
from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


AllowedAction = Literal[
    "Air Freight",
    "Secondary Supplier",
    "Delay Final Product Launch",
]


class DecisionExecuteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    shipment_id: str = Field(
        min_length=1,
        max_length=100,
    )

    selected_action: AllowedAction

    idempotency_key: str = Field(
        min_length=16,
        max_length=100,
        pattern=r"^[A-Za-z0-9._:-]+$",
    )

    @field_validator("shipment_id")
    @classmethod
    def validate_shipment_id(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Shipment ID cannot be empty.")

        return value


class DecisionExecuteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    decision_id: UUID = Field(validation_alias="id")
    shipment_id: str
    selected_action: str
    estimated_cost: Decimal
    currency: str
    delay_probability: Decimal
    scenario_delay_probability: Decimal
    risk_status: str
    status: str
    created_at: datetime
    replayed: bool = False

class DecisionHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    decision_id: UUID = Field(validation_alias="id")
    shipment_id: str
    selected_action: str
    estimated_cost: Decimal
    currency: str
    delay_probability: Decimal
    scenario_delay_probability: Decimal
    risk_status: str
    status: str
    created_at: datetime


class DecisionHistoryResponse(BaseModel):
    items: list[DecisionHistoryItem]
    total: int
    page: int
    page_size: int
    total_pages: int
