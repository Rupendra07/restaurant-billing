# Run the Streamlit UI with: streamlit run ui/main_ui.py
# CLI utilities for quick reports
import argparse
from pathlib import Path
import pandas as pd
from utils.db_utils import init_db, sales_report

DB_PATH = Path(__file__).resolve().parent / "db" / "restaurant.db"

def report_csv(period='daily', out='sales_report.csv'):
    conn = init_db(DB_PATH)
    rows = sales_report(conn, period=period)
    if period=='daily':
        df = pd.DataFrame(rows, columns=['day','sales','orders'])
    elif period=='monthly':
        df = pd.DataFrame(rows, columns=['month','sales','orders'])
    else:
        df = pd.DataFrame(rows, columns=['created_at','grand_total'])
    df.to_csv(Path(__file__).resolve().parent / 'data' / out, index=False)
    print(f"Saved {out}")

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--period', default='daily', choices=['daily','monthly','raw'])
    ap.add_argument('--out', default='sales_report.csv')
    args = ap.parse_args()
    report_csv(args.period, args.out)
