import pytest

from app.core.context import BillingContext
from app.core.registry import strategy_registry
from app.core.context import UnknownStrategyError
from app.strategies.credit import QuotaCreditStrategy
from app.strategies.flat import FlatRateStrategy
from app.strategies.surge import PeakSurgeStrategy
from app.strategies.tiered import TieredSlabStrategy
from app.strategies.weekend_cap import WeekendCapStrategy


def test_flat_strategy():
    result = FlatRateStrategy().calculate(250, 2.0, {})
    assert result.amount == 500.0
    assert result.breakdown


def test_tiered_strategy():
    result = TieredSlabStrategy().calculate(600, 1.0, {})
    assert result.amount == pytest.approx(510.0)
    assert len(result.breakdown) == 3


def test_surge_strategy_default_multiplier():
    result = PeakSurgeStrategy().calculate(100, 3.0, {})
    assert result.amount == 450.0


def test_surge_strategy_custom_multiplier():
    result = PeakSurgeStrategy().calculate(100, 3.0, {"surge_multiplier": 2.0})
    assert result.amount == 600.0


def test_quota_credit_strategy():
    result = QuotaCreditStrategy().calculate(
        300,
        1.0,
        {"free_quota": 100, "credits": 50},
    )
    assert result.amount == 150.0


def test_credit_is_capped_at_gross_amount():
    result = QuotaCreditStrategy().calculate(
        20,
        1.0,
        {"free_quota": 10, "credits": 100},
    )
    assert result.amount == 0.0


def test_shadow_comparison():
    context = BillingContext(strategy_registry)
    context.set_strategy(FlatRateStrategy())
    comparison = context.compare(
        PeakSurgeStrategy(),
        100,
        2.0,
        {"surge_multiplier": 1.5},
    )
    assert comparison["active"]["strategy_name"] == "flat"
    assert comparison["active"]["amount"] == 200.0
    assert comparison["shadow"]["strategy_name"] == "surge"
    assert comparison["shadow"]["amount"] == 300.0
    assert comparison["diff"] == -100.0
    assert comparison["diff_percent"] == pytest.approx(-100.0 / 300.0 * 100)


def test_runtime_set_strategy():
    context = BillingContext(strategy_registry, FlatRateStrategy())
    context.set_strategy(PeakSurgeStrategy())
    result = context.execute(100, 2.0, {"surge_multiplier": 1.5})
    assert context.strategy.name == "surge"
    assert result.strategy_name == "surge"
    assert result.amount == 300.0


def test_unknown_strategy_handling():
    context = BillingContext(strategy_registry)
    with pytest.raises(UnknownStrategyError, match="Unknown strategy: missing"):
        context.resolve("missing")


def test_weekend_cap_strategy_applies_cap():
    result = WeekendCapStrategy().calculate(
        100,
        20.0,
        {"is_weekend": True, "weekend_cap": 900.0},
    )
    assert result.strategy_name == "weekend"
    assert result.amount == 900.0


def test_weekend_cap_strategy_ignores_cap_when_not_weekend():
    result = WeekendCapStrategy().calculate(
        100,
        20.0,
        {"is_weekend": False, "weekend_cap": 900.0},
    )
    assert result.amount == 2000.0
