"""Basic usage: size a gold trade, get its 1:3 target, check the kill switch.

Run from the repo root:  python examples/basic_usage.py
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from mt5_risk import (
    RiskConfig,
    kill_switch_triggered,
    position_size,
    risk_reward_levels,
)

config = RiskConfig(risk_percent=0.5, reward_ratio=3.0, max_drawdown_percent=10.0)

balance = 10_000.0
entry = 2_650.0
stop = 2_645.0

# In MT5 these come from SymbolInfoDouble():
#   tick_value = SYMBOL_TRADE_TICK_VALUE, tick_size = SYMBOL_TRADE_TICK_SIZE
size = position_size(balance, entry, stop, tick_value=1.0, tick_size=0.01, config=config)
target = risk_reward_levels(entry, stop, config)

if size.lots == 0:
    print("Skip this trade: even the minimum lot risks more than 0.5%.")
else:
    print(f"Balance ${balance:,.2f}, risking {config.risk_percent}% per trade")
    print(f"Entry {entry}, stop {stop}, target (1:3) {target}")
    print(f"Position size: {size.lots} lots (risks ${size.risk_amount:.2f} if stopped)")

peak_equity, current_equity = 10_500.0, 9_400.0
print(
    "Kill switch (10% drawdown from peak):",
    "TRIGGERED - stop trading" if kill_switch_triggered(peak_equity, current_equity, config) else "ok",
)
