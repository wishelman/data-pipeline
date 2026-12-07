with source_orders as (
    select *
    from {{ source('raw', 'orders') }}
),

deduplicated as (
    select
        *,
        row_number() over (
            partition by order_id
            order by order_purchase_at desc nulls last
        ) as row_num
    from source_orders
    where order_id is not null
      and customer_id is not null
      and product_id is not null
),

cleaned as (
    select
        order_id,
        customer_id,
        product_id,
        nullif(trim(order_status::text), '') as order_status,
        cast(nullif(order_purchase_at::text, '') as timestamp) as order_purchase_at,
        cast(nullif(order_delivered_at::text, '') as timestamp) as order_delivered_at,
        cast(nullif(order_estimated_at::text, '') as timestamp) as order_estimated_at
    from deduplicated
    where row_num = 1
)

select *
from cleaned
where order_status is not null
  and order_purchase_at is not null
