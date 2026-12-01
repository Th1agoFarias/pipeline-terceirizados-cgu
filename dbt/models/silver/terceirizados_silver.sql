
SELECT
    TRY_CAST(id_terc AS BIGINT) AS id_terceirizado,
    TRIM(nm_terceirizado) AS terceirizado_nome,
    TRIM(nr_cpf) AS cpf,

    TRIM(nm_categoria_profissional) AS categoria_profissional_nome,
    TRIM(nm_escolaridade) AS escolaridade_nome,

    TRY_CAST(nr_jornada AS INTEGER) AS jornada_quantidade,

    TRY_CAST(
        REPLACE(
            CASE
                WHEN contains(vl_mensal_salario, ',')
                THEN REPLACE(vl_mensal_salario, '.', '')
                ELSE vl_mensal_salario
            END, ',', '.'
        ) AS DECIMAL(18, 2)
    ) AS salario_mensal_valor,

    TRY_CAST(
        REPLACE(
            CASE
                WHEN contains(vl_mensal_custo, ',')
                THEN REPLACE(vl_mensal_custo, '.', '')
                ELSE vl_mensal_custo
            END, ',', '.'
        ) AS DECIMAL(18, 2)
    ) AS custo_mensal_valor,

    TRIM(nr_cnpj) AS cnpj,
    TRIM(nm_razao_social) AS empresa_razao_social_nome,
    TRIM(nr_contrato) AS contrato_numero,

    TRIM(sg_orgao_sup_tabela_ug) AS orgao_superior_sigla,
    TRIM(sg_orgao) AS orgao_sigla,
    TRIM(nm_orgao) AS orgao_nome,

    TRIM(cd_orgao_siafi) AS orgao_codigo_siafi,
    TRIM(cd_orgao_siape) AS orgao_codigo_siape,

    TRIM(cd_ug_gestora) AS unidade_gestora_codigo,
    TRIM(nm_ug_tabela_ug) AS unidade_gestora_nome,
    TRIM(sg_ug_gestora) AS unidade_gestora_sigla,
    TRIM(nm_unidade_prestacao) AS unidade_prestacao_nome,

    TRY_CAST(Num_Mes_Carga AS INTEGER) AS mes_carga_numero,
    TRIM(Mes_Carga) AS mes_carga_nome,
    TRY_CAST(Ano_Carga AS INTEGER) AS ano_carga,

    TRY_CAST(
        CONCAT(Ano_Carga, '-', Num_Mes_Carga, '-01')
        AS DATE
    ) AS mes_referencia_data

FROM {{ source('bronze', 'terceirizados') }}