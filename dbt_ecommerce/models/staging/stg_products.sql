with source_products as (
    select *
    from {{ source('raw', 'products') }}
),

deduplicated as (
    select
        *,
        row_number() over (
            partition by product_id
            order by product_id
        ) as row_num
    from source_products
    where product_id is not null
),

cleaned as (
    select
        product_id,
        coalesce(
            nullif(trim(product_category::text), ''),
            'Tidak Diketahui'
        ) as product_category,
        coalesce(
            cast(nullif(price::text, '') as numeric(14, 2)),
            0
        ) as price,
        coalesce(
            cast(nullif(freight_value::text, '') as numeric(14, 2)),
            0
        ) as freight_value
    from deduplicated
    where row_num = 1
)

select *
from cleaned
