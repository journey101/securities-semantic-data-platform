# 증권 데이터 Semantic Layer·표준 마트 플랫폼

김현재 · Data Analytics Engineer · 개인 프로젝트 (기획·개발 전담, 2026.12)

국내(KRX·넥스트레이드)·미국 주식 체결, 입출금, MTS 앱 행동 데이터를 표준 영역(Subject-Oriented) 마트와 소비 영역 마트로 설계하고, Databricks Unity Catalog metric view 형식의 의미 계층(Semantic Layer), 마트 단위 품질 게이트(DQ·SLA·Compliance), 컬럼 단위 리니지로 운영했습니다. 데이터는 공개된 거래소 제도와 업무 규칙을 바탕으로 만든 합성 데이터입니다.

- 대시보드: https://journey101.github.io/securities-semantic-data-platform/
- 지표 카탈로그: https://journey101.github.io/securities-semantic-data-platform/catalog.html (업무 용어로 지표 검색, 정의·조회 SQL·원천 컬럼)
- dbt 문서: https://journey101.github.io/securities-semantic-data-platform/dbt-docs.html (모델·컬럼 설명, 테스트, 리니지 그래프)

## 프로젝트 배경

| 공개 자료 | 내용 | 데이터 과제 | 프로젝트 |
|---|---|---|---|
| [넥스트증권 테크본부 소개](https://nextsecurities.career.greetinghr.com/ko/art1ex7) | 데이터 레이크하우스 기반 데이터 인텔리전스 플랫폼, 텍스트 질문을 SQL·리포트로 바꾸는 대화형 인터페이스, 셀프서비스 BI, 비개발 직군(리서치·리스크·컴플라이언스·CS·운영)의 직접 활용. (넥스트증권 플랫폼 기술은 Databricks 레이크하우스, DAE 채용 공고 기준) | 사람과 LLM이 같은 정의로 조회하는 지표 정의와 문서화 | 1, 3 |
| [뉴스핌, 2026.07](https://www.newspim.com/news/view/20260720000455) | AI 데이터플랫폼팀·서비스플랫폼팀을 통합한 AI 데이터본부 신설, 차세대 MTS 준비 | 분석·서빙 양쪽에서 쓰는 표준 마트 | 1 |
| [뉴데일리, 2026.10](https://biz.newdaily.co.kr/site/data/html/2026/10/22/2026102200055.html) | 미국주식 오픈API(시세·계좌·거래내역·주문) 우선 공개, AI가 시장 데이터·기업 정보·뉴스를 해석하는 콘텐츠, 콘텐츠 신뢰·안전 조직 | 미국주식 거래일·서머타임·환율 기준 통일, 행동 로그 품질 관리 | 1, 2 |
| [CEO스코어데일리, 2026.09](https://www.ceoscoredaily.com/page/view/2026091415472676914) | KRX 애프터마켓(16~20시) 도입, 넥스트레이드 애프터마켓 15:40 개장, SOR로 거래소 간 주문 배분 | 거래소·세션이 늘어난 체결 데이터의 세션 기준 정보 관리와 변경 탐지 | 1, 2 |

## 프로젝트 목표 지표

기준선은 부서별로 원천을 직접 조회하던 쿼리(`baseline/*.sql`)와 기존 모니터링(작업 성공 + 파티션 건수 > 0)입니다. 정답은 데이터 생성기가 알고 있는 사실(유효 체결, 현지 거래일, 고시 환율 등)로 계산했습니다.

| 프로젝트 | 목표 지표 | 목표 | 기준선 | 결과 | 비고 (정의·수식) |
|---|---|---|---|---|---|
| 1. Semantic Layer | 일 거래대금 정답 일치율 | 100% | 0% | **100%** | 정답과 상대 오차 0.01% 이내인 영업일 비율(25영업일) |
| | 일 거래대금 평균 오차율 | 0% | 21.8% | **0%** | \|값 − 정답\| ÷ 정답의 영업일 평균 |
| | 일 거래 고객 수 정답 일치율 | 100% | 4% | **100%** | 고객 단위, 취소 체결·내부 계정 제외, 현지 거래일 기준 |
| | 일 순입금 정답 일치율 | 100% | 18.2% | **100%** | 입금 − 입금 정정 − 출금, 33일 |
| | 시간대별 활성 고객 수 정답 일치율 | 100% | 2.2% | **100%** | 발생 시각 기준 1시간 단위, 788시간 |
| | 14일 첫 거래 전환율 오차 | 0% | 4.3% | **0%** | 가입 주차 코호트 3개의 평균 상대 오차. 기준선은 주문 제출 기준 |
| 2. 품질 게이트 | 장애 시나리오 탐지 | 8/8 | 1/8 | **8/8** | 적시성·유일성·완전성·코드값·정합성·개인정보·참조 무결성·기준 정보 장애 주입 |
| | 오염된 소비 마트 배포 | 0건 | 7건 | **0건** | 장애를 놓쳐 소비 마트가 배포된 시나리오 수 |
| | 정상 배치 오탐 | 0건 | - | **0건** | 정상 원천에서 검사 43/43 통과 |
| 3. 리니지·문서화 | 변경 영향 분석 정밀도 | - | 13.8% | **68.8%** | 영향 대상으로 판단한 컬럼 중 실제로 값이 바뀐 컬럼 비율 |
| | 변경 영향 분석 재현율 | 100% | 100% | **100%** | 실제로 값이 바뀐 컬럼 중 영향 대상으로 판단한 비율 |
| | 검토 대상 컬럼 수 | - | 558개 | **112개** | 원천 컬럼 13개 변경에서 영향 대상으로 판단한 컬럼 합계(실제 영향 77개) |
| | 컬럼·지표 설명 완비 | 100% | - | **114/114** | 표준·소비 마트 컬럼 설명, metric view 필드·측정값 설명과 측정값 동의어 |

## 핵심 역량과 실무 경력

표준 마트·지표 정의·품질 운영·리니지·망분리 수집은 실무에서 구축·운영했고, Databricks metric view 형식의 Semantic Layer와 dbt 기반 품질 게이트·컬럼 리니지는 개인 프로젝트로 구현했습니다.

실무: 천재교과서 AI데이터플랫폼팀(2023.06–현재), 스터닝 서비스팀(2022.05–2023.06). 실무 수치는 해당 업무 측정값입니다. 이전 경력(데이터사이언스 기술코치, 고객 데이터 분석, 데이터 기반 마케팅·콘텐츠)에서도 비개발 직군이 이해하고 쓰는 데이터를 만드는 일을 해 왔습니다.

| 역량 | 실무 경력 | 실무 성과 | 개인 프로젝트 |
|---|---|---|---|
| **표준 데이터 모델·마트 설계(단일 기준 데이터)** | AWS 데이터 플랫폼 Bronze(ODS)·Silver(RAW)·Gold(SERV) 687개 테이블 모델링·운영, 미사용 원천 정리·Backfill 범위 축소. 해법 BU 6개 사업단 경영지표의 분류 체계·원천 테이블·컬럼·코드값 매핑과 상태별 집계 기준을 공통 데이터 구조로 문서화 (작업 계획부터 실무 전담) | 처리시간 31.25%·메모리 11.64%·S3 사용량 71.30% 절감 | 표준 마트 6개(계약으로 타입 고정)·소비 마트 4개, 거래일·세션·환율·취소 규칙을 표준 마트에서 한 번만 정의 |
| **지표 정의·지표 거버넌스(Semantic Layer)** | 스터닝: 마케팅·영업·CS·프로덕트 요구를 받아 AARRR 기반 지표 정의서(Metric Dictionary)로 Metric·Dimension·집계 기준 표준화, 대시보드 활용 가이드·공유 세션 운영 (그로스 지표 초안부터 최종 데이터 정의까지 주도 90%, 프로덕트 팀장·기획자와 협의, 데이터 엔지니어 1명으로 실무 전담). 천재교과서: 현업과 합의한 영업 대상자 정의를 월 배치 쿼리로 코드화 | 가입자 대비 결제 전환율 4%p·결제 건수 10% 개선 기여 | metric view 4종·측정값 15개, 일 거래대금 정답 일치율 0%→100% |
| **데이터 품질·SLA 운영(DataOps)** | Job Checker·ETL Validator 공통 검증, 테이블별 파일 수 로그, Grafana·Loki 실행 로그 대시보드와 실패 알림. 조인 결과 0건 문제의 라벨 정의·조인 쿼리 확인으로 근본 원인 규명 | 조인 0건 근본 원인 규명·원천 이력 복원, 망분리 환경 담당 원천 테이블 약 1,500개 적재 실패 0건 | 품질 게이트 장애 시나리오 탐지 1/8→8/8, 오염된 소비 마트 배포 7건→0건 |
| **메타데이터·리니지·문서화** | OpenMetadata로 Bronze·Silver·Gold 테이블과 Airflow DAG의 upstream·downstream 관계 시각화(GitLab 배포 변경 자동 반영), Glue Crawler·Data Catalog 스키마 등록 (리니지·메타데이터 모니터링 기획부터 실무 전담) | 원천 누락·변경 시 영향 범위를 카탈로그에서 바로 확인 | 컬럼 리니지 변경 영향 분석 정밀도 13.8%→68.8%(재현율 100%), 컬럼·지표 설명 114/114 |
| **파이프라인 자동화·대용량 처리** | Spark on EKS·MWAA Airflow DAG 의존성·재실행 관리, Jenkins 수집 Job·GitLab CI/CD 배포. 10만 행 분할 조회·재시도·중단 지점 재개 공통 모듈, Jupyter Lab 크론잡 수집을 Jenkins 파이프라인으로 이관 | Backfill 48→12개월 축소로 DAG Run 4→1시간, 병렬 처리 시간 약 1/3, 학습 분석 영역 S3 약 1.7TB 일·월 배치 운영 | run_all.py 한 번으로 데이터 생성→dbt 빌드·테스트→평가→문서 재현 |
| **비개발 직군·AI가 쓰는 데이터 제공** | 영업 AI 모델 5개 중 3개 담당: 고객·계약 마트 기반 학습·추론 데이터셋을 Athena 쿼리로 정의하고 월 배치 운영 쿼리로 표준화, feature drift를 KS 검정으로 진단해 특성 재선택, 고객별 순위·상위 1·3·5·10% 여부·SHAP 기여 변수를 CRM 영업 조직에 제공. 상담 메모 텍스트를 정규식으로 정형화해 영업 제외·재포함 기준 정의 | 담당 모델 실제 추론 ROC-AUC 0.5 수준 → 중도해지·만료 후 구매 0.8, 재구매 0.95 | metric view에 표시명·설명·동의어를 넣어 사람과 LLM이 같은 정의로 조회, 지표 카탈로그 자동 생성 |
| **망분리·개인정보 보호 요건** | 모든 데이터 수집 파이프라인을 망분리 환경에서 구축·운영: 개발·보안팀과 통신 경로·접속 계정 확보, 수집 컨테이너 개발·배포, 운영·버전 관리·트러블슈팅까지 전담. | 망분리 환경 담당 원천 테이블 약 1,500개 일·월 배치 수집 운영, 적재 실패 0건 | 검색어 개인정보 패턴 유입 시 배포 차단, 금융거래정보 분류(meta.classification) |

## 데이터 구조

| 계층 | 모델 | 역할 |
|---|---|---|
| 원천(표준화 계층) | 체결·주문·입출금·고객·계좌·종목 이력·환율·앱 이벤트 | 수집·표준화는 원천 담당(Financial Data DE) 영역으로 가정. 이 프로젝트는 이후 변환을 다룸 |
| staging | `stg_*` 8개 | 코드 매핑, 시각 파싱, 원천 품질 검사 |
| 표준 마트 | `dim_customer`, `dim_account`, `dim_security`(SCD2), `fct_execution`, `fct_cash_movement`, `fct_app_event` | 주제 영역별 단일 기준 데이터(Single Source of Truth). 모든 지표가 같은 정의를 참조. 컬럼 타입을 계약(contract)으로 고정 |
| 소비 마트 | `mart_trading_daily`(일, 07:00 SLA), `mart_app_activity_hourly`(시간, 매시 15분·48시간 재처리), `mart_net_deposit_daily`, `mart_signup_funnel` | 대시보드·리포트·그로스 분석 |
| Semantic Layer | metric view 4종, 측정값 15개 | 대시보드·리포트·LLM이 같은 정의로 조회 |

---

## 프로젝트 1. 계정계·거래·행동 도메인 Semantic Layer와 표준 마트

### 문제 정의
- 같은 "거래대금"을 부서마다 원천에서 따로 계산해 숫자가 달랐음(A팀·B팀 쿼리 25영업일 모두 불일치)
- 체결 취소 레코드, KST로 저장된 미국주식 체결 시각, 넥스트레이드·KRX 애프터마켓, 티커 변경, 환율 고시 시점, 내부 테스트 계정 등 증권 데이터 고유의 의미 차이가 지표를 왜곡

### 판단
- 쿼리를 하나씩 고치는 대신 의미 차이를 표준 마트에서 한 번만 해결하고, 지표는 metric view 하나로 정의해 모든 소비처가 같은 정의를 쓰도록 함
- 고객 수처럼 합산할 수 없는 지표는 소비 마트에 미리 집계하지 않고 Semantic Layer에서 조회 단위별로 계산

### 실행 (`dbt/models/standard/fct_execution.sql`, `semantic/metric_views/`)
| 의미 문제 | 해당 건수 | 표준 규칙 |
|---|---|---|
| 체결 취소 레코드 | 423 | 취소 레코드와 취소된 원 체결을 함께 제외(NOT EXISTS) |
| 미국주식 KST 날짜 ≠ 현지 거래일 | 7,313 | America/New_York 변환 후 현지 날짜(서머타임 종료 11/1 반영), 추수감사절 휴장·조기 폐장은 시장 달력 |
| 프리·애프터마켓 체결 | 5,180 | 거래소·현지 시각·적용 시작일 기준 세션 기준 정보로 판정 |
| 티커 변경 전 체결 | 67 | 종목 SCD Type 2 유효기간 조인, `security_id` 유지 |
| 내부 테스트 계정 체결 | 189 | `dim_customer.is_internal` 한 곳에서 정의, metric view 공통 filter |
| 다계좌 고객 | 947명 | 거래 고객 수는 계좌가 아니라 고객 단위 |
| 환율 기준 | - | 체결 시점 직전 고시 매매기준율(고시 구간 범위 조인) |
| 결제일 | - | 시장 영업일 기준 국내 T+2, 미국 T+1 |

metric view는 Databricks YAML 사양(version 1.1)으로 작성했고 `display_name`·`comment`·`synonyms`를 모든 측정값에 넣었습니다. `semantic/ddl/`에 Databricks 등록용 `CREATE VIEW … WITH METRICS LANGUAGE YAML` 문을 생성하고, 로컬에서는 `src/semantic_layer.py`가 같은 YAML을 SQL로 펼쳐 정답과 비교합니다.

```sql
-- Databricks 조회 예
SELECT trade_date, venue, session, MEASURE(trade_value_krw), MEASURE(trading_customers)
FROM securities.semantic.trading_metrics
GROUP BY ALL;
```

### 성과
| 지표 | 기준선 일치율 | Semantic Layer 일치율 | 기준선 평균 오차율 |
|---|---|---|---|
| 일 거래대금 | 0% | **100%** | 21.8% |
| 일 거래 고객 수 | 4% | **100%** | 6.1% |
| 일 순입금 | 18.2% | **100%** | 4.5% |
| 시간대별 활성 고객 수 | 2.2% | **100%** | 29.7% |
| 14일 첫 거래 전환율 | 0% | **100%** | 4.3% |

---

## 프로젝트 2. 마트 단위 DQ·SLA·Compliance 품질 게이트

### 문제 정의
- 기존 모니터링은 "작업 성공 + 건수 > 0"만 보아 중복 적재·코드값 추가·대사 불일치·개인정보 유입처럼 작업은 성공하는 장애를 놓침
- 미국장 마감(06:00 KST) 이후 도는 일 배치는 국내·미국 체결이 모두 들어왔는지 확인해야 07:00 SLA를 지킬 수 있음

### 판단
- 검사(audit)를 통과한 경우에만 소비 마트를 배포(publish)하는 Write-Audit-Publish 구조로 장애가 소비처로 넘어가지 않게 함
- 검사는 정합성·완전성·적시성 차원으로 나누고, 적시성은 시장 달력의 정규장 마감 시각(조기 폐장 포함) 기준으로 판단

### 실행 (`dbt/models/*/_*.yml`, `dbt/tests/`, `src/eval_quality_gate.py`)
- generic test: 유일성·필수값·허용값·값 범위·참조 무결성·개인정보 패턴(휴대전화·주민등록번호·이메일)
- singular test: 체결-결제 원장 대사, 시장별 직전 영업일 체결 적재 완료(적시성), 소비-표준 마트 대사
- 표준 마트 계약(contract): 컬럼명·타입이 바뀌면 빌드 실패
- 마트별 `meta`에 갱신 주기·SLA·소비처·데이터 분류 명시

### 성과
| 장애 시나리오(배치일 2026-11-27) | 품질 차원 | 기존 모니터링 | 품질 게이트 | 탐지한 검사 |
|---|---|---|---|---|
| 미국 체결 일부 적재 지연(KST 자정 이후분) | 적시성 | 미탐 | **탐지** | `assert_execution_freshness` |
| 체결 파티션 중복 적재 | 유일성 | 미탐 | **탐지** | `unique_stg_executions_exec_id` |
| 원천 컬럼명 변경(exec_prc) | 완전성·스키마 | 미탐 | **탐지** | `not_null_stg_executions_price` |
| 신규 매매구분 코드 유입 | 유효성(코드값) | 미탐 | **탐지** | `not_null_stg_executions_side` |
| 체결-결제 원장 대사 불일치 | 정합성 | 미탐 | **탐지** | `assert_settlement_reconciles` |
| 검색어에 개인정보 유입 | 컴플라이언스 | 미탐 | **탐지** | `no_pii_pattern_stg_app_events_search_keyword` |
| 주문 원장 파티션 누락 | 참조 무결성 | 탐지 | **탐지** | `relationships_stg_executions_order_id` |
| 거래 세션 시간 변경 미반영 | 유효성(기준 정보) | 미탐 | **탐지** | `not_null_fct_execution_session_cd` |

정상 원천에서는 검사 43/43이 통과해 오탐이 없었고, 장애 8건 모두 소비 마트 배포가 중단되었습니다.

---

## 프로젝트 3. 컬럼 리니지 기반 변경 영향 분석과 문서화

### 문제 정의
- 원천 컬럼이 바뀔 때 테이블 단위 리니지로는 하위 모델 전체가 영향 대상으로 나와 실제 영향 범위를 확인하기 어려움
- LLM이 지표를 조회하려면 사람용 문서와 같은 정의·동의어·제외 조건이 기계가 읽을 수 있는 형태로 있어야 함

### 판단
- 컬럼 의존을 투영 의존(값이 흘러가는 경로)과 행 의존(WHERE·JOIN·GROUP BY 등 행 선택)으로 나눠 계산하고, LEFT JOIN 조회 조건은 조회 테이블에서 온 컬럼에만 적용
- 영향 분석의 정답은 원천 값을 실제로 바꿔 다시 빌드한 결과로 만들어 리니지 정확도를 직접 측정

### 실행 (`src/lineage.py`, `src/eval_lineage.py`, `src/build_catalog.py`, `src/check_docs.py`)
- dbt manifest의 컴파일 SQL을 sqlglot으로 파싱해 컬럼 간 의존 627개를 계산하고 원천 컬럼 → 표준·소비 마트 컬럼 → metric view 필드·측정값까지 추적
- 지표 카탈로그(`docs/semantic_catalog.md`, `catalog.html`)를 metric view와 dbt 메타데이터에서 자동 생성. LLM 컨텍스트로 넣는 문서와 사람이 보는 화면이 같은 원천을 씀
- 문서화 게이트: 컬럼·필드·측정값 설명과 측정값 동의어가 하나라도 없으면 실패

### 성과
| 변경한 원천 컬럼 | 실제 영향 컬럼 | 테이블 리니지 판단 | 컬럼 리니지 판단 |
|---|---|---|---|
| `executions.exec_prc` | 5 | 47 | **5** |
| `fx_rate.deal_bas_r` | 4 | 40 | **4** |
| `cash_txn.txn_amt` | 6 | 29 | **6** |
| `customer.cust_tp_cd` | 20 | 76 | **28** |
| `account.acnt_tp_cd` | 2 | 61 | **2** |
| `app_events.client_ts` | 7 | 22 | **7** |
| 13개 변경 합계 | 77 | 558 (정밀도 13.8%) | **112 (정밀도 68.8%)** |

두 방식 모두 재현율 100%로 실제 영향 컬럼을 놓치지 않았습니다.

**판단 근거별 정밀도**

| 영향 판단 경로 | 영향 후보 컬럼 | 실제 영향 | 정밀도 | 해석 |
|---|---|---|---|---|
| 값 경로(SELECT 투영) | 38 | 36 | 94.7% | 원천 값이 계산식을 거쳐 그대로 흘러가는 컬럼. 확정 영향으로 우선 검토 |
| 행 조건 경로(WHERE·JOIN·GROUP BY) | 74 | 41 | 55.4% | 바뀐 값이 조건 판정을 바꿀 때만 영향이 생기는 조건부 영향 |

행 조건 경로에서 실제 값이 바뀌지 않은 컬럼은 변경 값이 조건의 경계를 넘지 않은 경우입니다. 예를 들어 `exec_tm`의 분 단위를 바꿔도 세션·거래일 경계를 넘지 않으면 체결 행 구성이 같아서 `fct_execution`의 가격·수량 같은 컬럼은 변하지 않습니다. `cust_tp_cd`로 내부 계정이 늘어도 해당 고객 행만 빠지므로 거래일·거래소 같은 그룹 키는 그룹 전체가 사라질 때만 바뀝니다. 그래서 리니지 결과를 확정 영향과 조건부 영향 두 단계로 나눠 검토 순서를 정합니다. 조건부 영향을 데이터로 확정하는 방법은 고도화 계획에 적었습니다.

---

## 기술 선택 근거

**원칙**: 이 프로젝트는 Databricks에서 실행하지 않았고, 모든 구현과 검증은 로컬(dbt + DuckDB)에서 했습니다. 검토자가 계정 없이 `python run_all.py` 한 번으로 같은 결과를 재현할 수 있어야 하고, 넥스트증권 운영 환경(Databricks)으로 옮길 때 모델과 지표 정의를 다시 쓰지 않아야 한다는 두 기준으로 기술을 골랐습니다. 오른쪽 열은 실행 검증 전의 전환 설계입니다.

| 구성 요소 | 선택 | 선택 근거 | Databricks 전환 설계(미실행) |
|---|---|---|---|
| 변환·모델링 | dbt-core + dbt-duckdb | 모델·테스트·문서·리니지를 한 저장소에서 버전 관리. 계약(contract)으로 표준 마트 컬럼 타입 고정 | [dbt-databricks](https://docs.getdbt.com/docs/core/connect-data-platform/databricks-setup) 어댑터로 같은 모델 실행. 함수 차이는 `adapter.dispatch` 매크로로 분리(`dbt/macros/cross_db.sql`) |
| Semantic Layer | [Unity Catalog metric view](https://docs.databricks.com/aws/en/uc-semantics/metric-views/) YAML(사양 1.1) + 로컬 컴파일러 | Databricks의 지표 정의 형식. `display_name`·`comment`·`synonyms` 등 에이전트 메타데이터를 Genie·AI/BI 대시보드가 읽음 | `semantic/ddl/*.sql` 실행 후 `MEASURE()`로 조회 |
| 품질 게이트 | dbt data tests + singular test + Write-Audit-Publish | 검사 실패 시 소비 마트를 배포하지 않는 구조를 로컬에서 재현. 규칙이 SQL로 남아 리뷰 가능 | [Lakeflow 파이프라인 expectations](https://docs.databricks.com/aws/en/ldp/expectations), Databricks Jobs 작업 의존성 |
| 저장·실행 엔진 | DuckDB + Parquet(Hive 파티션) | 계정·클러스터 없이 pip 설치만으로 재현. [Databricks Free Edition](https://learn.microsoft.com/azure/databricks/getting-started/free-edition-limitations)은 계정이 필요하고 비상업 용도·자원 제한이 있어 재현 수단으로 쓰지 않음 | Delta Lake 테이블 + Databricks SQL 웨어하우스 |
| 컬럼 리니지 | sqlglot + dbt manifest | 컴파일된 SQL로 컬럼 의존을 계산하고 변경 주입으로 정확도를 직접 측정 | Unity Catalog 자동 컬럼 리니지(시스템 테이블)와 대조 |
| 문서화 | dbt docs(정적 HTML) + 지표 카탈로그 마크다운 | 사람이 보는 화면과 LLM 컨텍스트 문서를 같은 메타데이터에서 생성 | Unity Catalog 테이블·컬럼 comment, 태그 |

## 개인정보·금융거래정보 처리 기준

| 항목 | 구현 | 근거 |
|---|---|---|
| 식별자 가명 | 고객번호·계좌번호는 합성 가명값만 사용, 이름·주민등록번호·연락처 컬럼 없음 | 개인정보 보호법 제28조의2, 금융분야 가명·익명처리 안내서 |
| 자유 입력 텍스트 | 검색어에 휴대전화·주민등록번호·이메일 패턴이 있으면 품질 게이트 실패, 소비 마트 미배포 | 개인정보 보호법 제29조(안전조치) |
| 금융거래정보 분류 | 표준 마트 `meta.classification`에 금융거래정보·개인신용정보(가명) 표기 | 금융실명법 제4조, 신용정보법 |
| 접근 통제(운영 전환 시) | 분류 태그 기준 Unity Catalog 열 마스킹·행 필터, 소비 마트 단위 권한 | 전자금융감독규정 |

## 고도화 계획

| 영역 | 계획 |
|---|---|
| 준실시간 마트 | 체결·앱 이벤트를 Structured Streaming(Lakeflow) 증분 처리로 전환. 정정·취소 체결은 원 체결번호(exec_no) 기준 MERGE로 반영하고, 스트리밍 상태는 48시간 워터마크까지만 유지해 상태 저장 비용을 제한. 워터마크를 넘긴 지연 도착분은 T+1 일 배치 대사로 확정값을 보정 |
| 대용량 처리 | 장중 체결·MTS 로그 증가에 대비해 Delta 테이블을 거래일 파티션과 종목·고객 Liquid Clustering으로 구성하고, 대형주·지수 ETF 쏠림(skew)은 AQE skew join과 키 분산(salting)으로 처리. dbt incremental(merge) 모델로 당일·지연 도착 구간만 재처리 |
| 조건부 영향 판정 | 행 조건 경로로 나온 영향 후보는 변경 전후 값을 WHERE·JOIN 조건에 대입해 행 포함 여부가 실제로 바뀌는지, GROUP BY 키는 그룹이 생기거나 사라지는지 데이터로 확인해 검토 대상을 확정 영향만으로 축소 |
| 투자정보 도메인 | 종목 마스터·분류체계·식별자(ISIN·FIGI)를 참조하는 공시·재무·뉴스 마트, 기업 이벤트(액면분할·티커 변경) 이력 반영 |
| 데이터 계약 | 원천 팀과 스키마·코드값·적재 시각을 계약(YAML)으로 합의하고, 변경 시 CI에서 영향 컬럼·지표를 자동 안내 |
| 시세 라이선스 | 시세·지수 데이터를 추가할 때 [코스콤 시세정보 이용 정책](https://data.krx.co.kr/inc/datasale/Market%20Data%20Usage%20Polices_ko.pdf)의 이용 범위(내부 이용·가입자 제공·비조회형 이용)를 태그로 관리하고 서비스 마트 노출 여부를 게이트로 검사 |
| LLM 조회 평가 | 실제 업무 질문 평가셋으로 metric view 기반 Text-to-SQL 정확도와 동의어 커버리지를 정기 측정 |

## 실행

검토 목적에 따라 두 가지 방법이 있습니다. 결과 화면만 보려면 1번, 데이터 생성부터 지표 측정까지 직접 재현하려면 2번을 실행합니다.

### 1. 대시보드·지표 카탈로그·dbt 문서 보기 (설치 없음)

Python만 있으면 됩니다(패키지 설치 불필요). 실행하면 로컬 서버가 뜨고 대시보드가 브라우저에서 자동으로 열립니다.

**Windows**

```bash
git clone https://github.com/journey101/securities-semantic-data-platform.git
cd securities-semantic-data-platform
python serve.py
```

**macOS·Linux**

```bash
git clone https://github.com/journey101/securities-semantic-data-platform.git
cd securities-semantic-data-platform
python3 serve.py
```

터미널에 출력되는 주소로 접속합니다. 8000 포트가 사용 중이면 다음 빈 포트(8001, 8002…)로 자동으로 바뀝니다.

```
증권 데이터 Semantic Layer 로컬 서버
  대시보드      : http://127.0.0.1:8000/
  지표 카탈로그 : http://127.0.0.1:8000/catalog.html
  dbt 문서      : http://127.0.0.1:8000/dbt-docs.html
  종료          : Ctrl + C
```

- 브라우저 자동 열기를 끄려면 `--no-browser`, 포트를 지정하려면 `--port 8080`
- 서버 없이 `index.html`, `catalog.html` 파일을 브라우저로 직접 열어도 동작합니다.

### 2. 파이프라인 재현

**준비**: Python 3.11 이상(3.13에서 검증). 별도 데이터베이스·클라우드 계정·폰트 설치가 필요 없습니다(DuckDB는 pip 패키지로 함께 설치).

**Windows (PowerShell·명령 프롬프트)**

```bash
cd securities-semantic-data-platform
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python run_all.py
```

**macOS·Linux**

```bash
cd securities-semantic-data-platform
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 run_all.py
```

**실행 단계와 소요 시간**

`run_all.py`는 시장 달력 생성 → 합성 원천 데이터 생성 → dbt build(모델·품질 검사) → dbt 문서 → 문서화 게이트·컬럼 리니지 → 지표 카탈로그 → 평가 3종 → 대시보드 생성 순서로 실행하고 단계별 진행 상황을 출력합니다. 2코어 환경 기준 전체 약 4분이 걸리며, 대부분은 장애 시나리오 9개와 원천 컬럼 변경 13개를 각각 다시 빌드하는 평가 단계입니다. 같은 시드(20261214)로 생성하므로 실행할 때마다 같은 지표가 나옵니다.

**결과물 위치**

| 경로 | 내용 |
|---|---|
| `data/bronze/` | 합성 원천 데이터(Parquet, 거래일 파티션) |
| `data/truth/` | 지표 정답값(평가 기준) |
| `data/warehouse.duckdb` | staging·표준·소비 마트 |
| `reports/kpi.json` | 프로젝트 목표 지표(기준선 vs 개선) |
| `reports/p1_semantic_eval.json`, `p2_quality_gate.json`, `p3_lineage_eval.json` | 프로젝트 1·2·3 평가 결과 |
| `index.html`, `catalog.html`, `dbt-docs.html` | 새로 생성된 대시보드·지표 카탈로그·dbt 문서 |

재현이 끝나면 `python serve.py`(macOS·Linux는 `python3 serve.py`)로 새로 만든 화면을 바로 볼 수 있습니다.

## 코드 구성

| 경로 | 내용 |
|---|---|
| `src/gen_data.py`, `src/gen_calendar.py` | 합성 원천 데이터·정답 지표, 시장 달력·세션·코드 기준 정보 |
| `dbt/models/staging`, `standard`, `consumption` | staging 8개, 표준 마트 6개, 소비 마트 4개와 검사·문서 YAML |
| `dbt/tests/` | 체결-결제 대사, 적시성, 소비-표준 대사 |
| `dbt/macros/` | DuckDB·Databricks 함수 차이 분리, 값 범위·개인정보 패턴 검사 |
| `semantic/metric_views/`, `semantic/ddl/` | metric view YAML 4종, Databricks 등록 DDL |
| `baseline/` | 비교용 부서별 원천 직접 조회 쿼리 |
| `src/semantic_layer.py` | metric view YAML → SQL 컴파일러 |
| `src/eval_semantic.py`, `eval_quality_gate.py`, `eval_lineage.py` | 프로젝트 1·2·3 평가 |
| `src/lineage.py`, `build_catalog.py`, `check_docs.py` | 컬럼 리니지, 지표 카탈로그, 문서화 게이트 |
| `reports/` | 평가 결과(JSON), 리니지 |
| `run_all.py`, `serve.py` | 전체 재현 실행, 결과 화면 로컬 서버(표준 라이브러리만 사용) |
