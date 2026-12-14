{# 로컬(DuckDB)과 Databricks에서 같은 모델을 실행하기 위한 함수 차이 흡수 #}

{% macro convert_tz(ts, from_tz, to_tz) -%}
  {{ return(adapter.dispatch('convert_tz', 'securities_semantic')(ts, from_tz, to_tz)) }}
{%- endmacro %}
{% macro default__convert_tz(ts, from_tz, to_tz) -%}
  timezone('{{ to_tz }}', timezone('{{ from_tz }}', {{ ts }}))::timestamp
{%- endmacro %}
{% macro databricks__convert_tz(ts, from_tz, to_tz) -%}
  convert_timezone('{{ from_tz }}', '{{ to_tz }}', {{ ts }})
{%- endmacro %}

{% macro parse_dt_tm(dt_col, tm_col) -%}
  {{ return(adapter.dispatch('parse_dt_tm', 'securities_semantic')(dt_col, tm_col)) }}
{%- endmacro %}
{% macro default__parse_dt_tm(dt_col, tm_col) -%}
  (strptime({{ dt_col }} || substr({{ tm_col }}, 1, 6), '%Y%m%d%H%M%S')
     + to_milliseconds(cast(substr({{ tm_col }}, 7, 3) as integer)))
{%- endmacro %}
{% macro databricks__parse_dt_tm(dt_col, tm_col) -%}
  to_timestamp(concat({{ dt_col }}, {{ tm_col }}), 'yyyyMMddHHmmssSSS')
{%- endmacro %}

{% macro regexp_like(col, pattern) -%}
  {{ return(adapter.dispatch('regexp_like', 'securities_semantic')(col, pattern)) }}
{%- endmacro %}
{% macro default__regexp_like(col, pattern) -%}
  regexp_matches({{ col }}, '{{ pattern }}')
{%- endmacro %}
{% macro databricks__regexp_like(col, pattern) -%}
  {{ col }} rlike '{{ pattern }}'
{%- endmacro %}

{% macro parse_yyyymmdd(col) -%}
  {{ return(adapter.dispatch('parse_yyyymmdd', 'securities_semantic')(col)) }}
{%- endmacro %}
{% macro default__parse_yyyymmdd(col) -%}
  cast(strptime({{ col }}, '%Y%m%d') as date)
{%- endmacro %}
{% macro databricks__parse_yyyymmdd(col) -%}
  to_date({{ col }}, 'yyyyMMdd')
{%- endmacro %}
