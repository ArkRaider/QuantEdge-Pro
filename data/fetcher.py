import os
import sqlite3
import argparse
import yfinance as yf

def init_db(db_path="quantedge.db"):
    schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
    conn = sqlite3.connect(db_path)
    with open(schema_path, "r") as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()
    print("Database initialized.")

def fetch_data(symbols, period, interval, market="US", db_path="quantedge.db"):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    for sym in symbols:
        symbol = sym
        if market.upper() == "INDIA" and not (symbol.endswith(".NS") or symbol.endswith(".BO")):
            symbol = f"{symbol}.NS"
            
        print(f"Fetching data for {symbol}...")
        ticker = yf.Ticker(symbol)
        df = ticker.history(period=period, interval=interval)
        if df.empty:
            print(f"No data for {symbol}")
            continue
            
        for idx, row in df.iterrows():
            timestamp = int(idx.timestamp())
            try:
                cursor.execute(
                    "INSERT OR IGNORE INTO candles (symbol, interval, timestamp, open, high, low, close, volume) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (symbol, interval, timestamp, row['Open'], row['High'], row['Low'], row['Close'], row['Volume'])
                )
            except Exception as e:
                print(e)
    conn.commit()
    conn.close()
    print("Data fetch complete.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--symbols", nargs="+", required=True)
    parser.add_argument("--period", type=str, default="2y")
    parser.add_argument("--interval", type=str, default="1d")
    parser.add_argument("--market", type=str, default="US", help="Market to fetch data for (e.g., INDIA)")
    args = parser.parse_args()
    
    fetch_data(args.symbols, args.period, args.interval, args.market)
