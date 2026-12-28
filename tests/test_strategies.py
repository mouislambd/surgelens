import pytest

from app.core.context import UnknownStrategyError
from app.core.context import BillingContext
from app.core.registry import strategy_registry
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


@pytest.fixture
def api_client(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from app.db import AuditDatabase
    from app.main import app

    monkeypatch.setenv("SURGELENS_API_KEY", "test-api-key")
    monkeypatch.setattr(
        app.state,
        "database",
        AuditDatabase(tmp_path / "test-surgelens.db"),
        raising=False,
    )
    with TestClient(app) as client:
        yield client


def test_health_is_public(api_client):
    response = api_client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "SurgeLens"}


def test_api_key_rejection_and_calculate_success(api_client):
    payload = {
        "strategy": "flat",
        "usage_count": 10,
        "base_price": 2.5,
    }

    assert api_client.post("/calculate", json=payload).status_code == 401
    rejected = api_client.get("/history", headers={"X-API-Key": "wrong"})
    assert rejected.status_code == 401
    assert rejected.json() == {"error": "Invalid or missing API key"}

    response = api_client.post(
        "/calculate",
        json=payload,
        headers={"X-API-Key": "test-api-key"},
    )
    assert response.status_code == 200
    assert response.json()["strategy_name"] == "flat"
    assert response.json()["amount"] == 25.0


def test_calculate_and_compare_are_saved_to_history(api_client):
    headers = {"X-API-Key": "test-api-key"}
    api_client.post(
        "/calculate",
        json={"strategy": "flat", "usage_count": 10, "base_price": 2},
        headers=headers,
    )
    comparison = api_client.post(
        "/compare",
        json={
            "active_strategy": "flat",
            "shadow_strategy": "surge",
            "usage_count": 10,
            "base_price": 2,
            "context": {"surge_multiplier": 1.5},
        },
        headers=headers,
    )

    assert comparison.status_code == 200
    assert comparison.json()["active"]["amount"] == 20.0
    assert comparison.json()["shadow"]["amount"] == 30.0
    assert comparison.json()["diff"] == -10.0

    history = api_client.get("/history", headers=headers)
    assert history.status_code == 200
    records = history.json()
    assert len(records) == 2
    assert records[0]["endpoint"] == "/compare"
    assert records[0]["active_strategy"] == "flat"
    assert records[0]["shadow_strategy"] == "surge"
    assert records[0]["active_amount"] == 20.0
    assert records[0]["shadow_amount"] == 30.0
    assert records[0]["diff"] == -10.0
    assert records[1]["endpoint"] == "/calculate"
    assert records[1]["shadow_amount"] is None


def test_history_limit_and_unknown_strategy_error(api_client):
    headers = {"X-API-Key": "test-api-key"}
    for usage in (1, 2, 3):
        response = api_client.post(
            "/calculate",
            json={"strategy": "flat", "usage_count": usage, "base_price": 1},
            headers=headers,
        )
        assert response.status_code == 200

    history = api_client.get("/history?limit=2", headers=headers)
    assert history.status_code == 200
    assert [row["usage_count"] for row in history.json()] == [3.0, 2.0]

    missing_strategy = api_client.post(
        "/calculate",
        json={"strategy": "missing", "usage_count": 1, "base_price": 1},
        headers=headers,
    )
    assert missing_strategy.status_code == 404
    assert missing_strategy.json() == {"error": "Unknown strategy: missing"}
