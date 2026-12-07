import random
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
from faker import Faker

BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"
N_ORDERS = 5000
N_CUSTOMERS = 1200
N_PRODUCTS = 250
RANDOM_SEED = 42
ORDER_START = datetime(2025, 1, 1)
ORDER_END = datetime(2025, 12, 31, 23, 59, 59)

PRODUCT_CATEGORIES = [
    "Elektronik",
    "Fashion",
    "Rumah Tangga",
    "Kecantikan",
    "Olahraga",
    "Otomotif",
    "Buku",
    "Kebutuhan Harian",
    "Mainan",
    "Kesehatan",
]

LOCATIONS = [
    ("Jakarta Selatan", "DKI Jakarta"),
    ("Jakarta Pusat", "DKI Jakarta"),
    ("Jakarta Barat", "DKI Jakarta"),
    ("Jakarta Timur", "DKI Jakarta"),
    ("Jakarta Utara", "DKI Jakarta"),
    ("Bekasi", "Jawa Barat"),
    ("Depok", "Jawa Barat"),
    ("Bogor", "Jawa Barat"),
    ("Bandung", "Jawa Barat"),
    ("Cimahi", "Jawa Barat"),
    ("Semarang", "Jawa Tengah"),
    ("Solo", "Jawa Tengah"),
    ("Yogyakarta", "DI Yogyakarta"),
    ("Surabaya", "Jawa Timur"),
    ("Malang", "Jawa Timur"),
    ("Sidoarjo", "Jawa Timur"),
    ("Denpasar", "Bali"),
    ("Medan", "Sumatera Utara"),
    ("Palembang", "Sumatera Selatan"),
    ("Padang", "Sumatera Barat"),
    ("Pekanbaru", "Riau"),
    ("Bandar Lampung", "Lampung"),
    ("Pontianak", "Kalimantan Barat"),
    ("Banjarmasin", "Kalimantan Selatan"),
    ("Balikpapan", "Kalimantan Timur"),
    ("Makassar", "Sulawesi Selatan"),
    ("Manado", "Sulawesi Utara"),
    ("Mataram", "Nusa Tenggara Barat"),
    ("Kupang", "Nusa Tenggara Timur"),
    ("Ambon", "Maluku"),
]

STATUSES = ["delivered", "canceled", "returned"]
STATUS_WEIGHTS = [0.88, 0.07, 0.05]

fake = Faker("id_ID")
Faker.seed(RANDOM_SEED)
random.seed(RANDOM_SEED)


def random_datetime(start: datetime, end: datetime) -> datetime:
    total_seconds = int((end - start).total_seconds())
    return start + timedelta(seconds=random.randint(0, total_seconds))


def choose_review_score(status: str, delay_days: int | None) -> int:
    if status == "canceled":
        return random.choices([1, 2, 3], weights=[0.50, 0.35, 0.15], k=1)[0]
    if status == "returned":
        return random.choices([1, 2, 3, 4], weights=[0.35, 0.35, 0.20, 0.10], k=1)[0]
    if delay_days is not None and delay_days > 0:
        return random.choices(
            [1, 2, 3, 4, 5],
            weights=[0.45, 0.35, 0.12, 0.06, 0.02],
            k=1,
        )[0]
    return random.choices(
        [1, 2, 3, 4, 5],
        weights=[0.02, 0.03, 0.10, 0.35, 0.50],
        k=1,
    )[0]


def add_duplicate_rows(df: pd.DataFrame, rate: float, random_state: int) -> pd.DataFrame:
    duplicate_count = max(1, int(len(df) * rate))
    duplicates = df.sample(n=duplicate_count, random_state=random_state).copy()
    return pd.concat([df, duplicates], ignore_index=True)


def add_null_values(
    df: pd.DataFrame,
    columns: list[str],
    rate: float,
    random_state: int,
) -> pd.DataFrame:
    df = df.copy()
    rng = random.Random(random_state)
    null_count = max(1, int(len(df) * rate))
    for column in columns:
        indexes = rng.sample(list(df.index), k=null_count)
        df.loc[indexes, column] = float("nan")
    return df


def build_products() -> pd.DataFrame:
    rows = []
    for index in range(1, N_PRODUCTS + 1):
        rows.append(
            {
                "product_id": f"PRD{index:04d}",
                "product_category": fake.random_element(elements=PRODUCT_CATEGORIES),
                "price": round(random.uniform(25_000, 1_500_000), -3),
                "freight_value": round(random.uniform(8_000, 60_000), -3),
            }
        )
    return pd.DataFrame(rows)


def build_customers() -> dict[str, tuple[str, str]]:
    customers = {}
    for index in range(1, N_CUSTOMERS + 1):
        customer_id = f"CUST{index:05d}"
        customers[customer_id] = fake.random_element(elements=LOCATIONS)
    return customers


