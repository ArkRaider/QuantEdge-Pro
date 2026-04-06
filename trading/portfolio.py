import sqlite3
from dataclasses import dataclass
from datetime import datetime

@dataclass
class Position:
    symbol: str
    quantity: float
    avg_entry_price: float
    current_price: float

    @property
    def unrealized_pnl(self) -> float:
        return (self.current_price - self.avg_entry_price) * self.quantity

    @property
    def unrealized_pnl_pct(self) -> float:
        return (self.current_price / self.avg_entry_price - 1.0) * 100

class PaperPortfolio:
    def __init__(self, initial_cash: float = 100_000.0, db_path: str = "quantedge.db"):
        self.cash = initial_cash
        self.positions: dict[str, Position] = {}
        self.db_path = db_path

    def execute_buy(self, symbol: str, price: float, quantity: float,
                    reason: str = "") -> bool:
        cost = price * quantity * 1.001      # 0.1% commission
        if cost > self.cash:
            return False
        self.cash -= cost
        if symbol in self.positions:
            pos = self.positions[symbol]
            total_qty = pos.quantity + quantity
            pos.avg_entry_price = (
                pos.avg_entry_price * pos.quantity + price * quantity
            ) / total_qty
            pos.quantity = total_qty
        else:
            self.positions[symbol] = Position(symbol, quantity, price, price)
        self._log_trade("BUY", symbol, price, quantity, reason)
        return True

    def execute_sell(self, symbol: str, price: float, quantity: float,
                     reason: str = "") -> bool:
        if symbol not in self.positions:
            return False
        pos = self.positions[symbol]
        proceeds = price * quantity * 0.999  # 0.1% commission
        realized_pnl = (price - pos.avg_entry_price) * quantity
        self.cash += proceeds
        if quantity >= pos.quantity:
            del self.positions[symbol]
        else:
            pos.quantity -= quantity
        self._log_trade("SELL", symbol, price, quantity, reason, realized_pnl)
        return True

    @property
    def total_value(self) -> float:
        return self.cash + sum(
            p.current_price * p.quantity for p in self.positions.values()
        )

    def _log_trade(self, action, symbol, price, qty, reason, pnl=None):
        conn = sqlite3.connect(self.db_path)
        conn.execute(
            "INSERT INTO trade_journal (timestamp,action,symbol,price,quantity,reason,realized_pnl) VALUES (?,?,?,?,?,?,?)",
            (int(datetime.utcnow().timestamp()), action, symbol, price, qty, reason, pnl)
        )
        conn.commit()
        conn.close()
