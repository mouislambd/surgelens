from pydantic import BaseModel, Field


class StrategyInfo(BaseModel):
    name: str
    description: str


class CalculateRequest(BaseModel):
    strategy: str
    usage_count: float = Field(ge=0)
    base_price: float = Field(ge=0)
    context: dict = Field(default_factory=dict)


class CompareRequest(BaseModel):
    active_strategy: str
    shadow_strategy: str
    usage_count: float = Field(ge=0)
    base_price: float = Field(ge=0)
    context: dict = Field(default_factory=dict)
