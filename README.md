# Skripsi Data Pipeline E-Commerce

Proyek end-to-end Open-Source Modern Data Stack untuk mengolah data transaksi e-commerce Indonesia. Pipeline mencakup pembuatan data sintetis, extract-load ke PostgreSQL, transformasi dan pengujian data dengan dbt, orkestrasi dengan Airflow, serta visualisasi di Metabase.

## Arsitektur

```text
CSV di data/raw
      |
      v
Apache Airflow (LocalExecutor)
      |
      v
load_raw_to_postgres.py  --->  PostgreSQL schema raw (Bronze)
                                      |
                                      v
                              dbt staging models (Silver)
                                      |
                                      v
                              dbt mart models (Gold)
                                      |
                                      v
                              Metabase schema mart
```

Komponen utama:

| Komponen | Fungsi | Port |
| --- | --- | --- |
| PostgreSQL 15 | Data warehouse dengan schema `raw`, `staging`, `mart` | 5432 |
| Apache Airflow 2.9.3 | Orkestrasi pipeline harian | 8080 |
| dbt Core + dbt-postgres | Transformasi dan data quality test | - |
| Metabase | Business intelligence dan dashboard | 3000 |

## Struktur Folder

```text
skripsi-data-pipeline/
├── docker-compose.yml
├── .env
├── requirements.txt
├── README.md
├── data/
│   └── raw/
├── scripts/
│   ├── generate_source_data.py
│   └── load_raw_to_postgres.py
├── dbt_ecommerce/
│   ├── dbt_project.yml
│   ├── profiles.yml
│   ├── macros/
│   │   └── generate_schema_name.sql
│   └── models/
│       ├── staging/
│       │   ├── sources.yml
│       │   ├── stg_orders.sql
│       │   ├── stg_products.sql
│       │   └── stg_reviews_logistics.sql
│       └── mart/
│           ├── schema.yml
│           └── mart_order_performance.sql
├── airflow/
│   ├── Dockerfile
│   └── dags/
│       └── ecommerce_elt_pipeline.py
├── airbyte/
│   └── README.md
└── docker/
    └── init.sql
```

## Prasyarat

- Windows 10/11 64-bit.
- Docker Desktop dengan WSL 2 aktif.
- RAM minimal 8 GB, disarankan 12 GB.
- Python 3.10 atau lebih baru.
- VS Code.

## Langkah 1: Generate Data Sumber

Buka PowerShell di folder proyek, lalu jalankan:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts\generate_source_data.py
```

Jika PowerShell menolak aktivasi virtual environment, jalankan sekali:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Script akan membuat tiga file di `data/raw/`:

- `orders.csv`
- `products.csv`
- `reviews_logistics.csv`

Data berisi sekitar 5.000 transaksi dengan pola bisnis realistis: pesanan yang terlambat cenderung mendapat `review_score` 1-2, pesanan tepat waktu cenderung mendapat skor 4-5, serta sekitar 4-5% data kotor berupa baris duplikat dan nilai kosong untuk menguji proses pembersihan di dbt.

## Langkah 2: Jalankan Seluruh Stack

Pastikan Docker Desktop sudah menyala, lalu jalankan:

```powershell
docker compose up -d --build
```

Build pertama membutuhkan waktu beberapa menit karena mengunduh image Airflow, PostgreSQL, dan Metabase serta memasang dbt di dalam image Airflow.

Cek status container:

```powershell
docker compose ps
```

Tunggu sampai `postgres` berstatus `healthy` dan `airflow-init` selesai dengan exit code 0. Jika `airflow-webserver` atau `airflow-scheduler` sempat restart, tunggu 1-2 menit lalu cek kembali.

Melihat log:

```powershell
docker compose logs -f airflow-init
docker compose logs -f airflow-scheduler
```

## Langkah 3: Jalankan Pipeline di Airflow

1. Buka `http://localhost:8080`.
2. Login dengan kredensial berikut:
   - Username: `admin`
   - Password: `admin`
