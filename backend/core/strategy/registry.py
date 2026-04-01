from backend.core.strategy.ema_rsi_atr import EmaRsiAtrStrategy


STRATEGY_REGISTRY = {
    EmaRsiAtrStrategy.name: EmaRsiAtrStrategy,
}


def get_strategy(name):
    strategy_cls = STRATEGY_REGISTRY.get(name)

    if strategy_cls is None:
        available = ", ".join(sorted(STRATEGY_REGISTRY))
        raise ValueError(f"Unknown strategy: {name}. Available: {available}")

    return strategy_cls()


def list_strategies():
    return [
        strategy_cls.metadata()
        for strategy_cls in STRATEGY_REGISTRY.values()
    ]
