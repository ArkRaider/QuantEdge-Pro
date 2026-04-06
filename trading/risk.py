from trading.portfolio import PaperPortfolio, Position

class RiskManager:
    def __init__(self, portfolio: PaperPortfolio, config: dict):
        self.portfolio = portfolio
        self.max_position_pct = config.get('max_position_pct', 0.10)  # 10% per stock
        self.stop_loss_pct    = config.get('stop_loss_pct', 0.05)      # 5% hard stop
        self.max_daily_loss   = config.get('max_daily_loss', 0.02)     # 2% daily circuit breaker

    def position_size(self, symbol: str, price: float) -> float:
        """Never allocate more than max_position_pct of total portfolio to one stock."""
        max_value = self.portfolio.total_value * self.max_position_pct
        return max_value / price

    def should_stop_loss(self, position: Position) -> bool:
        return position.unrealized_pnl_pct < -(self.stop_loss_pct * 100)

    def check_daily_circuit_breaker(self, daily_pnl: float) -> bool:
        """Return True if trading should be halted for the day."""
        daily_loss_pct = abs(daily_pnl) / self.portfolio.total_value
        return daily_pnl < 0 and daily_loss_pct > self.max_daily_loss
