"""Position sizing, risk:reward levels, and a drawdown kill switch.

This module is deliberately broker-agnostic: it does the arithmetic that
MetaTrader 5 (MT5) traders usually do by hand before placing an order, and
leaves order execution to your own EA or script. It contains no trading
strategy and makes no profit claims.

Conventions
-----------
* ``risk_percent`` is the share of account balance you are willing to lose
  if the stop loss is hit. 0.5-1.0% per trade is a common conservative range.
* ``tick_value`` is the money value of one tick (``SYMBOL_TRADE_TICK_VALUE``
  in MT5) for a 1.0-lot position, and ``tick_size`` is
  ``SYMBOL_TRADE_TICK_SIZE``. With those two numbers the same maths works for
  forex, metals (e.g. XAUUSD), indices, and synthetic symbols.
* A 1:3 risk:reward target means the take-profit distance is three times the
  stop-loss distance.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class RiskConfig:
    """Account-level risk limits.

    Attributes:
        risk_percent: Percent of balance risked per trade (default 0.5).
        reward_ratio: Take-profit distance as a multiple of stop distance
            (default 3.0, i.e. 1:3 risk:reward).
        max_drawdown_percent: Kill-switch threshold. Trading should stop
            when equity falls this far below its peak (default 10.0).
    """

    risk_percent: float = 0.5
    reward_ratio: float = 3.0
    max_drawdown_percent: float = 10.0

    def __post_init__(self) -> None:
        if not 0 < self.risk_percent <= 100:
            raise ValueError("risk_percent must be in (0, 100]")
        if self.reward_ratio <= 0:
            raise ValueError("reward_ratio must be positive")
        if not 0 < self.max_drawdown_percent <= 100:
            raise ValueError("max_drawdown_percent must be in (0, 100]")


@dataclass(frozen=True)
class PositionSize:
    """Result of a position-size calculation."""

    lots: float
    risk_amount: float  # money at risk if the stop is hit, at `lots`
    stop_distance: float  # entry-to-stop distance in price units


def _round_down_to_step(value: float, step: float) -> float:
    """Round ``value`` down to a whole multiple of ``step``.

    Rounding down (never up) keeps the actual risk at or below the amount
    you asked for.
    """
    if step <= 0:
        raise ValueError("step must be positive")
    return math.floor(value / step + 1e-9) * step


def position_size(
    balance: float,
    entry_price: float,
    stop_price: float,
    tick_value: float,
    tick_size: float,
    config: RiskConfig = RiskConfig(),
    min_lot: float = 0.01,
    max_lot: float = 100.0,
    lot_step: float = 0.01,
) -> PositionSize:
    """Calculate lot size so a stop-out loses about ``config.risk_percent``.

    Args:
        balance: Account balance (or equity) in account currency.
        entry_price: Planned entry price.
        stop_price: Planned stop-loss price.
        tick_value: Money value of one tick for a 1.0-lot position
            (MT5 ``SYMBOL_TRADE_TICK_VALUE``).
        tick_size: Size of one tick in price units
            (MT5 ``SYMBOL_TRADE_TICK_SIZE``).
        config: Risk limits; defaults to 0.5% risk.
        min_lot: Broker minimum volume (MT5 ``SYMBOL_VOLUME_MIN``).
        max_lot: Broker maximum volume (MT5 ``SYMBOL_VOLUME_MAX``).
        lot_step: Broker volume step (MT5 ``SYMBOL_VOLUME_STEP``).

    Returns:
        A :class:`PositionSize`. ``lots`` is 0.0 when even ``min_lot`` would
        risk more than the configured amount -- the correct answer then is
        "skip this trade", not "trade the minimum anyway".

    Raises:
        ValueError: On non-positive inputs or entry equal to stop.
    """
    if balance <= 0:
        raise ValueError("balance must be positive")
    if tick_value <= 0 or tick_size <= 0:
        raise ValueError("tick_value and tick_size must be positive")
    if min_lot <= 0 or max_lot < min_lot or lot_step <= 0:
        raise ValueError("invalid lot constraints")

    stop_distance = abs(entry_price - stop_price)
    if stop_distance == 0:
        raise ValueError("entry_price and stop_price must differ")

    risk_budget = balance * config.risk_percent / 100.0
    # Money lost per 1.0 lot if price moves stop_distance against you.
    loss_per_lot = (stop_distance / tick_size) * tick_value
    raw_lots = risk_budget / loss_per_lot

    lots = _round_down_to_step(raw_lots, lot_step)
    lots = min(lots, _round_down_to_step(max_lot, lot_step))
    if lots < min_lot:
        return PositionSize(lots=0.0, risk_amount=0.0, stop_distance=stop_distance)

    # Avoid float dust like 0.30000000000000004 in the reported volume.
    lots = round(lots, 8)
    return PositionSize(
        lots=lots,
        risk_amount=round(lots * loss_per_lot, 2),
        stop_distance=stop_distance,
    )


def risk_reward_levels(
    entry_price: float,
    stop_price: float,
    config: RiskConfig = RiskConfig(),
) -> float:
    """Return the take-profit price for the configured risk:reward ratio.

    Direction is inferred from the stop: a stop below entry means a long
    trade (target above entry); a stop above entry means a short.
    """
    stop_distance = abs(entry_price - stop_price)
    if stop_distance == 0:
        raise ValueError("entry_price and stop_price must differ")
    target_distance = stop_distance * config.reward_ratio
    if stop_price < entry_price:  # long
        return entry_price + target_distance
    return entry_price - target_distance


def kill_switch_triggered(
    peak_equity: float,
    current_equity: float,
    config: RiskConfig = RiskConfig(),
) -> bool:
    """Return True when drawdown from peak reaches the kill-switch limit.

    Typical use in an EA: track the highest equity seen; once this returns
    True, close open positions and refuse new entries until a human reviews
    what went wrong. The default limit is a 10% drawdown.
    """
    if peak_equity <= 0:
        raise ValueError("peak_equity must be positive")
    if current_equity < 0:
        raise ValueError("current_equity cannot be negative")
    drawdown_percent = (peak_equity - current_equity) / peak_equity * 100.0
    return drawdown_percent >= config.max_drawdown_percent
