import sqlite3
from pathlib import Path

SCHEMA = {
  'menu': '''CREATE TABLE IF NOT EXISTS menu(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      item_name TEXT UNIQUE,
      category TEXT,
      price REAL NOT NULL,
      gst REAL NOT NULL DEFAULT 0.05
  )''',
  'orders': '''CREATE TABLE IF NOT EXISTS orders(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      mode TEXT CHECK(mode IN ('DINE_IN','TAKEAWAY')) NOT NULL,
      payment_method TEXT CHECK(payment_method IN ('CASH','UPI','CARD','OTHER')) NOT NULL,
      subtotal REAL NOT NULL,
      gst_total REAL NOT NULL,
      discount_pct REAL NOT NULL,
      discount_amount REAL NOT NULL,
      grand_total REAL NOT NULL,
      created_at TEXT NOT NULL
  )''',
  'order_items': '''CREATE TABLE IF NOT EXISTS order_items(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      order_id INTEGER NOT NULL,
      item_name TEXT NOT NULL,
      qty INTEGER NOT NULL,
      price REAL NOT NULL,
      gst REAL NOT NULL,
      line_subtotal REAL NOT NULL,
      line_gst REAL NOT NULL,
      line_total REAL NOT NULL,
      FOREIGN KEY(order_id) REFERENCES orders(id)
  )'''
}

def get_conn(db_path: Path):
    conn = sqlite3.connect(str(db_path))
    return conn

def init_db(db_path: Path):
    conn = get_conn(db_path)
    cur = conn.cursor()
    for sql in SCHEMA.values():
        cur.execute(sql)
    conn.commit()
    return conn

def upsert_menu_from_csv(conn, csv_path: Path):
    import pandas as pd
    df = pd.read_csv(csv_path)
    cur = conn.cursor()
    for _, r in df.iterrows():
        cur.execute(
            "INSERT OR REPLACE INTO menu(item_name, category, price, gst) VALUES(?,?,?,?)",
            (r['item_name'], r.get('category','Other'), float(r['price']), float(r.get('gst',0.05)))
        )
    conn.commit()

def list_menu(conn):
    cur = conn.cursor()
    cur.execute("SELECT item_name, category, price, gst FROM menu ORDER BY category, item_name")
    rows = cur.fetchall()
    return [{'item_name':r[0],'category':r[1],'price':r[2],'gst':r[3]} for r in rows]

def insert_order(conn, mode, payment_method, bill_breakup, items):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO orders(mode, payment_method, subtotal, gst_total, discount_pct, discount_amount, grand_total, created_at) VALUES(?,?,?,?,?,?,?,datetime('now'))",
        (mode, payment_method, bill_breakup['subtotal'], bill_breakup['gst_total'], bill_breakup['discount_pct'], bill_breakup['discount_amount'], bill_breakup['grand_total'])
    )
    order_id = cur.lastrowid
    for it in items:
        cur.execute(
          "INSERT INTO order_items(order_id, item_name, qty, price, gst, line_subtotal, line_gst, line_total) VALUES(?,?,?,?,?,?,?,?)",
          (order_id, it['item_name'], it['qty'], it['price'], it['gst'], it['line_subtotal'], it['line_gst'], it['line_total'])
        )
    conn.commit()
    return order_id

def sales_report(conn, period='daily'):
    cur = conn.cursor()
    if period=='daily':
        cur.execute("""SELECT date(created_at) as day, SUM(grand_total) as sales, COUNT(*) as orders
                         FROM orders GROUP BY day ORDER BY day DESC""")
    elif period=='monthly':
        cur.execute("""SELECT strftime('%Y-%m', created_at) as month, SUM(grand_total) as sales, COUNT(*) as orders
                         FROM orders GROUP BY month ORDER BY month DESC""")
    else:
        cur.execute("""SELECT created_at, grand_total FROM orders ORDER BY created_at DESC""")
    return cur.fetchall()
