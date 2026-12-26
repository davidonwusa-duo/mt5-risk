"""mt5-risk: small, dependency-free risk-management helpers for MT5 traders."""

from .calculator import (
    PositionSize,
    RiskConfig,
    kill_switch_triggered,
    position_size,
    risk_reward_levels,
)

__all__ = [
    "PositionSize",
    "RiskConfig",
    "kill_switch_triggered",
    "position_size",
    "risk_reward_levels",
]

__version__ = "0.1.0"
