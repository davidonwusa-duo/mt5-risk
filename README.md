# mt5-risk

Small, dependency-free Python helpers for the risk-management maths MetaTrader 5
(MT5) traders usually do by hand before placing an order:

- **Position sizing** — lot size so a stop-out loses a fixed share of your
  balance (0.5–1% per trade is a common conservative range).
- **1:3 risk:reward levels** — take-profit price three times the stop distance.
- **10% drawdown kill switch** — a hard stop when equity falls too far from
  its peak, so a bad run can't quietly empty the account.

This is arithmetic, not a trading strategy. It makes no profit claims and
contains no entry signals. Order execution stays in your own EA or script.

## Why

Most blown accounts don't die from bad entries; they die from oversized
positions and from continuing to trade through a deep drawdown. These three
calculations are boring, easy to get wrong under pressure, and worth having as
tested code you can reuse in every bot or manual trade plan.

Two details that matter:

- Lot size is always **rounded down** to the broker's volume step, so actual
  risk never exceeds the amount you asked for.
- If even the broker's minimum lot would risk more than your limit, the
  calculator returns `0.0` lots — the correct answer is "skip this trade",
  not "trade the minimum anyway".

## Install

No dependencies. Python 3.10+.

```bash
git clone https://github.com/davidonwusa-duo/mt5-risk.git
cd mt5-risk
```

## Usage

```python
from mt5_risk import RiskConfig, position_size, risk_reward_levels, kill_switch_triggered

config = RiskConfig(risk_percent=0.5, reward_ratio=3.0, max_drawdown_percent=10.0)

# XAUUSD example. In MT5, tick_value/tick_size come from SymbolInfoDouble():
# SYMBOL_TRADE_TICK_VALUE and SYMBOL_TRADE_TICK_SIZE.
size = position_size(
    balance=10_000, entry_price=2650.0, stop_price=2645.0,
    tick_value=1.0, tick_size=0.01, config=config,
)
print(size.lots)         # 0.1
print(size.risk_amount)  # 50.0  (0.5% of $10,000)

print(risk_reward_levels(2650.0, 2645.0, config))  # 2665.0  (1:3 target)

print(kill_switch_triggered(peak_equity=10_500, current_equity=9_400, config=config))
# True -- drawdown from peak has passed 10%; stop trading and review.
```

Because sizing is expressed through tick value/size, the same code works for
forex pairs, metals, indices, and synthetic symbols — anything MT5 quotes.

See [`examples/basic_usage.py`](examples/basic_usage.py) for a runnable demo.

## Tests

```bash
python -m unittest discover -s tests -v
# or, if you have pytest:
python -m pytest
```

## Roadmap

- [ ] MQL5 port of the same three functions for use inside EAs
- [ ] Margin check helper (free-margin guard before entry)
- [ ] Daily loss limit alongside the peak-drawdown kill switch

Issues and pull requests welcome — especially broker-specific tick-value
quirks you've run into.

## Disclaimer

Educational tool only, not financial advice. Trading leveraged products can
lose more than you deposit. Test on a demo account first.

## Licence

MIT — see [LICENSE](LICENSE).
