-- OHLCV candles (the raw price data)
CREATE TABLE IF NOT EXISTS candles (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol      TEXT NOT NULL,
    interval    TEXT NOT NULL,        -- '1d', '1h', '5m'
    timestamp   INTEGER NOT NULL,     -- Unix epoch (UTC)
    open        REAL NOT NULL,
    high        REAL NOT NULL,
    low         REAL NOT NULL,
    close       REAL NOT NULL,
    volume      REAL NOT NULL,
    UNIQUE(symbol, interval, timestamp)
);

-- Computed indicators (written by C++ engine, read by Python ML)
CREATE TABLE IF NOT EXISTS indicators (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol      TEXT NOT NULL,
    interval    TEXT NOT NULL,
    timestamp   INTEGER NOT NULL,
    ema_20      REAL,
    ema_50      REAL,
    ema_200     REAL,
    rsi_14      REAL,
    macd        REAL,
    macd_signal REAL,
    macd_hist   REAL,
    bb_upper    REAL,
    bb_mid      REAL,
    bb_lower    REAL,
    atr_14      REAL,
    vwap        REAL,
    obv         REAL,
    UNIQUE(symbol, interval, timestamp)
);

-- Signal log (written by C++ signal generator)
CREATE TABLE IF NOT EXISTS signals (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol      TEXT NOT NULL,
    timestamp   INTEGER NOT NULL,
    signal      TEXT NOT NULL,      -- 'BUY', 'SELL', 'HOLD'
    strategy    TEXT NOT NULL,      -- 'ema_crossover', 'rsi_threshold', etc.
    confidence  REAL,               -- 0.0-1.0 from ML layer
    reason      TEXT                -- human-readable explanation
);

-- Paper trade journal
CREATE TABLE IF NOT EXISTS trade_journal (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp    INTEGER NOT NULL,
    action       TEXT NOT NULL,     -- 'BUY', 'SELL'
    symbol       TEXT NOT NULL,
    price        REAL NOT NULL,
    quantity     REAL NOT NULL,
    reason       TEXT,
    realized_pnl REAL              -- null for open trades
);
