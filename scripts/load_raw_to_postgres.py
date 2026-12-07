import csv
import os
import time
from pathlib import Path

import psycopg2
from psycopg2 import OperationalError

BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"

TABLES = [
    ("orders", RAW_DIR / "orders.csv"),
    ("products", RAW_DIR / "products.csv"),
    ("reviews_logistics", RAW_DIR / "reviews_logistics.csv"),
]


def get_connection():
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        dbname=os.getenv("POSTGRES_DB", "warehouse"),
        user=os.getenv("POSTGRES_USER", "warehouse"),
        password=os.getenv("POSTGRES_PASSWORD", "warehouse"),
    )


def wait_for_database(attempts: int = 30, delay_seconds: int = 2) -> None:
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            connection = get_connection()
            connection.close()
            print("PostgreSQL connection is ready.")
            return
        except OperationalError as error:
            last_error = error
            print(f"Waiting for PostgreSQL ({attempt}/{attempts})...")
            time.sleep(delay_seconds)
    if last_error is not None:
        raise last_error
    raise RuntimeError("Could not connect to PostgreSQL.")


def load_table(connection, table_name: str, csv_path: Path) -> int:
    if not csv_path.exists():
        raise FileNotFoundError(f"Source file not found: {csv_path}")

    with connection.cursor() as cursor:
        cursor.execute(f'DROP TABLE IF EXISTS raw."{table_name}" CASCADE')

        with csv_path.open("r", encoding="utf-8-sig", newline="") as csv_file:
            header = next(csv.reader(csv_file))
            column_definitions = ", ".join(f'"{column}" text' for column in header)
            cursor.execute(
                f'CREATE TABLE raw."{table_name}" ({column_definitions})'
            )
            csv_file.seek(0)
            copy_sql = (
                f'COPY raw."{table_name}" FROM STDIN '
                "WITH (FORMAT CSV, HEADER TRUE, NULL '')"
            )
            cursor.copy_expert(copy_sql, csv_file)

        cursor.execute(f'SELECT COUNT(*) FROM raw."{table_name}"')
        row_count = cursor.fetchone()[0]

    connection.commit()
    return row_count


def main() -> None:
    wait_for_database()

    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("CREATE SCHEMA IF NOT EXISTS raw")
        connection.commit()

        for table_name, csv_path in TABLES:
            row_count = load_table(connection, table_name, csv_path)
            print(f"Loaded raw.{table_name}: {row_count:,} rows")
    finally:
        connection.close()

    print("Raw data load completed.")


if __name__ == "__main__":
    main()
