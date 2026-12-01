SELECT
    silver.total AS silver_total,
    gold.total AS gold_total

FROM (
    SELECT COUNT(*) AS total
    FROM {{ source('silver', 'terceirizados_silver') }}
) AS silver

CROSS JOIN (
    SELECT COUNT(*) AS total
    FROM {{ ref('terceirizados_gold') }}
) AS gold

WHERE silver.total != gold.total