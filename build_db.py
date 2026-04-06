import sqlite3
try:
    conn = sqlite3.connect('quantedge.db')
    with open('data/schema.sql', 'r') as f:
        sql = f.read()
    conn.executescript(sql)
    conn.commit()
    conn.close()
    print("SUCCESS: Tables built and saved to disk.")
except Exception as e:
    print(f"Error building DB: {e}")
