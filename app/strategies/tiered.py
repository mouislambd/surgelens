from app.core.base import BillingResult, PricingStrategy


class TieredSlabStrategy(PricingStrategy):
    name = "tiered"
    description = "Applies progressive discounts across usage slabs."

    def calculate(
        self,
        usage_count: float,
        base_price: float,
        context: dict,
    ) -> BillingResult:
        slabs = (
            (100.0, 1.0),
            (400.0, 0.85),
            (float("inf"), 0.70),
        )
        remaining = max(0.0, usage_count)
        amount = 0.0
        breakdown = []

        for slab_limit, multiplier in slabs:
            slab_usage = min(remaining, slab_limit)
            slab_charge = slab_usage * base_price * multiplier
            amount += slab_charge
            breakdown.append(
                f"Slab {slab_usage}: {slab_usage} x {base_price} "
                f"x {multiplier} = {slab_charge}"
            )
            remaining -= slab_usage
            if remaining <= 0:
                break

        return BillingResult(
            amount=amount,
            breakdown=breakdown,
            strategy_name=self.name,
        )
