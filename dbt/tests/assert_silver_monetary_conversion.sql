WITH bronze AS (

    SELECT
        COUNT(NULLIF(TRIM(vl_mensal_salario), '')) AS salarios,
        COUNT(NULLIF(TRIM(vl_mensal_custo), '')) AS custos
    FROM {{ source('bronze', 'terceirizados') }}

),

silver AS (

    SELECT
        COUNT(salario_mensal_valor) AS salarios,
        COUNT(custo_mensal_valor) AS custos
    FROM {{ ref('terceirizados_silver') }}

)

SELECT
    bronze.salarios AS salarios_bronze,
    silver.salarios AS salarios_silver,
    bronze.custos AS custos_bronze,
    silver.custos AS custos_silver

FROM bronze
CROSS JOIN silver

WHERE bronze.salarios != silver.salarios
   OR bronze.custos != silver.custos