from app.core.base import BillingResult, PricingStrategy


class WeekendCapStrategy(PricingStrategy):
    name = "weekend"
    description = "Caps weekend usage charges at a configurable amount."

    def calculate(
        self,
        usage_count: float,
        base_price: float,
        context: dict,
    ) -> BillingResult:
        gross_amount = usage_count * base_price
        is_weekend = bool(context.get("is_weekend", False))
        configured_cap = max(0.0, float(context.get("weekend_cap", 1000.0)))
        amount = min(gross_amount, configured_cap) if is_weekend else gross_amount
        breakdown = [
            f"Usage: {usage_count}",
            f"Base price: {base_price}",
            f"Gross charge: {gross_amount}",
            f"Weekend: {is_weekend}",
        ]
        breakdown.append(
            f"Weekend cap applied: {configured_cap}; final amount: {amount}"
            if is_weekend
            else f"No weekend cap applied; final amount: {amount}"
        )
        return BillingResult(
            amount=amount,
            breakdown=breakdown,
            strategy_name=self.name,
        )
