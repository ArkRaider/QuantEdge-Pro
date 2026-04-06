# QuantEdge — Local Algorithmic Trading Analysis System

> A fully local, offline-capable stock analysis and paper trading platform. No cloud. No subscriptions. A C++ analytics engine for speed, a Python ML brain for prediction, and a Plotly Dash dashboard to watch it all run.

---

## Table of Contents

- [What This Project Does](#what-this-project-does)
- [Architecture Overview](#architecture-overview)
- [Tech Stack](#tech-stack)
- [Phase 1 — Data Ingestion & Storage](#phase-1--data-ingestion--storage)
- [Phase 2 — C++ Analytics Engine](#phase-2--c-analytics-engine)
- [Phase 3 — Python ML Brain](#phase-3--python-ml-brain)
- [Phase 4 — Backtesting Engine](#phase-4--backtesting-engine)
- [Phase 5 — Paper Trading Mode](#phase-5--paper-trading-mode)
- [Phase 6 — Dashboard](#phase-6--dashboard)
- [Implementation Roadmap](#implementation-roadmap)
- [Project Structure](#project-structure)
- [Setup & Installation](#setup--installation)
- [Known Limitations](#known-limitations)

---

## What This Project Does

QuantEdge is a personal, local-first algorithmic trading research platform. It:

1. **Fetches** historical and real-time market data from free/cheap APIs and stores it in SQLite
2. **Calculates** technical indicators (RSI, EMA, MACD, Bollinger Bands, VWAP, ATR) using a fast C++ engine
3. **Generates** buy/sell/hold signals from those indicators using rule-based logic in C++
4. **Predicts** future price direction using ML models (LSTM, XGBoost) trained in Python
5. **Backtests** strategies against years of historical data in milliseconds
6. **Simulates** paper trading with fake money to evaluate strategies in real-time without risk
7. **Visualizes** everything — candlestick charts, indicator overlays, P&L curves, performance metrics — in a Plotly Dash web dashboard running on `localhost`

**No real money is involved.** This is a research and learning tool.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                     DATA INGESTION LAYER (Python)                    │
│                                                                      │
│   yfinance (historical)  ──┐                                        │
│   Polygon.io (real-time)  ─┼──►  Normalizer  ──►  SQLite DB         │
│   Alpha Vantage (forex)  ──┘                                        │
└──────────────────────────────────┬──────────────────────────────────┘
                                   │ raw OHLCV + normalized features
┌──────────────────────────────────▼──────────────────────────────────┐
│              C++ ANALYTICS ENGINE (exposed via pybind11)             │
│                                                                      │
│   Indicator Engine  ──►  Signal Generator  ──►  Backtester          │
│   (EMA, RSI, MACD,        (crossover rules,      (vectorized,       │
│    Bollinger, ATR,          threshold logic,       Sharpe ratio,     │
│    VWAP, OBV)              BUY/SELL/HOLD)          drawdown)         │
└──────────────────────────────────┬──────────────────────────────────┘
                                   │ indicator arrays + signals
┌──────────────────────────────────▼──────────────────────────────────┐
│                    PYTHON ML BRAIN                                   │
│                                                                      │
│   Feature Engineering  ──►  LSTM / XGBoost  ──►  Ensemble voter     │
│   (lag features, rolling      (walk-forward          (weighted       │
│    stats, regime labels)       cross-validation)      consensus)     │
└──────────────────────────────────┬──────────────────────────────────┘
                                   │ probability scores
┌──────────────────────────────────▼──────────────────────────────────┐
│               PAPER TRADING ENGINE + DASHBOARD (Dash)               │
│                                                                      │
│   Portfolio Tracker  ──►  Trade Journal  ──►  Performance Metrics    │
│   (fake cash, P&L,         (every order          (Sharpe, max       │
│    open positions)          logged to SQLite)      drawdown, win %)  │
│                                                                      │
│                    Plotly Dash on localhost:8050                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Tech Stack

| Layer | Technology | Why |
|-------|------------|-----|
| Historical data | `yfinance` | Free, no API key, 20+ years of data |
| Real-time data | `Polygon.io` WebSocket | Fastest free-tier US stock feed |
| Forex / crypto | `Alpha Vantage` | Free tier, solid coverage |
| Local database | `SQLite` via `sqlite3` / `SQLAlchemy` | Zero-setup, runs anywhere |
| C++ indicators | `TA-Lib` C library + custom code | Purpose-built for technical indicators |
| Python/C++ bridge | `pybind11` | Clean, modern, well-maintained |
| ML models | `PyTorch` (LSTM) + `XGBoost` | Best-in-class for each task |
| Feature engineering | `pandas` + `pandas-ta` | Fast, expressive |
| Backtesting | Custom C++ (vectorized) | Simulates years of data in <100ms |
| Dashboard | `Plotly Dash` | Python-native, interactive, runs on localhost |
| Charts | `Plotly` (candlestick + overlays) | Native OHLCV support |
| Scheduler | `APScheduler` | Periodic data fetching without a separate process |

### Why TA-Lib instead of QuantLib

QuantLib is the gold standard for pricing complex derivatives (options, bonds, swaps) — it is not the right tool here. TA-Lib is specifically designed for technical analysis indicators (RSI, MACD, Bollinger Bands, etc.), has a clean C API, compiles quickly, and has first-class Python bindings. Use TA-Lib for indicators and reserve QuantLib for if you later add options pricing.

### Why native C++ over pandas for indicators

`pandas` is fast for prototyping but its `.rolling().apply()` chains have Python function call overhead per row — this adds up across thousands of rows and multiple indicators. A vectorized C++ implementation with direct array operations runs 50–200x faster, which matters when you're backtesting across 10 stocks × 5 years × multiple parameter combinations.

---

## Phase 1 — Data Ingestion & Storage

### 1.1 Data Sources

```python
# requirements.txt (data layer)
yfinance>=0.2.40
polygon-api-client>=1.13.0
alpha_vantage>=2.3.1
requests>=2.31.0
websockets>=12.0
SQLAlchemy>=2.0.0
pandas>=2.2.0
APScheduler>=3.10.0
```

**yfinance** — historical OHLCV data (Open, High, Low, Close, Volume). Free, no API key. Best for initial data loads and strategy research.

```python
import yfinance as yf

ticker = yf.Ticker("NVDA")
df = ticker.history(period="2y", interval="1d")
# Returns: Date, Open, High, Low, Close, Volume, Dividends, Stock Splits
```

**Polygon.io** — real-time US stock quotes via WebSocket. Free tier gives you delayed data; paid tier gives you sub-second live data.

```python
import websockets
import asyncio
import json

async def stream_quotes(symbols: list[str]):
    async with websockets.connect("wss://socket.polygon.io/stocks") as ws:
        await ws.send(json.dumps({"action": "auth", "params": POLYGON_API_KEY}))
        await ws.send(json.dumps({"action": "subscribe", "params": ",".join(symbols)}))
        async for message in ws:
            tick = json.loads(message)
            await process_tick(tick)
```

**Alpha Vantage** — forex pairs and crypto. Free tier is 25 API calls/day; sufficient for end-of-day research.

### 1.2 SQLite Schema

```sql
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
```

### 1.3 Data Normalization (Critical for ML)

Raw price data fed directly into an ML model will produce garbage — the model learns the price level rather than the price pattern. Normalize before training:

```python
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

    # Normalized indicator features
    features['rsi_norm']    = df['rsi_14'] / 100.0          # already 0-100
    features['bb_position'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'])
    features['macd_norm']   = df['macd'] / df['close']       # price-relative

    # Volume features
    features['vol_ratio']   = df['volume'] / df['volume'].rolling(20).mean()

    # Lag features (give the model sequence context)
    for lag in [1, 2, 3, 5, 10]:
        features[f'ret_lag_{lag}'] = features['returns_1d'].shift(lag)

    return features.dropna()
```

---

## Phase 2 — C++ Analytics Engine

### 2.1 Project Structure for the C++ Module

```
engine/
├── CMakeLists.txt
├── include/
│   ├── indicators.hpp
│   ├── signals.hpp
│   └── backtester.hpp
├── src/
│   ├── indicators.cpp
│   ├── signals.cpp
│   ├── backtester.cpp
│   └── bindings.cpp        # pybind11 bindings
└── tests/
    └── test_indicators.cpp
```

### 2.2 CMakeLists.txt

```cmake
cmake_minimum_required(VERSION 3.18)
project(quantedge_engine)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Optimization flags
add_compile_options(-O3 -march=native -ffast-math)

# pybind11 -- install via: pip install pybind11
find_package(pybind11 REQUIRED)

# TA-Lib -- install via system package or source build
find_library(TALIB_LIB ta_lib REQUIRED)
find_path(TALIB_INCLUDE ta-lib/ta_libc.h REQUIRED)

pybind11_add_module(quantedge_engine
    src/indicators.cpp
    src/signals.cpp
    src/backtester.cpp
    src/bindings.cpp
)

target_include_directories(quantedge_engine PRIVATE
    include/
    ${TALIB_INCLUDE}
)

target_link_libraries(quantedge_engine PRIVATE ${TALIB_LIB})
```

### 2.3 Indicator Engine

```cpp
// include/indicators.hpp
#pragma once
#include <vector>

struct OHLCVBar {
    double open, high, low, close, volume;
    long long timestamp;
};

struct IndicatorResult {
    std::vector<double> ema_20, ema_50, ema_200;
    std::vector<double> rsi_14;
    std::vector<double> macd, macd_signal, macd_hist;
    std::vector<double> bb_upper, bb_mid, bb_lower;
    std::vector<double> atr_14;
    std::vector<double> vwap;
    std::vector<double> obv;
};

IndicatorResult compute_indicators(const std::vector<OHLCVBar>& bars);
```

```cpp
// src/indicators.cpp
#include "indicators.hpp"
#include <ta-lib/ta_libc.h>

IndicatorResult compute_indicators(const std::vector<OHLCVBar>& bars) {
    int n = bars.size();
    std::vector<double> close(n), high(n), low(n), volume(n);

    for (int i = 0; i < n; ++i) {
        close[i]  = bars[i].close;
        high[i]   = bars[i].high;
        low[i]    = bars[i].low;
        volume[i] = bars[i].volume;
    }

    IndicatorResult result;
    result.ema_20.resize(n, 0.0);
    result.rsi_14.resize(n, 0.0);
    result.macd.resize(n, 0.0);
    result.macd_signal.resize(n, 0.0);
    result.macd_hist.resize(n, 0.0);
    result.bb_upper.resize(n, 0.0);
    result.bb_mid.resize(n, 0.0);
    result.bb_lower.resize(n, 0.0);
    result.atr_14.resize(n, 0.0);

    int out_begin, out_count;

    TA_EMA(0, n-1, close.data(), 20, &out_begin, &out_count,
           result.ema_20.data() + out_begin);
    TA_EMA(0, n-1, close.data(), 50, &out_begin, &out_count,
           result.ema_50.data() + out_begin);
    TA_EMA(0, n-1, close.data(), 200, &out_begin, &out_count,
           result.ema_200.data() + out_begin);
    TA_RSI(0, n-1, close.data(), 14, &out_begin, &out_count,
           result.rsi_14.data() + out_begin);
    TA_MACD(0, n-1, close.data(), 12, 26, 9, &out_begin, &out_count,
            result.macd.data() + out_begin,
            result.macd_signal.data() + out_begin,
            result.macd_hist.data() + out_begin);
    TA_BBANDS(0, n-1, close.data(), 20, 2, 2, TA_MAType_SMA,
              &out_begin, &out_count,
              result.bb_upper.data() + out_begin,
              result.bb_mid.data() + out_begin,
              result.bb_lower.data() + out_begin);
    TA_ATR(0, n-1, high.data(), low.data(), close.data(), 14,
           &out_begin, &out_count,
           result.atr_14.data() + out_begin);

    return result;
}
```

### 2.4 Signal Generator

```cpp
// src/signals.cpp
#include "signals.hpp"
#include <cmath>

// EMA crossover: short EMA crosses above long EMA = BUY, crosses below = SELL
std::vector<SignalBar> ema_crossover_strategy(
    const std::vector<double>& ema_fast,
    const std::vector<double>& ema_slow,
    const std::vector<long long>& timestamps
) {
    std::vector<SignalBar> signals;
    for (size_t i = 1; i < ema_fast.size(); ++i) {
        if (ema_fast[i] == 0.0 || ema_slow[i] == 0.0) continue;

        bool cross_up   = ema_fast[i] > ema_slow[i] && ema_fast[i-1] <= ema_slow[i-1];
        bool cross_down = ema_fast[i] < ema_slow[i] && ema_fast[i-1] >= ema_slow[i-1];

        if (cross_up) {
            signals.push_back({timestamps[i], Signal::BUY,
                "ema_crossover", 0.7, "EMA20 crossed above EMA50"});
        } else if (cross_down) {
            signals.push_back({timestamps[i], Signal::SELL,
                "ema_crossover", 0.7, "EMA20 crossed below EMA50"});
        }
    }
    return signals;
}

// RSI threshold: RSI < 30 = oversold BUY, RSI > 70 = overbought SELL
std::vector<SignalBar> rsi_threshold_strategy(
    const std::vector<double>& rsi,
    const std::vector<long long>& timestamps,
    double oversold,
    double overbought
) {
    std::vector<SignalBar> signals;
    for (size_t i = 0; i < rsi.size(); ++i) {
        if (rsi[i] <= 0) continue;
        if (rsi[i] < oversold) {
            double conf = (oversold - rsi[i]) / oversold;
            signals.push_back({timestamps[i], Signal::BUY,
                "rsi_threshold", conf,
                "RSI oversold at " + std::to_string((int)rsi[i])});
        } else if (rsi[i] > overbought) {
            double conf = (rsi[i] - overbought) / (100.0 - overbought);
            signals.push_back({timestamps[i], Signal::SELL,
                "rsi_threshold", conf,
                "RSI overbought at " + std::to_string((int)rsi[i])});
        }
    }
    return signals;
}
```

### 2.5 pybind11 Bindings

```cpp
// src/bindings.cpp
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "indicators.hpp"
#include "signals.hpp"
#include "backtester.hpp"

namespace py = pybind11;

PYBIND11_MODULE(quantedge_engine, m) {
    m.doc() = "QuantEdge C++ analytics engine";

    py::class_<OHLCVBar>(m, "OHLCVBar")
        .def(py::init<>())
        .def_readwrite("open",      &OHLCVBar::open)
        .def_readwrite("high",      &OHLCVBar::high)
        .def_readwrite("low",       &OHLCVBar::low)
        .def_readwrite("close",     &OHLCVBar::close)
        .def_readwrite("volume",    &OHLCVBar::volume)
        .def_readwrite("timestamp", &OHLCVBar::timestamp);

    py::class_<IndicatorResult>(m, "IndicatorResult")
        .def_readwrite("ema_20",      &IndicatorResult::ema_20)
        .def_readwrite("ema_50",      &IndicatorResult::ema_50)
        .def_readwrite("ema_200",     &IndicatorResult::ema_200)
        .def_readwrite("rsi_14",      &IndicatorResult::rsi_14)
        .def_readwrite("macd",        &IndicatorResult::macd)
        .def_readwrite("macd_signal", &IndicatorResult::macd_signal)
        .def_readwrite("bb_upper",    &IndicatorResult::bb_upper)
        .def_readwrite("bb_lower",    &IndicatorResult::bb_lower)
        .def_readwrite("atr_14",      &IndicatorResult::atr_14)
        .def_readwrite("vwap",        &IndicatorResult::vwap);

    m.def("compute_indicators",      &compute_indicators);
    m.def("ema_crossover_strategy",  &ema_crossover_strategy);
    m.def("rsi_threshold_strategy",  &rsi_threshold_strategy,
          py::arg("rsi"), py::arg("timestamps"),
          py::arg("oversold")=30.0, py::arg("overbought")=70.0);
    m.def("run_backtest",            &run_backtest);
}
```

**Calling from Python:**

```python
import quantedge_engine as qe
import pandas as pd

df = pd.read_sql("SELECT * FROM candles WHERE symbol='NVDA' ORDER BY timestamp", conn)

bars = []
for _, row in df.iterrows():
    b = qe.OHLCVBar()
    b.open, b.high, b.low, b.close = row.open, row.high, row.low, row.close
    b.volume = row.volume
    b.timestamp = int(row.timestamp)
    bars.append(b)

indicators = qe.compute_indicators(bars)
signals = qe.ema_crossover_strategy(
    indicators.ema_20, indicators.ema_50, [b.timestamp for b in bars]
)
print(f"Generated {len(signals)} signals")
```

---

## Phase 3 — Python ML Brain

### 3.1 The Data Leakage Problem (Critical)

> ⚠️ The most common mistake in trading ML projects. Using standard k-fold cross-validation on time-series data causes data leakage — the model is trained on "future" data relative to its test window, making results look far better than they are in reality.

Always use **walk-forward validation**:

```
Training window 1:  Jan 2020 - Dec 2021  |  Test: Jan 2022 - Mar 2022
Training window 2:  Jan 2020 - Mar 2022  |  Test: Apr 2022 - Jun 2022
Training window 3:  Jan 2020 - Jun 2022  |  Test: Jul 2022 - Sep 2022
...
```

Each test window only uses data that would have been available at that point in time.

### 3.2 LSTM Model (Time-Series Prediction)

```python
# models/lstm_model.py
import torch
import torch.nn as nn
import numpy as np

class LSTMPredictor(nn.Module):
    def __init__(self, input_size: int, hidden_size: int = 128,
                 num_layers: int = 2, dropout: float = 0.2):
        super().__init__()
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            dropout=dropout,
            batch_first=True
        )
        self.dropout = nn.Dropout(dropout)
        self.fc      = nn.Linear(hidden_size, 3)    # 3 classes: BUY, SELL, HOLD
        self.softmax = nn.Softmax(dim=1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        lstm_out, _ = self.lstm(x)
        out = self.dropout(lstm_out[:, -1, :])       # take last timestep only
        return self.softmax(self.fc(out))

def create_sequences(features: np.ndarray, labels: np.ndarray,
                     seq_len: int = 30) -> tuple:
    """
    The model sees the last 30 days to predict the next day's direction.
    """
    X, y = [], []
    for i in range(seq_len, len(features)):
        X.append(features[i - seq_len:i])
        y.append(labels[i])
    return np.array(X), np.array(y)
```

### 3.3 XGBoost Model (Signal Classification)

XGBoost treats each bar independently, predicting a class from a flat feature vector. Faster to train and often more accurate than LSTM for non-sequential features:

```python
# models/xgb_model.py
import xgboost as xgb
from sklearn.metrics import classification_report
import numpy as np

def train_xgb(X_train: np.ndarray, y_train: np.ndarray,
              X_val: np.ndarray, y_val: np.ndarray) -> xgb.XGBClassifier:
    model = xgb.XGBClassifier(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        objective='multi:softprob',
        num_class=3,
        eval_metric='mlogloss',
        early_stopping_rounds=20,
        tree_method='hist',
        device='cpu',
    )
    model.fit(X_train, y_train,
              eval_set=[(X_val, y_val)],
              verbose=False)
    print(classification_report(y_val, model.predict(X_val),
          target_names=['BUY', 'SELL', 'HOLD']))
    return model
```

### 3.4 Ensemble Voter

```python
# models/ensemble.py
import numpy as np

class EnsembleVoter:
    def __init__(self, models: list, weights: list[float]):
        assert abs(sum(weights) - 1.0) < 1e-6
        self.models  = models
        self.weights = weights

    def predict(self, X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        weighted_probs = np.zeros((len(X), 3))
        for model, weight in zip(self.models, self.weights):
            weighted_probs += weight * model.predict_proba(X)
        predictions = np.argmax(weighted_probs, axis=1)
        confidence  = np.max(weighted_probs, axis=1)
        return predictions, confidence
```

### 3.5 Label Generation (What to Predict)

Generating meaningful labels is as important as the model itself. A simple approach:

```python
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
```

---

## Phase 4 — Backtesting Engine

The backtesting engine simulates how a strategy would have performed on historical data. It is implemented in C++ for speed — testing a strategy across 5 years of daily data for 10 stocks should complete in under 100ms.

### 4.1 Backtester Interface

```cpp
// include/backtester.hpp
#pragma once
#include <vector>
#include "signals.hpp"

struct BacktestConfig {
    double initial_capital = 100000.0;
    double commission       = 0.001;    // 0.1% per trade (each side)
    double slippage         = 0.0005;   // 0.05% slippage model
    bool   allow_short      = false;
    int    max_positions    = 1;
};

struct Trade {
    long long entry_time, exit_time;
    double    entry_price, exit_price;
    double    quantity;
    double    pnl;
    std::string direction;
};

struct BacktestResult {
    double total_return;
    double annualized_return;
    double sharpe_ratio;
    double max_drawdown;
    double win_rate;
    double profit_factor;
    int    total_trades;
    std::vector<double> equity_curve;
    std::vector<Trade>  trades;
};

BacktestResult run_backtest(
    const std::vector<OHLCVBar>& bars,
    const std::vector<SignalBar>& signals,
    const BacktestConfig& config
);
```

### 4.2 Performance Metrics Explained

| Metric | Formula | What It Tells You |
|--------|---------|-------------------|
| Sharpe Ratio | `(return - risk_free_rate) / std(returns)` | Risk-adjusted return. >1.0 is decent, >2.0 is excellent |
| Max Drawdown | `max((peak - trough) / peak)` | Worst peak-to-trough loss you'd have endured |
| Win Rate | `winning_trades / total_trades` | % of individual trades that were profitable |
| Profit Factor | `gross_profit / gross_loss` | >1.5 is viable; <1.0 loses money overall |
| Annualized Return | `(1 + total_return)^(252 / trading_days) - 1` | Normalizes for comparison across periods |

### 4.3 Benchmark Comparison

Always compare your strategy against a buy-and-hold benchmark:

```python
def buy_and_hold_return(df: pd.DataFrame) -> float:
    """Simple buy-and-hold from first to last candle."""
    return df['close'].iloc[-1] / df['close'].iloc[0] - 1.0

# If your strategy Sharpe < buy-and-hold Sharpe, it adds no value
# beyond just buying the index and forgetting about it
```

---

## Phase 5 — Paper Trading Mode

Paper trading runs the full signal pipeline in real-time using live market data, executing trades with fake money. It is the most important validation before a strategy could ever be considered for real money.

### 5.1 Portfolio Tracker

```python
# trading/portfolio.py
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
```

### 5.2 Risk Management Rules

```python
# trading/risk.py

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
```

---

## Phase 6 — Dashboard

The dashboard runs on `localhost:8050` and provides a full live view of the system.

### 6.1 Dashboard Sections

**Main chart:** Candlestick with EMA overlays, Bollinger Bands shaded region, VWAP line, buy/sell signal markers (green up-triangles, red down-triangles).

**Indicator panes:** RSI (14) with overbought/oversold lines, MACD with histogram, Volume bars with color-coded direction.

**Portfolio metrics row (cards):**
- Portfolio value vs. starting capital
- Total return %
- Sharpe ratio (rolling 90-day annualized)
- Max drawdown % from peak
- Win rate % of closed trades
- Open positions count with aggregate unrealized P&L

**Equity curve:** Portfolio value over time vs. buy-and-hold benchmark (SPY).

**Trade journal:** Sortable table of all paper trades with entry/exit price, quantity, realized P&L, and the signal reason.

**Backtest panel:** Run any strategy (dropdown) on any symbol and date range from the UI. Results appear instantly.

### 6.2 Dash App Skeleton

```python
# dashboard/app.py
from dash import Dash, dcc, html, callback, Output, Input
import plotly.graph_objects as go
from plotly.subplots import make_subplots

app = Dash(__name__, title="QuantEdge")

app.layout = html.Div([
    html.Div([
        html.H1("QuantEdge", style={'margin': 0}),
        dcc.Dropdown(id='symbol', options=['NVDA','AAPL','TSLA','SPY','MSFT'], value='NVDA'),
        dcc.Dropdown(id='interval', options=['1d','1h','5m'], value='1d'),
    ], style={'display': 'flex', 'alignItems': 'center', 'gap': '16px', 'padding': '16px'}),

    dcc.Graph(id='main-chart', style={'height': '500px'}),
    dcc.Graph(id='rsi-chart',  style={'height': '200px'}),
    dcc.Graph(id='macd-chart', style={'height': '200px'}),

    html.Div(id='portfolio-metrics'),
    dcc.Graph(id='equity-curve', style={'height': '300px'}),
    html.Div(id='trade-journal'),

    dcc.Interval(id='tick', interval=60_000),  # refresh every 60s
])

@callback(
    Output('main-chart', 'figure'),
    Input('symbol', 'value'),
    Input('interval', 'value'),
    Input('tick', 'n_intervals')
)
def update_chart(symbol, interval, _):
    df  = load_candles(symbol, interval)
    ind = load_indicators(symbol, interval)
    sig = load_signals(symbol)

    fig = go.Figure()

    fig.add_trace(go.Candlestick(
        x=df['timestamp'], open=df['open'], high=df['high'],
        low=df['low'], close=df['close'], name=symbol
    ))
    fig.add_trace(go.Scatter(x=ind['timestamp'], y=ind['ema_20'],
                             line=dict(color='orange', width=1), name='EMA 20'))
    fig.add_trace(go.Scatter(x=ind['timestamp'], y=ind['ema_50'],
                             line=dict(color='cyan', width=1), name='EMA 50'))

    buys  = sig[sig['signal'] == 'BUY']
    sells = sig[sig['signal'] == 'SELL']
    fig.add_trace(go.Scatter(x=buys['timestamp'], y=buys['price'], mode='markers',
                             marker=dict(symbol='triangle-up', color='green', size=12), name='BUY'))
    fig.add_trace(go.Scatter(x=sells['timestamp'], y=sells['price'], mode='markers',
                             marker=dict(symbol='triangle-down', color='red', size=12), name='SELL'))

    fig.update_layout(template='plotly_dark', xaxis_rangeslider_visible=False)
    return fig
```

---

## Implementation Roadmap

### Week 1 — Data foundation

**Goal:** Data flows from API into SQLite. You can plot a candlestick chart.

- [ ] Set up Python project: `venv`, `requirements.txt`, folder structure
- [ ] Write `data/schema.sql` — create all tables
- [ ] Write `data/fetcher.py` — download 2 years of NVDA + SPY daily data via `yfinance`
- [ ] Write `data/normalizer.py` — compute returns, ratios, lag features
- [ ] Start Dash app, connect it to SQLite, render a basic candlestick chart
- [ ] **Checkpoint:** Plot 1 year of NVDA candles at `localhost:8050`

### Week 2 — C++ engine setup

**Goal:** C++ module compiles and indicators compute correctly.

- [ ] Set up C++ project: `CMakeLists.txt`, folder structure
- [ ] Install TA-Lib (system package or build from source)
- [ ] Implement `indicators.cpp` — EMA (20/50/200), RSI (14), MACD, Bollinger, ATR
- [ ] Write `bindings.cpp` — expose via pybind11
- [ ] Build: `cmake -B build && cmake --build build -j$(nproc)`
- [ ] Verify against `pandas-ta` reference values (unit tests)
- [ ] **Checkpoint:** `import quantedge_engine; qe.compute_indicators(bars)` works in Python

### Week 3 — Signals & backtesting

**Goal:** Strategies produce signals. Backtester gives you a Sharpe ratio.

- [ ] Implement `signals.cpp` — EMA crossover, RSI threshold strategies
- [ ] Implement `backtester.cpp` — equity curve, Sharpe, max drawdown, win rate, profit factor
- [ ] Write `analysis/strategy_runner.py` — orchestrates C++ pipeline, writes signals to SQLite
- [ ] Compare strategy return vs. SPY buy-and-hold benchmark
- [ ] **Checkpoint:** `BacktestResult` prints Sharpe, max drawdown, win rate for NVDA (2022–2024)

### Week 4 — ML models

**Goal:** LSTM and XGBoost train without data leakage and produce probability scores.

- [ ] Implement `models/features.py` — full feature engineering pipeline
- [ ] Implement `models/validation.py` — walk-forward cross-validation splits
- [ ] Train `LSTMPredictor` (PyTorch) on 2 years of NVDA data
- [ ] Train `XGBClassifier` on same data/splits
- [ ] Implement `models/ensemble.py` — weighted combination
- [ ] Attach ML confidence scores to the signals table
- [ ] **Checkpoint:** Ensemble walk-forward accuracy >55% on holdout data (random baseline = 33%)

### Week 5 — Paper trading engine

**Goal:** The system trades in real-time with fake money.

- [ ] Write `trading/portfolio.py` — `PaperPortfolio` with execute, log, P&L tracking
- [ ] Write `trading/risk.py` — position sizing, stop-loss, daily circuit breaker
- [ ] Write `trading/engine.py` — main loop: fetch → indicators → ML → signal → trade
- [ ] Write `trading/scheduler.py` — `APScheduler` job running every 60s during market hours
- [ ] **Checkpoint:** After 5 days running, `trade_journal` has real entries with logged P&L

### Week 6 — Full dashboard polish

**Goal:** A complete, production-quality local dashboard.

- [ ] RSI and MACD panes below the main chart
- [ ] Portfolio metrics cards (value, return %, Sharpe, drawdown, win rate)
- [ ] Equity curve chart vs. SPY buy-and-hold benchmark
- [ ] Trade journal table (sortable by date, symbol, P&L)
- [ ] Backtest panel — run strategy + date range from the UI, see results immediately
- [ ] Auto-refresh every 60 seconds during market hours (9:30–16:00 EST)
- [ ] Mobile-friendly layout (Dash Bootstrap Components)

---

## Project Structure

```
quantedge/
├── data/
│   ├── fetcher.py              # yfinance / Polygon download scripts
│   ├── schema.sql              # SQLite table definitions
│   ├── normalizer.py           # Feature engineering pipeline
│   └── scheduler.py            # APScheduler for periodic fetching
├── engine/                     # C++ module
│   ├── CMakeLists.txt
│   ├── include/
│   │   ├── indicators.hpp
│   │   ├── signals.hpp
│   │   └── backtester.hpp
│   ├── src/
│   │   ├── indicators.cpp
│   │   ├── signals.cpp
│   │   ├── backtester.cpp
│   │   └── bindings.cpp        # pybind11 bindings
│   └── tests/
│       └── test_indicators.cpp
├── models/
│   ├── lstm_model.py           # PyTorch LSTM predictor
│   ├── xgb_model.py            # XGBoost classifier
│   ├── ensemble.py             # Weighted ensemble voter
│   ├── features.py             # Feature engineering
│   ├── validation.py           # Walk-forward cross-validation
│   └── train.py                # Training entry point
├── trading/
│   ├── portfolio.py            # PaperPortfolio class
│   ├── risk.py                 # RiskManager
│   └── engine.py               # Main paper trading loop
├── analysis/
│   └── strategy_runner.py      # Orchestrates full C++ pipeline
├── dashboard/
│   ├── app.py                  # Plotly Dash application
│   ├── charts.py               # Chart builder functions
│   └── metrics.py              # Performance metric computations
├── quantedge.db                # SQLite database (git-ignored)
├── .env                        # API keys (git-ignored)
├── requirements.txt
└── README.md
```

---

## Setup & Installation

### Prerequisites

```bash
# Python 3.11+
python --version

# C++ build tools
sudo apt install build-essential cmake   # Ubuntu / WSL
brew install cmake                        # macOS

# TA-Lib C library (must be installed before the pip package)
sudo apt install libta-lib-dev           # Ubuntu / WSL
brew install ta-lib                       # macOS
# Windows: use WSL, or build from source at https://ta-lib.org/install
```

### Python setup

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

```text
# requirements.txt
yfinance>=0.2.40
polygon-api-client>=1.13.0
alpha_vantage>=2.3.1
requests>=2.31.0
websockets>=12.0
SQLAlchemy>=2.0.0
pandas>=2.2.0
pandas-ta>=0.3.14b
numpy>=1.26.0
scikit-learn>=1.4.0
xgboost>=2.0.0
torch>=2.2.0
pybind11>=2.12.0
APScheduler>=3.10.0
dash>=2.17.0
dash-bootstrap-components>=1.6.0
plotly>=5.22.0
python-dotenv>=1.0.0
TA-Lib>=0.4.28
```

### Build the C++ engine

```bash
cd engine
cmake -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j$(nproc)

# Copy compiled .so to project root for Python import
cp build/quantedge_engine*.so ../
cd ..
```

### API keys

Create `.env` in the project root (never commit this file):

```bash
POLYGON_API_KEY=your_polygon_key_here
ALPHA_VANTAGE_API_KEY=your_av_key_here
```

### First run

```bash
# Initialize database
python -c "from data.fetcher import init_db; init_db()"

# Fetch 2 years of historical data
python data/fetcher.py --symbols NVDA AAPL SPY --period 2y --interval 1d

# Run C++ indicator pipeline on fetched data
python analysis/strategy_runner.py --symbols NVDA AAPL SPY

# Start the dashboard
python dashboard/app.py
# Open http://localhost:8050
```

---

## Known Limitations

**No live trading.** This system is paper-only by design. Adding a real brokerage API (Alpaca, Interactive Brokers) would require significantly more robust risk management and regulatory awareness.

**Survivorship bias.** `yfinance` and Polygon only provide data for companies that still exist today. Companies that went bankrupt or were delisted are excluded, which makes backtests look better than they would have in reality.

**Data leakage risk in labeling.** The `generate_labels()` function uses future price data to assign labels. This is intentional for training purposes, but the walk-forward validation splits ensure the model never trains on labels from its test period.

**Slippage model is simplified.** The backtester uses a flat 0.05% slippage estimate. Real execution costs vary dramatically with order size, liquidity, and market conditions. Large orders in illiquid stocks will incur far higher real-world costs.

**No options, futures, or crypto derivatives.** This platform is designed for equity and spot crypto OHLCV data. Derivatives require different data structures, pricing models, and risk frameworks.

**Market hours only for live data.** The paper trading engine is designed for US regular market hours (9:30–16:00 EST Monday–Friday). Pre-market and after-hours data from Polygon require a higher-tier subscription.

**ML models degrade over time.** Market regimes change. An LSTM trained on 2020–2022 data will perform differently in 2025 market conditions. Plan to retrain models periodically (monthly is a reasonable cadence).

---

*Built local. Runs fast. Loses fake money responsibly.*
