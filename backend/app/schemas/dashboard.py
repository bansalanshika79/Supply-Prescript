
from pydantic import BaseModel, ConfigDict, Field


class ShipmentAnalytics(BaseModel):
    total_shipments: int = Field(ge=0)
    delayed_shipments: int = Field(ge=0)
    on_time_shipments: int = Field(ge=0)
    actual_delay_rate_percentage: float = Field(ge=0, le=100)
    average_delay_days: float | None = None
    average_lead_time_days: float | None = None


class ActionBreakdown(BaseModel):
    action: str
    decision_count: int = Field(ge=0)
    total_estimated_cost_inr: float = Field(ge=0)


class DecisionStatusBreakdown(BaseModel):
    status: str
    decision_count: int = Field(ge=0)


class DecisionAnalytics(BaseModel):
    total_decisions: int = Field(ge=0)
    total_estimated_cost_inr: float = Field(ge=0)
    action_breakdown: list[ActionBreakdown]
    status_breakdown: list[DecisionStatusBreakdown]


class DashboardAnalyticsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    currency: str
    shipments: ShipmentAnalytics
    decisions: DecisionAnalytics
class RiskDistributionItem(BaseModel):
    risk_status: str
    shipment_count: int
    percentage: float


class RiskDistributionResponse(BaseModel):
    status: str
    total_shipments: int
    risk_distribution: list[RiskDistributionItem]