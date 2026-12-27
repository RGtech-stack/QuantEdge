# QuantEdge Design

## Data window
Development is 2016-01-01 through 2021-12-31. Holdout is 2022-01-01 through 2025-12-31.

## Universe
Universe selection is fixed using the research plan and must not be changed after holdout inspection.

## Timing
Weights decided at the close of day t earn the close-to-close return from day t to t+1.

## Costs
Costs and slippage are applied by the shared backtest engine. No result is valid until official rates are supplied and verified.

## Validation
Walk-forward validation uses only earlier training samples, with label purging and embargo protection.
