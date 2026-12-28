from app.core.base import BillingResult, PricingStrategy


class FlatRateStrategy(PricingStrategy):
    name = "flat"
    description = "Charges every unit at the base price."

    def calculate(
        self,
        usage_count: float,
        base_price: float,
        context: dict,
    ) -> BillingResult:
        amount = usage_count * base_price
        return BillingResult(
            amount=amount,
            breakdown=[
                f"Usage: {usage_count}",
                f"Base price: {base_price}",
                f"Flat charge: {usage_count} x {base_price} = {amount}",
            ],
            strategy_name=self.name,
        )
