from app.strategies.credit import QuotaCreditStrategy
from app.strategies.flat import FlatRateStrategy
from app.strategies.surge import PeakSurgeStrategy
from app.strategies.tiered import TieredSlabStrategy
from app.strategies.weekend_cap import WeekendCapStrategy


strategy_registry = {
    "flat": FlatRateStrategy(),
    "tiered": TieredSlabStrategy(),
    "surge": PeakSurgeStrategy(),
    "credit": QuotaCreditStrategy(),
    "weekend": WeekendCapStrategy(),
}
