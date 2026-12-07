with source_reviews as (
    select *
    from {{ source('raw', 'reviews_logistics') }}
),

deduplicated as (
    select
        *,
        row_number() over (
            partition by review_id
            order by review_id
        ) as row_num
    from source_reviews
    where review_id is not null
),

cleaned as (
    select
        review_id,
        order_id,
        coalesce(
            nullif(trim(customer_city::text), ''),
            'Tidak Diketahui'
        ) as customer_city,
        coalesce(
            nullif(trim(customer_state::text), ''),
            'Tidak Diketahui'
        ) as customer_state,
        cast(
            round(nullif(review_score::text, '')::numeric)
            as integer
        ) as review_score
    from deduplicated
    where row_num = 1
)

select *
from cleaned
where order_id is not null
  and review_score is not null
