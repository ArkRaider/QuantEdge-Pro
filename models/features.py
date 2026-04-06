import pandas as pd

def generate_labels(close: pd.Series, forward_days: int = 5,
                    threshold: float = 0.02) -> pd.Series:
    """
    Label each bar by what the price does over the next N days:
      BUY  (0): price rises more than threshold%
      SELL (1): price falls more than threshold%
      HOLD (2): price moves less than threshold%
    """
    future_return = close.shift(-forward_days) / close - 1.0
    labels = pd.Series(2, index=close.index)          # default HOLD
    labels[future_return >  threshold] = 0             # BUY
    labels[future_return < -threshold] = 1             # SELL
    return labels
