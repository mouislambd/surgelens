from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class BillingResult:
    amount: float
    breakdown: list[str]
    strategy_name: str


class PricingStrategy(ABC):
    name: str
    description: str

    @abstractmethod
    def calculate(
        self,
        usage_count: float,
        base_price: float,
        context: dict,
    ) -> BillingResult:
        """Calculate the billed amount and its step-by-step breakdown."""
