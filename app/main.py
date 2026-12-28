import json
import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi import Depends, Query, Request
from fastapi.responses import JSONResponse

from app.core.context import BillingContext, UnknownStrategyError
from app.core.registry import strategy_registry
from app.db import AuditDatabase
from app.security import require_api_key
from app.schemas import (
    CalculateRequest,
    CompareRequest,
    StrategyInfo,
)

logger = logging.getLogger("surgelens.http")


@asynccontextmanager
async def lifespan(application: FastAPI):
    application.state.database.initialize()
    yield


app = FastAPI(
    title="SurgeLens",
    description="A Strategy Pattern pricing showcase.",
    lifespan=lifespan,
)
app.state.database = AuditDatabase()


def get_database(request: Request) -> AuditDatabase:
    return request.app.state.database


@app.middleware("http")
async def log_http_requests(request: Request, call_next):
    started_at = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        logger.info(
            json.dumps(
                {
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": status_code,
                    "latency_ms": round((time.perf_counter() - started_at) * 1000, 2),
                }
            )
        )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    detail = exc.detail if isinstance(exc.detail, str) else json.dumps(exc.detail)
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": detail},
        headers=exc.headers,
    )


@app.exception_handler(UnknownStrategyError)
async def unknown_strategy_handler(request: Request, exc: UnknownStrategyError):
    return JSONResponse(status_code=404, content={"error": str(exc)})


@app.get("/strategies", response_model=list[StrategyInfo])
def list_strategies() -> list[StrategyInfo]:
    return [
        StrategyInfo(name=name, description=strategy.description)
        for name, strategy in strategy_registry.items()
    ]


@app.post("/calculate")
def calculate(
    request: CalculateRequest,
    database: AuditDatabase = Depends(get_database),
    _: None = Depends(require_api_key),
):
    billing_context = BillingContext(strategy_registry)
    strategy = billing_context.resolve(request.strategy)
    billing_context.set_strategy(strategy)
    result = billing_context.execute(
        request.usage_count,
        request.base_price,
        request.context,
    )
    database.add_audit_log(
        endpoint="/calculate",
        active_strategy=result.strategy_name,
        shadow_strategy=None,
        usage_count=request.usage_count,
        base_price=request.base_price,
        active_amount=result.amount,
        shadow_amount=None,
        diff=None,
        breakdown={"active": result.breakdown},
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


@app.post("/compare")
def compare(
    request: CompareRequest,
    database: AuditDatabase = Depends(get_database),
    _: None = Depends(require_api_key),
):
    billing_context = BillingContext(strategy_registry)
    active = billing_context.resolve(request.active_strategy)
    shadow = billing_context.resolve(request.shadow_strategy)
    billing_context.set_strategy(active)
    comparison = billing_context.compare(
        shadow,
        request.usage_count,
        request.base_price,
        request.context,
    )
    database.add_audit_log(
        endpoint="/compare",
        active_strategy=comparison["active"]["strategy_name"],
        shadow_strategy=comparison["shadow"]["strategy_name"],
        usage_count=request.usage_count,
        base_price=request.base_price,
        active_amount=comparison["active"]["amount"],
        shadow_amount=comparison["shadow"]["amount"],
        diff=comparison["diff"],
        breakdown={
            "active": comparison["active"]["breakdown"],
            "shadow": comparison["shadow"]["breakdown"],
        },
    )
    comparison.update(
        {
            "pattern": "Strategy",
            "switched_at_runtime": True,
            "active_strategy_class": type(active).__name__,
            "shadow_strategy_class": type(shadow).__name__,
        }
    )
    return comparison


@app.get("/history", dependencies=[Depends(require_api_key)])
def history(
    limit: int = Query(default=20, ge=1, le=100),
    database: AuditDatabase = Depends(get_database),
):
    return database.recent_audit_logs(limit)


@app.get("/health")
def health():
    return {"status": "ok", "service": "SurgeLens"}


@app.get("/strategy-proof")
def strategy_proof():
    return {
        "pattern": "Strategy",
        "switched_at_runtime": True,
        "registered_strategies": [
            {"name": name, "class": type(strategy).__name__}
            for name, strategy in strategy_registry.items()
        ],
    }
