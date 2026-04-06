import os
import sqlite3
import pandas as pd
import argparse

def run_strategy(symbols):
    # This is a mock script since quantedge_engine is usually built via cmake.
    try:
        import quantedge_engine as qe
    except ImportError:
        print("quantedge_engine not built yet. Could not run strategy.")
        return

    conn = sqlite3.connect("quantedge.db")
    for symbol in symbols:
        df = pd.read_sql(f"SELECT * FROM candles WHERE symbol='{symbol}' ORDER BY timestamp", conn)
        
        bars = []
        for _, row in df.iterrows():
            b = qe.OHLCVBar()
            b.open, b.high, b.low, b.close = row.open, row.high, row.low, row.close
            b.volume = row.volume
            b.timestamp = int(row.timestamp)
            bars.append(b)

        if bars:
            indicators = qe.compute_indicators(bars)
            signals = qe.ema_crossover_strategy(
                indicators.ema_20, indicators.ema_50, [b.timestamp for b in bars]
            )
            print(f"Generated {len(signals)} signals for {symbol}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--symbols", nargs="+", required=True)
    args = parser.parse_args()
    run_strategy(args.symbols)
