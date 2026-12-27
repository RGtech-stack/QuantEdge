# QuantEdge

QuantEdge is a leakage-conscious, cost-aware research framework for evaluating NIFTY 50 constituent strategies.

**This is research software, not investment advice.**

## Quick start

```powershell
uv sync --locked
uv run pytest -q
uv run quantedge verify-log
uv run quantedge summary
```

## Status

- **Project scaffold:** implemented and covered by synthetic tests.
- **Verified official costs:** not complete; the cost config intentionally remains blank and refuses to run.
- **Universe evidence:** not complete.
- **Data download and quality review:** not run.
- **Benchmarks:** not run.
- **Linear model:** not run.
- **LightGBM:** not run.
- **Development and holdout experiments:** not run.
- **Published results:** none; no development or holdout results are claimed.

See [docs/PREREGISTRATION.md](docs/PREREGISTRATION.md) and [LIMITATIONS.md](LIMITATIONS.md).