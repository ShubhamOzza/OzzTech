class Holding:
    def __init__(self, asset, quantity, average_cost, current_price):
        self.asset = asset
        self.quantity = quantity
        self.average_cost = average_cost
        self.current_price = current_price

    @property
    def market_value(self):
        if self.current_price is None:
            return None
        return self.quantity * self.current_price

    @property
    def unrealized_gain(self):
        if self.current_price is None:
            return None
        return (self.current_price - self.average_cost) * self.quantity

    def to_dict(self):
        return {
            "ticker": self.asset.ticker,
            "quantity": str(self.quantity),
            "average_cost": str(self.average_cost),
            "current_price": None if self.current_price is None else str(self.current_price),
            "market_value": None if self.market_value is None else f"{self.market_value:.2f}",
            "unrealized_gain": (
                None if self.unrealized_gain is None else f"{self.unrealized_gain:.2f}"
            ),
        }
