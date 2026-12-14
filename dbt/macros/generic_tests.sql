{# 값 범위 규칙: 조건을 만족하지 않는 행을 반환 #}
{% test value_in_range(model, column_name, min_value=none, max_value=none) %}
select {{ column_name }} from {{ model }}
where {{ column_name }} is not null and (
  {% if min_value is not none %} {{ column_name }} < {{ min_value }} {% else %} false {% endif %}
  or {% if max_value is not none %} {{ column_name }} > {{ max_value }} {% else %} false {% endif %}
)
{% endtest %}

{# 개인정보 패턴(휴대전화·주민등록번호·이메일) 잔존 검사 #}
{% test no_pii_pattern(model, column_name) %}
select {{ column_name }} from {{ model }}
where {{ regexp_like(column_name, '01[016789][- ]?[0-9]{3,4}[- ]?[0-9]{4}') }}
   or {{ regexp_like(column_name, '[0-9]{6}[- ]?[1-4][0-9]{6}') }}
   or {{ regexp_like(column_name, '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+[.][A-Za-z]{2,}') }}
{% endtest %}