3. Aktifkan DAG `ecommerce_elt_pipeline` dengan tombol toggle di sebelah kiri.
4. Klik tombol Trigger DAG, lalu pilih Trigger.
5. Tunggu hingga tiga task berstatus hijau:
   - `load_raw_data`
   - `dbt_run`
   - `dbt_test`

DAG berjalan otomatis setiap hari pada pukul 00:00 sesuai timezone `Asia/Jakarta`.

## Langkah 4: Verifikasi Data di PostgreSQL

Cek jumlah baris tabel Gold:

```powershell
docker compose exec postgres psql -U warehouse -d warehouse -c "select count(*) from mart.mart_order_performance;"
```

Cek distribusi status pengiriman:

```powershell
docker compose exec postgres psql -U warehouse -d warehouse -c "select delivery_sla_status, count(*) from mart.mart_order_performance group by 1 order by 2 desc;"
```

Cek lima baris contoh:

```powershell
docker compose exec postgres psql -U warehouse -d warehouse -c "select order_id, order_status, total_revenue, actual_delivery_days, delay_days, delivery_sla_status from mart.mart_order_performance limit 5;"
```

## Langkah 5: Hubungkan Metabase

1. Buka `http://localhost:3000`.
2. Selesaikan wizard awal Metabase dan buat akun admin lokal.
3. Pilih Add a database atau Database.
4. Isi koneksi berikut:
   - Database type: PostgreSQL
   - Display name: E-Commerce Warehouse
   - Host: `postgres`
   - Port: `5432`
   - Database name: `warehouse`
   - Username: `warehouse`
   - Password: `warehouse`
   - Schemas: `mart`
5. Klik Save dan tunggu proses sinkronisasi selesai.
6. Buat pertanyaan baru dari tabel `mart_order_performance`.

Contoh visualisasi yang dapat dibuat:

- Total pendapatan per kategori produk.
- Persentase pesanan Terlambat, Tepat Waktu, dan Belum Terkirim.
- Rata-rata `review_score` berdasarkan `delay_days`.
- Sepuluh kota dengan total pendapatan tertinggi.
- Tren jumlah pesanan per bulan menggunakan `order_purchase_at`.

## Model Data

### Staging

- `stg_orders`: membersihkan tipe data timestamp, membuang baris dengan foreign key kosong, dan menghapus duplikat berdasarkan `order_id`.
- `stg_products`: menghapus duplikat `product_id`, mengisi kategori kosong, serta mengubah harga dan biaya kirim menjadi numerik.
- `stg_reviews_logistics`: menghapus duplikat `review_id`, membersihkan lokasi pelanggan, dan memvalidasi skor ulasan.

### Mart

Tabel `mart_order_performance` menggabungkan ketiga model staging dan menghasilkan variabel turunan:

| Kolom | Rumus |
| --- | --- |
| `total_revenue` | `price + freight_value` |
| `actual_delivery_days` | selisih hari `order_delivered_at` dan `order_purchase_at` |
| `delay_days` | selisih hari `order_delivered_at` dan `order_estimated_at` |
| `delivery_sla_status` | `Terlambat` jika `delay_days > 0`, `Tepat Waktu` jika `<= 0`, `Belum Terkirim` jika pesanan belum diterima |

### Data Quality Test

`dbt test` memeriksa:

- `unique` dan `not_null` pada `order_id`.
- `not_null` pada `customer_id`, `product_id`, `order_purchase_at`, dan `total_revenue`.
- `accepted_values` pada `order_status`, `delivery_sla_status`, dan `review_score`.

## Menjalankan dbt Secara Manual

```powershell
docker compose exec airflow-scheduler bash -lc "cd /opt/airflow/dbt_ecommerce && /opt/airflow/dbt_venv/bin/dbt run --profiles-dir . --project-dir ."
docker compose exec airflow-scheduler bash -lc "cd /opt/airflow/dbt_ecommerce && /opt/airflow/dbt_venv/bin/dbt test --profiles-dir . --project-dir ."
```

Menjalankan hanya model tertentu:

