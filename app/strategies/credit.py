from app.core.base import BillingResult, PricingStrategy


class QuotaCreditStrategy(PricingStrategy):
    name = "credit"
    description = "Subtracts a free quota and available usage credits."

    def calculate(
        self,
        usage_count: float,
        base_price: float,
        context: dict,
    ) -> BillingResult:
        free_quota = max(0.0, float(context.get("free_quota", 0)))
        credits = max(0.0, float(context.get("credits", 0)))
        billable_usage = max(0.0, usage_count - free_quota)
        gross_amount = billable_usage * base_price
        credit_applied = min(gross_amount, credits)
        amount = gross_amount - credit_applied

        return BillingResult(
            amount=amount,
            breakdown=[
                f"Usage: {usage_count}",
                f"Free quota: {free_quota}",
                f"Billable usage: {billable_usage}",
                f"Gross charge: {billable_usage} x {base_price} = {gross_amount}",
                f"Credits applied: {credit_applied}",
                f"Final amount: {gross_amount} - {credit_applied} = {amount}",
            ],
            strategy_name=self.name,
        )
