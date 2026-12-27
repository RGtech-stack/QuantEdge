# QuantEdge Pre-registration

## Question
After realistic costs and out of sample, do any signals beat buy-and-hold on NIFTY 50 constituents?

## Data period
- Development: 2016-01-01 through 2021-12-31
- Holdout: 2022-01-01 through 2025-12-31

The holdout must be read once, after the strategy decision is frozen.

## Hypotheses
- A 12-1 momentum top-5 strategy will be evaluated against equal-weight and NIFTY 50 buy-and-hold.
- Linear probability ranking will be evaluated only inside leakage-safe walk-forward folds.

## Decision rule
A strategy beats a benchmark in development only if its net-of-cost Sharpe exceeds the benchmark and the bootstrap 95% lower bound of the Sharpe difference is above zero. Holdout results are reported regardless of outcome.

## Trial budget
- Linear model: at most 12 configurations
- LightGBM: at most 8 configurations, after the linear pipeline passes
- Benchmark and reporting runs do not change model selection

## Explicit assumptions and universe rule
- **Slippage:** 5 bps is a pre-registered assumption, not a measured cost. It is reported through 0x, 1x and 2x cost scenarios.
- **Cost scenarios:** 0x, 1x and 2x belong to the same trial and do not increase the trial count.
- **Universe:** **TBD.** The selection date and membership source must be fixed before the first 2016 experiment. Historical or selection-date membership evidence must be saved in `docs/evidence/`.
- **Benchmark basis:** **TBD.** The official NIFTY 50 Total Return Index will be preferred if available; otherwise all results will use a price basis and state that dividends are excluded.
- **Broker:** **TBD.** Brokerage and per-sell DP fees will not be filled until the broker schedule is opened and recorded.
- **IPFT:** **TBD pending official circular.** Do not enter a value until the ₹10 versus ₹0.01 per crore conflict is resolved.
- **STT purchase:** **TBD pending the official equity delivery purchase row.**
- **Stamp-duty state:** **TBD.** The account state and official notification must be recorded before a rate is used.
- **SEBI fee:** **TBD pending official confirmation.**
- **GST:** **TBD pending an official GST source.**
- **Exchange transaction charges:** **TBD pending the applicable NSE circular and revision date.**
