with orders as (
    select *
    from {{ ref('stg_orders') }}
),

products as (
    select *
    from {{ ref('stg_products') }}
),

reviews_ranked as (
    select
        *,
        row_number() over (
            partition by order_id
            order by review_id
        ) as row_num
    from {{ ref('stg_reviews_logistics') }}
),

reviews as (
    select *
    from reviews_ranked
    where row_num = 1
),

enriched as (
    select
        o.order_id,
        o.customer_id,
        o.product_id,
        o.order_status,
        o.order_purchase_at,
        o.order_delivered_at,
        o.order_estimated_at,
        p.product_category,
        p.price,
        p.freight_value,
        r.customer_city,
        r.customer_state,
        r.review_score,
        coalesce(p.price, 0) + coalesce(p.freight_value, 0) as total_revenue,
        case
            when o.order_purchase_at is not null
             and o.order_delivered_at is not null
            then (o.order_delivered_at::date - o.order_purchase_at::date)
        end as actual_delivery_days,
        case
            when o.order_estimated_at is not null
             and o.order_delivered_at is not null
            then (o.order_delivered_at::date - o.order_estimated_at::date)
        end as delay_days
    from orders o
    left join products p
        on o.product_id = p.product_id
    left join reviews r
        on o.order_id = r.order_id
)

select
    *,
    case
        when order_delivered_at is null then 'Belum Terkirim'
        when delay_days > 0 then 'Terlambat'
        else 'Tepat Waktu'
    end as delivery_sla_status
from enriched
