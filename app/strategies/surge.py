from app.core.base import BillingResult, PricingStrategy


class PeakSurgeStrategy(PricingStrategy):
    name = "surge"
    description = "Applies a peak multiplier from context."

    def calculate(
        self,
        usage_count: float,
        base_price: float,
        context: dict,
    ) -> BillingResult:
        multiplier = float(context.get("surge_multiplier", 1.5))
        amount = usage_count * base_price * multiplier
        return BillingResult(
            amount=amount,
            breakdown=[
                f"Usage: {usage_count}",
                f"Base price: {base_price}",
                f"Peak surge multiplier: {multiplier}",
                f"Surge charge: {usage_count} x {base_price} x {multiplier} = {amount}",
            ],
            strategy_name=self.name,
        )
