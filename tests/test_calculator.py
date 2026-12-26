"""Tests for mt5_risk.calculator. Run with: python -m pytest (or unittest)."""

import unittest

from mt5_risk import (
    RiskConfig,
    kill_switch_triggered,
    position_size,
    risk_reward_levels,
)

# XAUUSD-like symbol: tick size 0.01, tick value $1.00 per 1.0 lot
# (100 oz contract), so a $1.00 price move = $100 per lot.
GOLD = dict(tick_value=1.0, tick_size=0.01)


class TestPositionSize(unittest.TestCase):
    def test_half_percent_risk(self):
        # $10,000 balance, 0.5% risk = $50 budget.
        # $5 stop distance on gold = $500 loss per lot -> 0.10 lots.
        result = position_size(10_000, 2_650.0, 2_645.0, **GOLD)
        self.assertEqual(result.lots, 0.10)
        self.assertEqual(result.risk_amount, 50.0)

    def test_one_percent_risk(self):
        config = RiskConfig(risk_percent=1.0)
        result = position_size(10_000, 2_650.0, 2_645.0, config=config, **GOLD)
        self.assertEqual(result.lots, 0.20)
        self.assertEqual(result.risk_amount, 100.0)

    def test_short_trade_same_size(self):
        result = position_size(10_000, 2_645.0, 2_650.0, **GOLD)
        self.assertEqual(result.lots, 0.10)

    def test_rounds_down_never_up(self):
        # $50 budget, $3 stop = $300/lot -> raw 0.1666 lots -> 0.16, not 0.17.
        result = position_size(10_000, 2_650.0, 2_647.0, **GOLD)
        self.assertEqual(result.lots, 0.16)
        self.assertLessEqual(result.risk_amount, 50.0)

    def test_skips_trade_when_min_lot_risks_too_much(self):
        # $100 balance, 0.5% = $0.50 budget; min lot 0.01 with a $5 stop
        # risks $5. Correct answer: no trade.
        result = position_size(100, 2_650.0, 2_645.0, **GOLD)
        self.assertEqual(result.lots, 0.0)
        self.assertEqual(result.risk_amount, 0.0)

    def test_respects_max_lot(self):
        result = position_size(10_000_000, 2_650.0, 2_649.0, max_lot=5.0, **GOLD)
        self.assertEqual(result.lots, 5.0)

    def test_forex_pair(self):
        # EURUSD-like: tick size 0.00001, tick value $1 per lot.
        # 50-pip stop (0.0050) = $500 per lot; $50 budget -> 0.10 lots.
        result = position_size(
            10_000, 1.1000, 1.0950, tick_value=1.0, tick_size=0.00001
        )
        self.assertEqual(result.lots, 0.10)

    def test_invalid_inputs_raise(self):
        with self.assertRaises(ValueError):
            position_size(0, 2_650.0, 2_645.0, **GOLD)
        with self.assertRaises(ValueError):
            position_size(10_000, 2_650.0, 2_650.0, **GOLD)
        with self.assertRaises(ValueError):
            position_size(10_000, 2_650.0, 2_645.0, tick_value=0, tick_size=0.01)


class TestRiskRewardLevels(unittest.TestCase):
    def test_long_1_to_3(self):
        # Entry 2650, stop 2645 (risk 5) -> target 2665 (reward 15).
        self.assertEqual(risk_reward_levels(2_650.0, 2_645.0), 2_665.0)

    def test_short_1_to_3(self):
        self.assertEqual(risk_reward_levels(2_645.0, 2_650.0), 2_630.0)

    def test_custom_ratio(self):
        config = RiskConfig(reward_ratio=2.0)
        self.assertEqual(risk_reward_levels(100.0, 95.0, config), 110.0)


class TestKillSwitch(unittest.TestCase):
    def test_triggers_at_10_percent_drawdown(self):
        self.assertTrue(kill_switch_triggered(10_000, 9_000))

    def test_not_triggered_above_limit(self):
        self.assertFalse(kill_switch_triggered(10_000, 9_001))

    def test_not_triggered_at_peak(self):
        self.assertFalse(kill_switch_triggered(10_000, 10_000))

    def test_custom_limit(self):
        config = RiskConfig(max_drawdown_percent=5.0)
        self.assertTrue(kill_switch_triggered(10_000, 9_500, config))
        self.assertFalse(kill_switch_triggered(10_000, 9_600, config))


class TestRiskConfig(unittest.TestCase):
    def test_defaults(self):
        config = RiskConfig()
        self.assertEqual(config.risk_percent, 0.5)
        self.assertEqual(config.reward_ratio, 3.0)
        self.assertEqual(config.max_drawdown_percent, 10.0)

    def test_invalid_config_raises(self):
        with self.assertRaises(ValueError):
            RiskConfig(risk_percent=0)
        with self.assertRaises(ValueError):
            RiskConfig(reward_ratio=-1)
        with self.assertRaises(ValueError):
            RiskConfig(max_drawdown_percent=101)


if __name__ == "__main__":
    unittest.main()
