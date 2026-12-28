# SurgeLens

SurgeLens is a small FastAPI project that demonstrates the Strategy Pattern for pricing.
The active strategy is selected at runtime, and a shadow strategy can run beside it without
changing the billing context.

## Run

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` for the API documentation.

## Strategies

- `flat`: `usage_count * base_price`
- `tiered`: progressive 100/400/remainder slabs at 1.0x, 0.85x, and 0.70x
- `surge`: usage charge multiplied by `context["surge_multiplier"]` (default `1.5`)
- `credit`: subtracts `context["free_quota"]`, then applies `context["credits"]`
- `weekend`: caps a weekend charge at `context["weekend_cap"]` (default `1000`)

## Strategy Pattern

`app/core/base.py` defines the `PricingStrategy` interface. `app/core/registry.py` maps names
to strategy instances, and `BillingContext` executes or compares them through that interface.
No pricing strategy is selected with an `if`/`elif` chain.

To add a strategy:

1. Create a class that extends `PricingStrategy` in `app/strategies/`.
2. Implement `name`, `description`, and `calculate(...)`.
3. Export an instance in `app/core/registry.py`.

Existing strategies, billing context code, and endpoints require no changes.

## Strategy verification

- `GET /strategy-proof` reports the active concrete class and Strategy Pattern state.
- `POST /calculate` identifies the strategy class that executed.
- `POST /compare` returns both active and shadow `strategy_name`, `amount`, and `breakdown`
  values, plus `diff`, `diff_percent`, and Strategy Pattern proof fields.
