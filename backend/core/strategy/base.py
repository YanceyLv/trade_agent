from abc import ABC, abstractmethod


class BaseStrategy(ABC):
    name = "base"
    display_name = "Base Strategy"
    description = "Base strategy contract."

    @classmethod
    def metadata(cls):
        return {
            "name": cls.name,
            "display_name": cls.display_name,
            "description": cls.description,
        }

    @abstractmethod
    def run(self, exchange, symbol, timeframe, limit, options=None):
        raise NotImplementedError