```powershell
docker compose exec airflow-scheduler bash -lc "cd /opt/airflow/dbt_ecommerce && /opt/airflow/dbt_venv/bin/dbt run --select stg_orders+ --profiles-dir . --project-dir ."
```

## Menjalankan EL Tanpa Airflow

Pastikan container PostgreSQL sudah berjalan, lalu dari PowerShell:

```powershell
$env:POSTGRES_HOST="localhost"
$env:POSTGRES_PORT="5432"
$env:POSTGRES_USER="warehouse"
$env:POSTGRES_PASSWORD="warehouse"
$env:POSTGRES_DB="warehouse"
python scripts\load_raw_to_postgres.py
```

Jika menggunakan Airflow, environment variable tersebut sudah diisi otomatis oleh `docker-compose.yml`.

## Airbyte OSS sebagai Alternatif EL

Airbyte tidak dijalankan secara default agar RAM laptop tetap ringan. Panduan konfigurasi CSV ke PostgreSQL schema `raw` tersedia di `airbyte/README.md`. Untuk kebutuhan skripsi, pipeline utama cukup menggunakan script Python yang sudah terintegrasi dengan Airflow.

## Mengganti dengan Dataset Olist

Jika dosen pembimbing mewajibkan dataset publik, unduh Brazilian E-Commerce Public Dataset by Olist dari Kaggle, lalu simpan file berikut ke `data/raw/` dengan nama yang sesuai:

| File Olist | Nama file proyek |
| --- | --- |
| `olist_orders_dataset.csv` | `orders.csv` |
| `olist_products_dataset.csv` | `products.csv` |
| `olist_order_reviews_dataset.csv` | `reviews_logistics.csv` |

Beberapa penyesuaian diperlukan karena skema Olist berbeda:

1. Gabungkan `olist_order_items_dataset.csv` dengan `olist_orders_dataset.csv` untuk memperoleh `product_id` per order.
2. Ambil `customer_city` dan `customer_state` dari `olist_customers_dataset.csv` lalu gabungkan ke data ulasan.
3. Ganti nama kolom Olist menjadi nama kolom proyek, misalnya `order_purchase_timestamp` menjadi `order_purchase_at`, `order_delivered_customer_date` menjadi `order_delivered_at`, dan `order_estimated_delivery_date` menjadi `order_estimated_at`.
4. Pastikan kolom `price` dan `freight_value` berasal dari `olist_order_items_dataset.csv`.

## Troubleshooting

### Port sudah dipakai

Ubah nilai port di `.env`, misalnya:

```text
AIRFLOW_PORT=8081
METABASE_PORT=3001
POSTGRES_PORT=5433
```

Lalu jalankan ulang:

```powershell
docker compose up -d
```

### Airflow gagal start karena RAM

Hentikan Metabase sementara:

```powershell
docker compose stop metabase
```

Pipeline utama tetap dapat berjalan tanpa Metabase. Nyalakan kembali setelah pipeline selesai:

```powershell
docker compose start metabase
```

### DAG tidak muncul

```powershell
docker compose logs airflow-scheduler
docker compose exec airflow-scheduler airflow dags list
```

Pastikan file DAG tidak memiliki error sintaks dan folder `airflow/dags` ter-mount dengan benar.

### Mengulang pipeline dari awal

Hapus seluruh container dan volume database:

```powershell
docker compose down -v
docker compose up -d --build
```

Perintah ini akan menghapus data PostgreSQL dan konfigurasi Metabase. File CSV di `data/raw/` tidak terhapus.

### Melihat log task Airflow

```powershell
docker compose logs -f airflow-scheduler
docker compose logs -f airflow-webserver
```

Atau buka menu Admin, lalu Browse, lalu Task Instances di Airflow untuk melihat log setiap task.

## Kredensial Default

| Layanan | Username | Password |
| --- | --- | --- |
| Airflow | `admin` | `admin` |
| PostgreSQL | `warehouse` | `warehouse` |
| Metabase | Dibuat saat wizard awal | Dibuat saat wizard awal |

Ganti kredensial default sebelum menggunakan proyek di lingkungan selain laptop pribadi.
