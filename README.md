# QuantEdge

A research platform that tests whether trading signals still work on data they weren't built on, after realistic Indian transaction costs.

> **Research only, not investment advice.** QuantEdge does not place orders, connect to a broker, or recommend securities. Nothing in this repository shows that any strategy is profitable. A result that finds no reliable edge is a valid outcome, and it is the outcome this project is designed to report honestly.

## Question

After realistic costs and out of sample, do any simple signals beat a buy-and-hold benchmark on NIFTY 50 constituents?

## Status

Update each row only after its tests pass or its output is saved.

| Component | Status |
|---|---|
| Configuration validation (refuses unverified costs and unknown keys) | Not yet verified |
| Ticker and path safety checks | Not yet verified |
| Data cache with SHA-256 manifest | Not yet verified |
| Data-quality checks | Not yet run on real data |
| Point-in-time feature tests (prefix invariance) | Not yet verified |
| Triple-barrier labels (hand-checked tests) | Not yet verified |
| Backtester (hand-computed test) | Not yet verified |
| Purged walk-forward splits | Not yet verified |
| Experiment log (hash chain, anchor, trial counts) | Not yet verified |
| Verified cost configuration | **Not started.** No cost rate is accepted without an official source and date |
| Fixed universe with selection evidence | **Not started** |
| Development experiments on real data | **Not started** |
| Holdout evaluation (2022–2025, once) | **Not started** |
| Deflated Sharpe, combinatorial CV, dashboard | Out of scope for now |

No experiment results appear in this README. Results will be added only from logged runs, with commands and dates, in `docs/BENCHMARKS.md` and `docs/experiments/`.

## Research design

- **Data window:** 2015-06-01 to 2025-12-31. The extra year before 2016 gives the 252-day momentum feature history.
- **Development period:** 2016-01-01 to 2021-12-31. Models and parameters are chosen here only.
- **Holdout period:** 2022-01-01 to 2025-12-31. Read once, after the choice is frozen and committed.
- **Universe:** a fixed list of NIFTY 50 constituents, chosen with data available on the selection date. Each ticker has a recorded reason.
- **Benchmarks:** NIFTY 50 buy-and-hold, equal-weight monthly rebalancing, and cash.
- **Timing:** a decision made at a day's close earns the following day's return. This prevents trading at a price that was already known when the decision was made.
- **Costs:** buy and sell costs are modelled separately. Stamp duty applies to buys only. GST applies to brokerage and exchange and SEBI charges, not to trade value. Every rate is read from `config/costs_india.yaml`, which carries a source and a date for each value.
- **Slippage:** a stated assumption, not a measurement. It is reported through the 0x, 1x and 2x cost scenarios.
- **Validation:** purged walk-forward splits with an embargo. Training labels that finish after a test block starts are removed.
- **Trial accounting:** every configuration tried is recorded in `experiments/log.jsonl`, including failures. Cost scenarios belong to a single trial, not to three.

## Known limitations (summary)

- **Survivorship bias:** the universe is fixed. Stocks that left the index during the period are excluded, which flatters the results.
- **Unofficial data:** prices come from yfinance, which is not an official source and may contain errors or gaps.
- **Simplified simulation:** daily close-to-close prices, no lot sizes, no market impact, and no intraday execution.
- **One market, one period:** a few years of data is weak evidence in any direction.
- **Benchmark basis:** price-index benchmarks exclude dividends. Results must say which basis they use.
- **Tamper evidence is not tamper proof:** the experiment log detects edits and removals, but someone who rewrites the log and its anchor together can defeat it.

The full list is in [docs/LIMITATIONS.md](docs/LIMITATIONS.md).

## Quick start

Requirements: Python 3.11 or newer, [uv](https://docs.astral.sh/uv/), and [gitleaks](https://github.com/gitleaks/gitleaks) for secret scanning.

```powershell
git clone https://github.com/RGtech-stack/QuantEdge.git
cd QuantEdge
uv sync --locked
uv run pytest -q
uv run ruff check .
uv run mypy src
uv run quantedge verify-log
uv run quantedge summary
```

`verify-log` checks that the experiment log is intact and matches the committed anchor. On a new repository it reports zero records.

Data download and experiment commands are added in later steps. Until they exist, this README does not describe them.

## Security

- Data files, environment files, model files and build output are git-ignored.
- Tickers and file paths are validated against allowlists before any file is opened.
- Only `yaml.safe_load` is used. There is no `pickle`, `eval` or `exec` in the codebase.
- Tests fail if a broker or order-execution library is imported or declared.
- Cached data is verified against a SHA-256 manifest before use.
- The experiment log is append-only and hash-chained.
- `bandit`, `pip-audit` and `gitleaks` are run in continuous integration.

These controls protect the integrity of the research. They do not make any result correct, and they do not protect a compromised machine.

## Repository layout

```
config/          universe, cost configuration (with sources), experiment settings
src/quantedge/   data, features, labels, validation, models, backtest, metrics, experiments
tests/           leakage, label, backtester, split, log and guardrail tests
docs/            pre-registration, design, data notes, limitations, benchmarks, experiment notes
experiments/     append-only log and anchor (committed on purpose)
data/            downloaded data (git-ignored, never committed)
```

## Documentation

- [docs/PREREGISTRATION.md](docs/PREREGISTRATION.md): the question, periods, decision rule and trial budget, committed before any real experiment
- [docs/DESIGN.md](docs/DESIGN.md): design decisions and their reasons
- [docs/DATA_NOTES.md](docs/DATA_NOTES.md): every data-quality decision
- [docs/LIMITATIONS.md](docs/LIMITATIONS.md): what this does not establish
- [docs/BENCHMARKS.md](docs/BENCHMARKS.md): measured numbers, each with its command and date
- [docs/experiments/](docs/experiments/): one note per run, including failures

## Data use

Market data comes from Yahoo Finance through the unofficial `yfinance` library. Yahoo's terms apply to that data. This repository does not redistribute price data. Each user downloads data for their own research.

## Licence

MIT. See [LICENSE](LICENSE).
