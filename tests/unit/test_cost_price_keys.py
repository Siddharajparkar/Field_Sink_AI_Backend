"""The token price keys are in the config registry, so the cost meter and the daily spending limit can work."""
from decimal import Decimal

from app.core.config_service.registry_file import load_registry
from app.modules.agents.tracing import PRICE_KEYS, TokenCostMeter


class Prices:
    def __init__(self, input_rate, output_rate):
        self.values = dict(zip(PRICE_KEYS, (input_rate, output_rate), strict=True))

    def get(self, key):
        return self.values[key]


def test_price_keys_are_in_the_registry():
    registry = load_registry("config/registry.yaml")
    for key in PRICE_KEYS:
        assert key in registry
        assert registry[key].type == "number"
        assert registry[key].default is None


def test_cost_is_tokens_times_price_per_1k():
    cost = TokenCostMeter(Prices("0.035", "0.14")).cost(2000, 500)
    assert cost == Decimal("0.140")