def build_orders_and_reviews(
    products: pd.DataFrame,
    customers: dict[str, tuple[str, str]],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    product_ids = products["product_id"].tolist()
    customer_ids = list(customers.keys())
    orders = []
    reviews = []

    for index in range(1, N_ORDERS + 1):
        order_id = f"ORD{index:06d}"
        customer_id = random.choice(customer_ids)
        product_id = random.choice(product_ids)
        order_status = random.choices(STATUSES, weights=STATUS_WEIGHTS, k=1)[0]
        purchase_at = random_datetime(ORDER_START, ORDER_END)
        estimated_days = random.randint(3, 10)
        estimated_at = purchase_at + timedelta(days=estimated_days)
        delivered_at = None
        delay_days = None

        if order_status != "canceled":
            on_time = random.random() < 0.72
            if on_time:
                actual_days = max(1, estimated_days - random.randint(0, 3))
            else:
                actual_days = estimated_days + random.randint(1, 10)
            delivered_at = purchase_at + timedelta(
                days=actual_days,
                hours=random.randint(0, 23),
                minutes=random.randint(0, 59),
                seconds=random.randint(0, 59),
            )
            delay_days = (delivered_at.date() - estimated_at.date()).days

        customer_city, customer_state = customers[customer_id]
        review_score = choose_review_score(order_status, delay_days)

        orders.append(
            {
                "order_id": order_id,
                "customer_id": customer_id,
                "product_id": product_id,
                "order_status": order_status,
                "order_purchase_at": purchase_at,
                "order_delivered_at": delivered_at,
                "order_estimated_at": estimated_at,
            }
        )
        reviews.append(
            {
                "review_id": f"REV{index:06d}",
                "order_id": order_id,
                "customer_city": customer_city,
                "customer_state": customer_state,
                "review_score": review_score,
            }
        )

    return pd.DataFrame(orders), pd.DataFrame(reviews)


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    products_df = build_products()
    customers = build_customers()
    orders_df, reviews_df = build_orders_and_reviews(products_df, customers)

    orders_df = add_duplicate_rows(orders_df, rate=0.02, random_state=101)
    reviews_df = add_duplicate_rows(reviews_df, rate=0.02, random_state=102)
    products_df = add_duplicate_rows(products_df, rate=0.02, random_state=103)

    orders_df = add_null_values(
        orders_df,
        columns=["customer_id", "product_id"],
        rate=0.01,
        random_state=201,
    )
    orders_df = add_null_values(
        orders_df,
        columns=["order_purchase_at"],
        rate=0.005,
        random_state=202,
    )
    reviews_df = add_null_values(
        reviews_df,
        columns=["customer_city", "customer_state"],
        rate=0.01,
        random_state=203,
    )
    reviews_df = add_null_values(
        reviews_df,
        columns=["review_score"],
        rate=0.01,
        random_state=204,
    )
    products_df = add_null_values(
        products_df,
        columns=["product_category", "price", "freight_value"],
        rate=0.01,
        random_state=205,
    )

    for column in ["order_purchase_at", "order_delivered_at", "order_estimated_at"]:
        orders_df[column] = pd.to_datetime(
            orders_df[column],
            errors="coerce",
        ).dt.strftime("%Y-%m-%d %H:%M:%S")

    reviews_df["review_score"] = reviews_df["review_score"].astype("Int64")
    products_df["price"] = products_df["price"].round(0)
    products_df["freight_value"] = products_df["freight_value"].round(0)

    orders_df = orders_df.sample(frac=1, random_state=RANDOM_SEED).reset_index(drop=True)
    reviews_df = reviews_df.sample(frac=1, random_state=RANDOM_SEED + 1).reset_index(drop=True)
    products_df = products_df.sample(frac=1, random_state=RANDOM_SEED + 2).reset_index(drop=True)

    orders_df.to_csv(RAW_DIR / "orders.csv", index=False, encoding="utf-8")
    products_df.to_csv(RAW_DIR / "products.csv", index=False, encoding="utf-8")
    reviews_df.to_csv(RAW_DIR / "reviews_logistics.csv", index=False, encoding="utf-8")

    print("Synthetic source data generated successfully.")
    print(f"Location      : {RAW_DIR}")
    print(f"orders.csv    : {len(orders_df):,} rows")
    print(f"products.csv  : {len(products_df):,} rows")
    print(f"reviews.csv   : {len(reviews_df):,} rows")
    print(f"Duplicate order_id rows : {orders_df['order_id'].duplicated().sum():,}")
    print(f"Null customer_id rows   : {orders_df['customer_id'].isna().sum():,}")
    print(f"Null product_id rows    : {orders_df['product_id'].isna().sum():,}")
    print(f"Null review_score rows  : {reviews_df['review_score'].isna().sum():,}")


if __name__ == "__main__":
    main()
