import pandas as pd

def prepare_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Engineer features from raw OHLCV + indicator data.
    All features must be stationary and scale-invariant.
    """
    features = pd.DataFrame(index=df.index)

    # Price-relative features (already scale-invariant)
    features['returns_1d'] = df['close'].pct_change(1)
    features['returns_5d'] = df['close'].pct_change(5)
    features['hl_ratio']   = (df['high'] - df['low']) / df['close']
    features['co_ratio']   = (df['close'] - df['open']) / df['open']

    # Normalized indicator features (assumes indicators are joined)
    if 'rsi_14' in df:
        features['rsi_norm']    = df['rsi_14'] / 100.0          # already 0-100
    if 'bb_lower' in df and 'bb_upper' in df:
        features['bb_position'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'])
    if 'macd' in df:
        features['macd_norm']   = df['macd'] / df['close']       # price-relative

    # Volume features
    features['vol_ratio']   = df['volume'] / df['volume'].rolling(20).mean()

    # Lag features (give the model sequence context)
    for lag in [1, 2, 3, 5, 10]:
        features[f'ret_lag_{lag}'] = features['returns_1d'].shift(lag)

    return features.dropna()
