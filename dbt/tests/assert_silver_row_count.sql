SELECT
    bronze.total AS bronze_total,
    silver.total AS silver_total

FROM (
    SELECT COUNT(*) AS total
    FROM {{ source('bronze', 'terceirizados') }}
) AS bronze

CROSS JOIN (
    SELECT COUNT(*) AS total
    FROM {{ ref('terceirizados_silver') }}
) AS silver

WHERE bronze.total != silver.total