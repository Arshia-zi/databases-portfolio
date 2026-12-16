import csv
import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "database" / "warehouse_v2.db"
CSV_PATH = ROOT / "data_v2" / "movements.csv"


def main():
    con = sqlite3.connect(DB_PATH.as_uri() + "?mode=ro", uri=True)
    try:
        cursor = con.execute("SELECT * FROM movements ORDER BY movement_id")
        columns = [column[0] for column in cursor.description]
        rows = cursor.fetchall()
        CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
        with CSV_PATH.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(columns)
            writer.writerows(rows)
        print("Movements exported:", len(rows))
        print("CSV file:", CSV_PATH)
    finally:
        con.close()


if __name__ == "__main__":
    main()
