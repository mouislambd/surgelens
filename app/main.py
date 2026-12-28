from fastapi import FastAPI, HTTPException

from app.core.context import BillingContext, UnknownStrategyError
from app.core.registry import strategy_registry
from app.schemas import (
    CalculateRequest,
    CompareRequest,
    StrategyInfo,
)


app = FastAPI(
    title="SurgeLens",
    description="A Strategy Pattern pricing showcase.",
)
billing_context = BillingContext(strategy_registry)


@app.get("/strategies", response_model=list[StrategyInfo])
def list_strategies() -> list[StrategyInfo]:
    return [
        StrategyInfo(name=name, description=strategy.description)
        for name, strategy in strategy_registry.items()
    ]


@app.post("/calculate")
def calculate(request: CalculateRequest):
    try:
        strategy = billing_context.resolve(request.strategy)
        billing_context.set_strategy(strategy)
        result = billing_context.execute(
            request.usage_count,
            request.base_price,
            request.context,
        )
        return {
            "pattern": "Strategy",
            "switched_at_runtime": True,
            "executed_strategy": strategy.name,
            "strategy_class": type(strategy).__name__,
            "strategy_name": result.strategy_name,
            "amount": result.amount,
            "breakdown": result.breakdown,
        }
    except UnknownStrategyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/compare")
def compare(request: CompareRequest):
    try:
        active = billing_context.resolve(request.active_strategy)
        shadow = billing_context.resolve(request.shadow_strategy)
        billing_context.set_strategy(active)
        comparison = billing_context.compare(
            shadow,
            request.usage_count,
            request.base_price,
            request.context,
        )
        comparison.update({
            "pattern": "Strategy",
            "switched_at_runtime": True,
            "active_strategy_class": type(active).__name__,
            "shadow_strategy_class": type(shadow).__name__,
        })
        return comparison
    except UnknownStrategyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/strategy-proof")
def strategy_proof():
    return {
        "pattern": "Strategy",
        "switched_at_runtime": True,
        "active_strategy": billing_context.strategy.name if billing_context.strategy else None,
        "active_strategy_class": (
            type(billing_context.strategy).__name__
            if billing_context.strategy
            else None
        ),
    }
