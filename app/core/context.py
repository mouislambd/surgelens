from app.core.base import BillingResult, PricingStrategy


class UnknownStrategyError(LookupError):
    def __init__(self, strategy_name: str):
        self.strategy_name = strategy_name
        super().__init__(f"Unknown strategy: {strategy_name}")


class BillingContext:
    def __init__(
        self,
        registry: dict[str, PricingStrategy],
        active_strategy: PricingStrategy | None = None,
    ):
        self._registry = registry
        self.strategy = active_strategy

    def set_strategy(self, strategy: PricingStrategy) -> None:
        self.strategy = strategy

    def execute(
        self,
        usage_count: float,
        base_price: float,
        context: dict,
    ) -> BillingResult:
        if self.strategy is None:
            raise ValueError("An active strategy must be set")
        return self.strategy.calculate(usage_count, base_price, context)

    def resolve(self, strategy_name: str) -> PricingStrategy:
        strategy = self._registry.get(strategy_name)
        if strategy is None:
            raise UnknownStrategyError(strategy_name)
        return strategy

    def compare(
        self,
        candidate_strategy: PricingStrategy | str,
        usage_count: float,
        base_price: float,
        context: dict,
    ) -> dict:
        if self.strategy is None:
            raise ValueError("An active strategy must be set")

        candidate = (
            self.resolve(candidate_strategy)
            if isinstance(candidate_strategy, str)
            else candidate_strategy
        )
        active_strategy = self.strategy
        active = active_strategy.calculate(usage_count, base_price, context)

        try:
            self.strategy = candidate
            shadow = candidate.calculate(usage_count, base_price, context)
        finally:
            self.strategy = active_strategy

        diff = active.amount - shadow.amount
        diff_percent = (diff / shadow.amount * 100) if shadow.amount else 0.0
        return {
            "active": self._result_payload(active),
            "shadow": self._result_payload(shadow),
            "diff": diff,
            "diff_percent": diff_percent,
        }

    @staticmethod
    def _result_payload(result: BillingResult) -> dict:
        return {
            "strategy_name": result.strategy_name,
            "amount": result.amount,
            "breakdown": result.breakdown,
        }
