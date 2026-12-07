# Integrasi Opsional Airbyte OSS

Airbyte tidak dijalankan secara default pada `docker-compose.yml` utama agar konsumsi RAM tetap ringan. Pipeline tetap dapat berjalan penuh menggunakan `scripts/load_raw_to_postgres.py` sebagai EL runner bawaan.

Jika ingin mendemonstrasikan Airbyte OSS pada skripsi, jalankan Airbyte secara terpisah menggunakan `abctl` atau instalasi Docker Compose resmi Airbyte, lalu buat koneksi berikut.

## Source: File / CSV

- Connector: File
- Dataset name: `orders`, `products`, dan `reviews_logistics`
- File format: CSV
- File location: salin file dari `data/raw/` ke folder yang di-mount ke container Airbyte
- Header row: aktif

Buat tiga koneksi source terpisah atau satu source per file agar nama tabel tujuan tetap sesuai.

## Destination: PostgreSQL

- Host: `postgres`
- Port: `5432`
- Database: `warehouse`
- Username: `warehouse`
- Password: `warehouse`
- Default schema: `raw`
- Namespace: custom schema `raw`

Pastikan container Airbyte berada pada Docker network yang sama dengan container PostgreSQL proyek ini. Jika Airbyte dijalankan dari folder terpisah, gunakan host IP gateway Docker atau gabungkan service Airbyte ke network `skripsi-data-pipeline_default`.

## Urutan sinkronisasi

1. `orders.csv` -> `raw.orders`
2. `products.csv` -> `raw.products`
3. `reviews_logistics.csv` -> `raw.reviews_logistics`
4. Jalankan DAG `ecommerce_elt_pipeline` dengan task `dbt_run` dan `dbt_test`

Script Python `scripts/load_raw_to_postgres.py` melakukan pekerjaan yang sama dan aman dijalankan berulang karena tabel raw dibuat ulang pada setiap eksekusi.
