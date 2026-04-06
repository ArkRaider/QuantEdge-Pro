import sqlite3
try:
    conn = sqlite3.connect('quantedge.db')
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cur.fetchall()
    print(f"Tables found: {tables}")
    conn.close()
except Exception as e:
    print(f"Error: {e}")
