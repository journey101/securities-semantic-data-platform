"""평가 결과(reports/*.json)로 GitHub Pages용 대시보드(index.html)와 지표 카탈로그(catalog.html)를 만든다."""
from __future__ import annotations

import html
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "reports"


def load(name):
    return json.loads((R / name).read_text())


def pct(x, digits=1):
    return f"{x * 100:.{digits}f}%"


def esc(s):
    return html.escape(str(s))


CSS = """
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#10131a);--ink:light-dark(#14171f,#e8ebf2);--mute:light-dark(#555d6e,#9aa3b5);
--zone:light-dark(#f2f5fa,#171c26);--line:light-dark(#d9dfe9,#2a3140);--accent:light-dark(#0b5fff,#6f9dff);--ok:light-dark(#0b7a3e,#4cc38a);--bad:light-dark(#c62828,#ff7b72);
--s1:light-dark(#257de0,#338ced);--s2:light-dark(#f47230,#e76624);--s3:light-dark(#6a4ce2,#9887ef)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:15.5px/1.65 "Pretendard","Noto Sans KR",system-ui,-apple-system,sans-serif}
h1,h2,h3{line-height:1.25;margin:0}
h1{font-size:clamp(28px,4vw,42px);letter-spacing:-.01em}
h2{font-size:clamp(22px,2.6vw,28px);margin:0 0 10px}
h3{font-size:17px;margin:18px 0 6px}
p{margin:0 0 10px;max-width:78ch}
a{color:var(--accent)}
.band{padding:clamp(26px,4vw,48px) max(5vw,16px);border-bottom:1px solid var(--line)}
.wrap{max-width:1180px;margin:0 auto}
.hero{background:var(--zone)}
.sub{color:var(--mute);margin-top:8px}
.nav{display:flex;flex-wrap:wrap;gap:6px 16px;margin-top:16px;font-size:14px}
.figs{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:1px;background:var(--line);border:1px solid var(--line);margin-top:22px}
.fig{background:var(--bg);padding:14px 16px}
.fig b{display:block;font-size:clamp(22px,2.6vw,28px);line-height:1.2;color:var(--accent)}
.fig span{font-size:13px;color:var(--mute)}
table{border-collapse:collapse;width:100%;font-size:14px;margin:8px 0 14px}
th,td{text-align:left;padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--mute);font-weight:600;font-size:13px}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
.scroll{overflow-x:auto}
.ok{color:var(--ok);font-weight:600}.bad{color:var(--bad);font-weight:600}
.note{font-size:13px;color:var(--mute)}
ul{margin:4px 0 10px;padding-left:20px}
code,pre{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:13px}
pre{background:var(--zone);padding:12px;border-radius:6px;overflow-x:auto}
.flow{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin-top:12px}
.step{background:var(--zone);border-top:3px solid var(--accent);padding:12px;font-size:14px}
.step b{display:block;margin-bottom:4px}
.chart{margin-top:10px}
.legend{display:flex;gap:16px;flex-wrap:wrap;font-size:13px;color:var(--mute)}
.legend i{display:inline-block;width:18px;height:3px;border-radius:2px;vertical-align:middle;margin-right:6px}
svg text{fill:var(--mute);font-size:12px}
.tip{position:fixed;pointer-events:none;background:var(--bg);border:1px solid var(--line);padding:6px 9px;font-size:12.5px;border-radius:6px;display:none;box-shadow:0 2px 10px rgba(0,0,0,.12)}
select,input{font:inherit;padding:6px 8px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--ink);max-width:100%}
.pill{display:inline-block;padding:1px 8px;margin:2px 4px 2px 0;border-radius:999px;background:var(--zone);font-size:12.5px}
.card{border:1px solid var(--line);border-radius:8px;padding:14px 16px;margin:10px 0}
"""


def chart_svg(c):
    w, h, pl, pr, pt, pb = 900, 300, 56, 90, 16, 34
    series = [("정답 = Semantic Layer", c["truth"], "var(--s1)"), ("A팀 쿼리", c["team_a"], "var(--s2)"),
              ("B팀 쿼리", c["team_b"], "var(--s3)")]
    vals = [v for _, s, _ in series for v in s if v is not None]
    vmax = max(vals) * 1.08
    n = len(c["dates"])
    x = lambda i: pl + (w - pl - pr) * i / (n - 1)
    y = lambda v: pt + (h - pt - pb) * (1 - v / vmax)
    out = [f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="일 거래대금 정답과 부서별 쿼리 비교">']
    for k in range(5):
        v = vmax * k / 4
        out.append(f'<line x1="{pl}" x2="{w - pr}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="var(--line)" stroke-width="1"/>'
                   f'<text x="{pl - 8}" y="{y(v) + 4:.1f}" text-anchor="end">{v:.0f}</text>')
    for i in range(0, n, 5):
        out.append(f'<text x="{x(i):.1f}" y="{h - 10}" text-anchor="middle">{c["dates"][i][5:]}</text>')
    for name, s, col in series:
        pts = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(s) if v is not None)
        out.append(f'<polyline fill="none" stroke="{col}" stroke-width="2" points="{pts}"/>')
        out.append(f'<text x="{x(n - 1) + 8:.1f}" y="{y(s[-1]) + 4:.1f}" style="fill:var(--ink)">{name.split(" =")[0]}</text>')
    for i in range(n):
        out.append(f'<rect x="{x(i) - (w - pl - pr) / (2 * (n - 1)):.1f}" y="{pt}" width="{(w - pl - pr) / (n - 1):.1f}" height="{h - pt - pb}" fill="transparent" '
                   f'data-tip="{c["dates"][i]}<br>정답 {c["truth"][i]:.2f}억 · A팀 {c["team_a"][i]:.2f}억 · B팀 {c["team_b"][i]:.2f}억"/>')
    out.append("</svg>")
    legend = "".join(f'<span><i style="background:{col}"></i>{esc(name)}</span>' for name, _, col in series)
    return f'<div class="chart"><div class="legend">{legend}</div>{"".join(out)}<p class="note">단위: 억원. 정답과 Semantic Layer 결과는 25영업일 모두 일치해 한 선으로 겹칩니다.</p></div>'


SOURCES = [
    ("넥스트증권 테크본부 소개", "https://nextsecurities.career.greetinghr.com/ko/art1ex7",
     "데이터 레이크하우스 기반 데이터 인텔리전스 플랫폼, 텍스트 질문을 SQL·리포트로 바꾸는 대화형 인터페이스, 셀프서비스 BI. 리서치·리스크·컴플라이언스·CS·운영 직군의 직접 활용. (넥스트증권 플랫폼 기술은 Databricks 레이크하우스, DAE 채용 공고 기준)",
     "LLM과 비개발 직군이 같은 정의로 조회하는 지표 정의(Semantic Layer)와 문서화", "1, 3"),
    ("뉴스핌, 2026.07.20", "https://www.newspim.com/news/view/20260720000455",
     "AI 데이터플랫폼팀과 서비스플랫폼팀을 통합한 AI 데이터본부 신설, 차세대 MTS 준비", "제품·서비스 데이터를 분석·서빙 양쪽에서 쓰는 표준 마트", "1"),
    ("뉴데일리, 2026.10.22", "https://biz.newdaily.co.kr/site/data/html/2026/10/22/2026102200055.html",
     "미국주식 오픈API(시세·계좌·거래내역·주문) 우선 공개, AI가 시장 데이터·기업 정보·뉴스를 해석하는 영상 콘텐츠, 콘텐츠 신뢰·안전(T&S) 조직",
     "미국주식 거래일·서머타임·환율 기준 통일, 콘텐츠·행동 로그 품질 관리", "1, 2"),
    ("CEO스코어데일리, 2026.09.14", "https://www.ceoscoredaily.com/page/view/2026091415472676914",
     "KRX 애프터마켓(16~20시) 도입, 넥스트레이드 애프터마켓 15:40 개장, 증권사 SOR로 거래소 간 주문 배분",
     "거래소·세션 구분이 늘어난 체결 데이터의 세션 기준 정보 관리와 변경 탐지", "1, 2"),
    ("코스콤 시세정보 이용 정책", "https://data.krx.co.kr/inc/datasale/Market%20Data%20Usage%20Polices_ko.pdf",
     "시세 정보의 재배포·비조회형 이용은 계약 범위와 사전 신고 기준을 따름", "데이터 라이선스 범위를 마트 메타데이터로 관리(고도화 계획)", "고도화"),
]

TECH = [
    ("변환·모델링", "dbt-core + dbt-duckdb", "JD 선호 요건의 변환 프레임워크. 모델·테스트·문서·리니지를 한 저장소에서 버전 관리. 계약(contract)으로 표준 마트 컬럼 타입 고정",
     "dbt-databricks 어댑터로 같은 모델 실행. 함수 차이는 adapter.dispatch 매크로로 분리(macros/cross_db.sql)"),
    ("Semantic Layer", "Unity Catalog metric view YAML(사양 1.1) + 로컬 컴파일러", "Databricks의 지표 정의 표준 형식. display_name·comment·synonyms 등 에이전트 메타데이터를 Genie·AI/BI가 그대로 읽음",
     "semantic/ddl/*.sql의 CREATE VIEW … WITH METRICS LANGUAGE YAML 실행, MEASURE()로 조회"),
    ("품질 게이트", "dbt data tests + 단일 테스트(대사·적시성) + Write-Audit-Publish", "검사 실패 시 소비 마트를 배포하지 않는 구조를 로컬에서 재현. 규칙을 SQL로 남겨 리뷰 가능",
     "Lakeflow 파이프라인 expectations, Databricks Jobs 작업 의존성으로 게이트 연결"),
    ("저장·실행 엔진", "DuckDB + Parquet(Hive 파티션)", "검토자가 계정·클러스터 없이 pip 설치만으로 같은 결과를 재현. Databricks Free Edition은 계정이 필요하고 비상업 용도·자원 제한이 있어 재현 수단으로 쓰지 않음",
     "Delta Lake 테이블 + Databricks SQL 웨어하우스"),
    ("컬럼 리니지", "sqlglot + dbt manifest", "컴파일된 SQL을 파싱해 컬럼 단위 의존을 계산. 변경 주입으로 정확도를 직접 측정할 수 있음",
     "Unity Catalog 자동 컬럼 리니지(시스템 테이블)와 비교·보완"),
    ("문서화", "dbt docs(정적 HTML) + 지표 카탈로그 마크다운", "사람이 읽는 화면과 LLM 컨텍스트로 넣는 문서를 같은 메타데이터에서 생성",
     "Unity Catalog 테이블·컬럼 comment, 태그"),
]

PRIVACY = [
    ("식별자 가명", "고객번호·계좌번호는 합성 가명값만 사용, 이름·주민등록번호·연락처 컬럼 없음", "개인정보 보호법 제28조의2, 금융분야 가명·익명처리 안내서"),
    ("자유 입력 텍스트", "검색어에 휴대전화·주민등록번호·이메일 패턴이 있으면 품질 게이트 실패, 소비 마트 미배포", "개인정보 보호법 제29조(안전조치)"),
    ("금융거래정보 분류", "표준 마트 meta.classification에 금융거래정보·개인신용정보(가명) 표기", "금융실명법 제4조, 신용정보법"),
    ("접근 통제(운영 전환 시)", "분류 태그 기준 Unity Catalog 열 마스킹·행 필터, 소비 마트 단위 권한", "전자금융감독규정"),
]

ROADMAP = [
    ("준실시간 마트", "체결·앱 이벤트를 Structured Streaming(Lakeflow) 증분 처리로 전환. 정정·취소 체결은 원 체결번호(exec_no) 기준 MERGE로 반영하고, 스트리밍 상태는 48시간 워터마크까지만 유지해 상태 저장 비용을 제한. 워터마크를 넘긴 지연 도착분은 T+1 일 배치 대사로 확정값을 보정"),
    ("대용량 처리", "장중 체결·MTS 로그 증가에 대비해 Delta 테이블을 거래일 파티션과 종목·고객 Liquid Clustering으로 구성하고, 대형주·지수 ETF 쏠림(skew)은 AQE skew join과 키 분산(salting)으로 처리. dbt incremental(merge) 모델로 당일·지연 도착 구간만 재처리"),
    ("조건부 영향 판정", "행 조건 경로로 나온 영향 후보는 변경 전후 값을 WHERE·JOIN 조건에 대입해 행 포함 여부가 실제로 바뀌는지, GROUP BY 키는 그룹이 생기거나 사라지는지 데이터로 확인해 검토 대상을 확정 영향만으로 축소"),
    ("투자정보 도메인", "종목 마스터·분류체계·식별자(ISIN·FIGI)를 참조하는 공시·재무·뉴스 마트, 기업 이벤트(액면분할·티커 변경) 이력 반영"),
    ("데이터 계약", "원천 팀과 스키마·코드값·적재 시각을 계약(YAML)으로 합의하고 변경 시 CI에서 영향 컬럼·지표를 자동 코멘트"),
    ("시세 라이선스", "시세·지수 데이터를 추가할 때 계약 범위(내부 이용·가입자 제공·비조회형 이용)를 태그로 관리하고 서비스 마트 노출 여부를 게이트로 검사"),
    ("LLM 조회 평가", "실제 업무 질문 평가셋으로 metric view 기반 Text-to-SQL 정확도와 동의어 커버리지를 정기 측정"),
]


CAREER = [('표준 데이터 모델·마트 설계(단일 기준 데이터)', 'AWS 데이터 플랫폼 Bronze(ODS)·Silver(RAW)·Gold(SERV) 687개 테이블 모델링·운영, 미사용 원천 정리·Backfill 범위 축소. 해법 BU 6개 사업단 경영지표의 분류 체계·원천 테이블·컬럼·코드값 매핑과 상태별 집계 기준을 공통 데이터 구조로 문서화 (작업 계획부터 실무 전담)', '처리시간 31.25%·메모리 11.64%·S3 사용량 71.30% 절감', '표준 마트 6개(계약으로 타입 고정)·소비 마트 4개, 거래일·세션·환율·취소 규칙을 표준 마트에서 한 번만 정의'), ('지표 정의·지표 거버넌스(Semantic Layer)', '스터닝: 마케팅·영업·CS·프로덕트 요구를 받아 AARRR 기반 지표 정의서(Metric Dictionary)로 Metric·Dimension·집계 기준 표준화, 대시보드 활용 가이드·공유 세션 운영 (그로스 지표 초안부터 최종 데이터 정의까지 주도 90%, 프로덕트 팀장·기획자와 협의, 데이터 엔지니어 1명으로 실무 전담). 천재교과서: 현업과 합의한 영업 대상자 정의를 월 배치 쿼리로 코드화', '가입자 대비 결제 전환율 4%p·결제 건수 10% 개선 기여', 'metric view 4종·측정값 15개, 일 거래대금 정답 일치율 0%→100%'), ('데이터 품질·SLA 운영(DataOps)', 'Job Checker·ETL Validator 공통 검증, 테이블별 파일 수 로그, Grafana·Loki 실행 로그 대시보드와 실패 알림. 조인 결과 0건 문제의 라벨 정의·조인 쿼리 확인으로 근본 원인 규명', '조인 0건 근본 원인 규명·원천 이력 복원, 망분리 환경 담당 원천 테이블 약 1,500개 적재 실패 0건', '품질 게이트 장애 시나리오 탐지 1/8→8/8, 오염된 소비 마트 배포 7건→0건'), ('메타데이터·리니지·문서화', 'OpenMetadata로 Bronze·Silver·Gold 테이블과 Airflow DAG의 upstream·downstream 관계 시각화(GitLab 배포 변경 자동 반영), Glue Crawler·Data Catalog 스키마 등록 (리니지·메타데이터 모니터링 기획부터 실무 전담)', '원천 누락·변경 시 영향 범위를 카탈로그에서 바로 확인', '컬럼 리니지 변경 영향 분석 정밀도 13.8%→68.8%(재현율 100%), 컬럼·지표 설명 114/114'), ('파이프라인 자동화·대용량 처리', 'Spark on EKS·MWAA Airflow DAG 의존성·재실행 관리, Jenkins 수집 Job·GitLab CI/CD 배포. 10만 행 분할 조회·재시도·중단 지점 재개 공통 모듈, Jupyter Lab 크론잡 수집을 Jenkins 파이프라인으로 이관', 'Backfill 48→12개월 축소로 DAG Run 4→1시간, 병렬 처리 시간 약 1/3, 학습 분석 영역 S3 약 1.7TB 일·월 배치 운영', 'run_all.py 한 번으로 데이터 생성→dbt 빌드·테스트→평가→문서 재현'), ('비개발 직군·AI가 쓰는 데이터 제공', '영업 AI 모델 5개 중 3개 담당: 고객·계약 마트 기반 학습·추론 데이터셋을 Athena 쿼리로 정의하고 월 배치 운영 쿼리로 표준화, feature drift를 KS 검정으로 진단해 특성 재선택, 고객별 순위·상위 1·3·5·10% 여부·SHAP 기여 변수를 CRM 영업 조직에 제공. 상담 메모 텍스트를 정규식으로 정형화해 영업 제외·재포함 기준 정의', '담당 모델 실제 추론 ROC-AUC 0.5 수준 → 중도해지·만료 후 구매 0.8, 재구매 0.95', 'metric view에 표시명·설명·동의어를 넣어 사람과 LLM이 같은 정의로 조회, 지표 카탈로그 자동 생성'), ('망분리·개인정보 보호 요건', '모든 데이터 수집 파이프라인을 망분리 환경에서 구축·운영: 개발·보안팀과 통신 경로·접속 계정 확보, 수집 컨테이너 개발·배포, 운영·버전 관리·트러블슈팅까지 전담.', '망분리 환경 담당 원천 테이블 약 1,500개 일·월 배치 수집 운영, 적재 실패 0건', '검색어 개인정보 패턴 유입 시 배포 차단, 금융거래정보 분류(meta.classification)')]
CAREER_INTRO = '표준 마트·지표 정의·품질 운영·리니지·망분리 수집은 실무에서 구축·운영했고, Databricks metric view 형식의 Semantic Layer와 dbt 기반 품질 게이트·컬럼 리니지는 개인 프로젝트로 구현했습니다.'
CAREER_NOTE = '실무: 천재교과서 AI데이터플랫폼팀(2023.06–현재), 스터닝 서비스팀(2022.05–2023.06). 실무 수치는 해당 업무 측정값입니다. 이전 경력(데이터사이언스 기술코치, 고객 데이터 분석, 데이터 기반 마케팅·콘텐츠)에서도 비개발 직군이 이해하고 쓰는 데이터를 만드는 일을 해 왔습니다.'

def build_index(p1, p2, p3, doc, stats, cat):
    g = p2["summary"]
    s3 = p3["summary"]
    lines = []
    a = lines.append
    a(f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
      f'<title>증권 데이터 Semantic Layer·표준 마트 플랫폼</title><style>{CSS}</style></head><body>')
    a('<div class="tip" id="tip"></div>')
    a('<section class="band hero"><div class="wrap">')
    a('<p class="note">김현재 · Data Analytics Engineer · 개인 프로젝트(기획·개발 전담, 2026.12) · 합성 데이터</p>')
    a('<h1>증권 계정계·거래·행동 데이터 Semantic Layer와 표준 마트</h1>')
    a('<p class="sub">국내(KRX·넥스트레이드)·미국 주식 체결, 입출금, MTS 앱 행동 데이터를 표준 영역·소비 영역 마트로 설계하고, '
      'Unity Catalog metric view 형식의 의미 계층과 마트 단위 품질 게이트, 컬럼 단위 리니지로 운영했습니다.</p>')
    a('<div class="figs">'
      f'<div class="fig"><b>{pct(p1["trade_value_krw"]["baseline_a"]["match_rate"],0)} → {pct(p1["trade_value_krw"]["semantic"]["match_rate"],0)}</b><span>일 거래대금 정답 일치율(부서 쿼리 → Semantic Layer)</span></div>'
      f'<div class="fig"><b>{g["baseline_detected"]}/{g["incidents"]} → {g["gate_detected"]}/{g["incidents"]}</b><span>장애 시나리오 탐지(기존 모니터링 → 품질 게이트)</span></div>'
      f'<div class="fig"><b>{g["baseline_published_bad"]}건 → {g["gate_published_bad"]}건</b><span>오염된 소비 마트 배포</span></div>'
      f'<div class="fig"><b>{pct(s3["table"]["precision"])} → {pct(s3["column"]["precision"])}</b><span>변경 영향 분석 정밀도(테이블 → 컬럼 리니지), 재현율 {pct(s3["column"]["recall"],0)}</span></div>'
      f'<div class="fig"><b>{doc["documented"]}/{doc["items"]}</b><span>컬럼·지표 설명 완비(문서화 게이트)</span></div>'
      '</div>')
    a('<div class="nav"><a href="#bg">프로젝트 배경</a><a href="#kpi">목표 지표</a><a href="#career">실무 경력</a><a href="#arch">구조</a><a href="#p1">1. Semantic Layer</a>'
      '<a href="#p2">2. 품질 게이트</a><a href="#p3">3. 리니지·문서화</a><a href="#tech">기술 선택 근거</a><a href="#run">실행</a><a href="catalog.html">지표 카탈로그</a>'
      '<a href="dbt-docs.html">dbt 문서</a><a href="https://github.com/journey101/securities-semantic-data-platform">코드</a></div>')
    a('</div></section>')

    # 배경
    a('<section class="band" id="bg"><div class="wrap"><h2>프로젝트 배경</h2>'
      '<p>넥스트증권이 공개한 플랫폼·서비스 방향에서 데이터 과제를 정하고, 그 과제를 합성 데이터로 재현했습니다.</p>'
      '<div class="scroll"><table><tr><th>공개 자료</th><th>내용</th><th>데이터 과제</th><th>프로젝트</th></tr>')
    for t, u, c, task, pj in SOURCES:
        a(f'<tr><td><a href="{u}">{esc(t)}</a></td><td>{esc(c)}</td><td>{esc(task)}</td><td>{pj}</td></tr>')
    a('</table></div>')
    a(f'<p class="note">합성 데이터: 고객 {stats["customers"]:,}명(내부 테스트 {stats["internal_customers"]}명), 계좌 {stats["accounts"]:,}개'
      f'(다계좌 고객 {stats["multi_account_customers"]:,}명), 주문 {stats["orders"]:,}건, 체결 {stats["executions"]:,}건(미국 {stats["us_executions"]:,}건, 취소 레코드 {stats["exec_cancel_rows"]}건), '
      f'입출금·결제 {stats["cash_txn"]:,}건, 앱 이벤트 {stats["app_events"]:,}건(재전송 중복 {stats["app_event_duplicates"]:,}건, 1시간 이상 지연 도착 {stats["app_event_late"]:,}건), 기간 {stats["period"]}.</p>')
    a('</div></section>')

    # 목표 지표
    a('<section class="band" id="kpi"><div class="wrap"><h2>프로젝트 목표 지표</h2><div class="scroll"><table>'
      '<tr><th>프로젝트</th><th>지표</th><th>목표</th><th class="num">기준선</th><th class="num">결과</th><th>정의·수식</th></tr>')
    rows = [
        ("1. Semantic Layer", "일 거래대금 정답 일치율", "100%", pct(p1["trade_value_krw"]["baseline_a"]["match_rate"], 0), pct(p1["trade_value_krw"]["semantic"]["match_rate"], 0),
         "정답과 상대 오차 0.01% 이내인 영업일 비율(25영업일). 기준선은 부서별 원천 직접 조회 쿼리"),
        ("", "일 거래대금 평균 오차율", "0%", pct(p1["trade_value_krw"]["baseline_a"]["mape"]), pct(p1["trade_value_krw"]["semantic"]["mape"]), "|값 − 정답| ÷ 정답의 영업일 평균"),
        ("", "일 거래 고객 수 정답 일치율", "100%", pct(p1["trading_customers"]["baseline_a"]["match_rate"], 0), pct(p1["trading_customers"]["semantic"]["match_rate"], 0), "고객 단위, 취소 체결·내부 계정 제외, 현지 거래일"),
        ("", "일 순입금 정답 일치율", "100%", pct(p1["net_deposit_krw"]["baseline_a"]["match_rate"], 0), pct(p1["net_deposit_krw"]["semantic"]["match_rate"], 0), "입금 − 입금 정정 − 출금, 33일"),
        ("", "시간대별 활성 고객 수 정답 일치율", "100%", pct(p1["active_customers_hourly"]["baseline_a"]["match_rate"], 1), pct(p1["active_customers_hourly"]["semantic"]["match_rate"], 0), "발생 시각 기준 1시간 단위, 788시간"),
        ("", "14일 첫 거래 전환율 오차", "0%p", pct(p1["first_trade_rate_14d"]["baseline_a"]["mape"]), pct(p1["first_trade_rate_14d"]["semantic"]["mape"]), "가입 주차 코호트 3개 평균 상대 오차. 기준선은 주문 제출 기준"),
        ("2. 품질 게이트", "장애 시나리오 탐지", f'{g["incidents"]}/{g["incidents"]}', f'{g["baseline_detected"]}/{g["incidents"]}', f'{g["gate_detected"]}/{g["incidents"]}', "적시성·유일성·완전성·코드값·정합성·개인정보·참조 무결성·기준 정보 장애 8종 주입. 기준선은 작업 성공 + 파티션 건수 > 0"),
        ("", "오염된 소비 마트 배포", "0건", f'{g["baseline_published_bad"]}건', f'{g["gate_published_bad"]}건', "장애를 놓쳐 소비 마트가 배포된 시나리오 수"),
        ("", "정상 배치 오탐", "0건", "-", f'{g["clean_false_alarm"]}건', f'정상 원천에서 검사 {g["clean_tests"]} 통과'),
        ("3. 리니지·문서화", "변경 영향 분석 정밀도", "높을수록 좋음", pct(s3["table"]["precision"]), pct(s3["column"]["precision"]), "영향 대상으로 판단한 컬럼 중 실제 값이 바뀐 컬럼 비율. 원천 컬럼 13개에 변경 주입 후 재빌드해 정답 산출"),
        ("", "변경 영향 분석 재현율", "100%", pct(s3["table"]["recall"], 0), pct(s3["column"]["recall"], 0), "실제 값이 바뀐 컬럼 중 영향 대상으로 판단한 비율. 놓치면 장애 전파"),
        ("", "검토 대상 컬럼 수", "-", f'{s3["table"]["predicted"]}개', f'{s3["column"]["predicted"]}개', "13개 변경에서 영향 대상으로 판단한 컬럼 합계(실제 영향 77개)"),
        ("", "컬럼·지표 설명 완비", "100%", "-", f'{doc["documented"]}/{doc["items"]}', "표준·소비 마트 컬럼 설명, metric view 필드·측정값 설명과 측정값 동의어"),
    ]
    for r in rows:
        a(f'<tr><td>{esc(r[0])}</td><td>{esc(r[1])}</td><td>{esc(r[2])}</td><td class="num">{esc(r[3])}</td><td class="num"><b>{esc(r[4])}</b></td><td class="note">{esc(r[5])}</td></tr>')
    a('</table></div></div></section>')

    # 핵심 역량과 실무 경력
    a('<section class="band" id="career" style="background:var(--zone)"><div class="wrap"><h2>핵심 역량과 실무 경력</h2>'
      f'<p>{esc(CAREER_INTRO)}</p><p class="note">{esc(CAREER_NOTE)}</p>'
      '<div class="scroll"><table><tr><th>역량</th><th>실무 경력</th><th>실무 성과</th><th>개인 프로젝트</th></tr>')
    for jd, work, metric, proj in CAREER:
        a(f'<tr><td><b>{esc(jd)}</b></td><td>{esc(work)}</td><td>{esc(metric)}</td><td>{esc(proj)}</td></tr>')
    a('</table></div></div></section>')

    # 구조
    a('<section class="band" id="arch"><div class="wrap"><h2>데이터 구조</h2><div class="flow">'
      '<div class="step"><b>원천(표준화 계층)</b>체결·주문·입출금·고객·계좌·종목 이력·환율·앱 이벤트. 수집·표준화는 Financial Data DE 영역으로 가정</div>'
      '<div class="step"><b>staging</b>코드 매핑, 시각 파싱, 원천 품질 검사(유일성·필수값·코드값·참조 무결성·개인정보)</div>'
      '<div class="step"><b>표준 마트</b>dim_customer·dim_account·dim_security(SCD2)·fct_execution·fct_cash_movement·fct_app_event. 계약으로 타입 고정</div>'
      '<div class="step"><b>소비 마트</b>일 거래(07:00 SLA), 시간 단위 앱 활성(매시 15분, 48시간 재처리), 순입금, 가입 퍼널</div>'
      '<div class="step"><b>Semantic Layer</b>metric view 4종·측정값 15개. 대시보드·리포트·LLM이 같은 정의로 조회</div>'
      '</div></div></section>')

    # P1
    a('<section class="band" id="p1"><div class="wrap"><h2>1. 계정계·거래·행동 도메인 Semantic Layer와 표준 마트</h2>')
    a('<h3>문제 정의</h3><ul><li>같은 "거래대금"을 부서마다 원천에서 따로 계산해 숫자가 달랐음(A·B팀 쿼리가 25영업일 모두 불일치)</li>'
      '<li>체결 취소 레코드, 미국주식 KST 저장 시각, 넥스트레이드·KRX 애프터마켓, 티커 변경, 환율 고시 시점, 내부 테스트 계정 등 증권 데이터 고유의 의미 차이가 지표를 왜곡</li></ul>')
    ic = p1["issue_counts"]
    a('<h3>판단</h3><ul><li>쿼리를 고치는 대신 의미 차이를 표준 마트에서 한 번만 해결하고, 지표는 metric view 하나로 정의해 모든 소비처가 같은 정의를 쓰게 함</li>'
      '<li>고객 수처럼 합산할 수 없는 지표는 소비 마트에 미리 집계하지 않고 Semantic Layer에서 조회 단위별로 계산</li></ul>')
    a('<h3>실행</h3><div class="scroll"><table><tr><th>의미 문제</th><th class="num">해당 건수</th><th>표준 규칙(fct_execution 등)</th></tr>'
      f'<tr><td>체결 취소 레코드</td><td class="num">{ic["cancel_rows"]:,}</td><td>취소 레코드와 취소된 원 체결을 함께 제외(NOT EXISTS)</td></tr>'
      f'<tr><td>미국주식 KST 날짜 ≠ 현지 거래일</td><td class="num">{ic["us_date_shift"]:,}</td><td>America/New_York 변환 후 현지 날짜(서머타임 종료 11/1 반영), 추수감사절 휴장·조기 폐장은 시장 달력</td></tr>'
      f'<tr><td>프리·애프터마켓 체결</td><td class="num">{ic["extended_session_execs"]:,}</td><td>거래소·현지 시각·적용 시작일 기준 세션 기준 정보(seed)로 판정</td></tr>'
      f'<tr><td>티커 변경 전 체결</td><td class="num">{ic["old_ticker_execs"]:,}</td><td>종목 SCD Type 2 유효기간 조인, security_id 유지</td></tr>'
      f'<tr><td>내부 테스트 계정 체결</td><td class="num">{ic["internal_execs"]:,}</td><td>dim_customer.is_internal 한 곳에서 정의, metric view 공통 filter</td></tr>'
      f'<tr><td>다계좌 고객</td><td class="num">{ic["multi_account_customers"]:,}명</td><td>거래 고객 수는 계좌가 아니라 고객 단위</td></tr>'
      '<tr><td>환율 기준</td><td class="num">-</td><td>체결 시점 직전 고시 매매기준율(고시 구간 범위 조인)</td></tr>'
      '<tr><td>결제일</td><td class="num">-</td><td>시장 영업일 기준 국내 T+2, 미국 T+1</td></tr></table></div>')
    a('<h3>성과</h3>' + chart_svg(p1["chart_trade_value"]))
    a('<div class="scroll"><table><tr><th>지표</th><th class="num">A팀 쿼리 일치율</th><th class="num">B팀 쿼리 일치율</th><th class="num">Semantic Layer 일치율</th><th class="num">A팀 평균 오차율</th></tr>')
    for k in ["trade_value_krw", "trading_customers", "net_deposit_krw", "active_customers_hourly", "first_trade_rate_14d"]:
        v = p1[k]
        b = pct(v["baseline_b"]["match_rate"], 0) if "baseline_b" in v else "-"
        a(f'<tr><td>{esc(v["label"])}</td><td class="num">{pct(v["baseline_a"]["match_rate"],1)}</td><td class="num">{b}</td>'
          f'<td class="num ok">{pct(v["semantic"]["match_rate"],0)}</td><td class="num">{pct(v["baseline_a"]["mape"])}</td></tr>')
    a('</table></div><p class="note">평가 코드: src/eval_semantic.py, 기준선 쿼리: baseline/*.sql, 정의: semantic/metric_views/*.yaml</p></div></section>')

    # P2
    a('<section class="band" id="p2"><div class="wrap"><h2>2. 마트 단위 DQ·SLA·Compliance 품질 게이트</h2>')
    a('<h3>문제 정의</h3><ul><li>기존 모니터링은 "작업 성공 + 건수 > 0"만 보아, 중복 적재·코드값 추가·대사 불일치·개인정보 유입처럼 작업은 성공하는 장애를 놓침</li>'
      '<li>미국장 마감(06:00 KST) 이후 일 배치는 국내·미국 체결이 모두 들어왔는지 확인해야 07:00 SLA를 지킬 수 있음</li></ul>'
      '<h3>판단</h3><ul><li>검사(audit)를 통과한 경우에만 소비 마트를 배포(publish)하는 Write-Audit-Publish 구조로, 장애가 소비처로 넘어가지 않게 함</li>'
      '<li>검사는 정합성·완전성·적시성 차원으로 나누고, 적시성은 시장 달력의 마감 시각(조기 폐장 포함) 기준으로 판단</li></ul>'
      '<h3>실행·성과</h3><div class="scroll"><table><tr><th>장애 시나리오(배치일 2026-11-27)</th><th>품질 차원</th><th>기존 모니터링</th><th>품질 게이트</th><th>탐지한 검사</th><th>소비 마트</th></tr>')
    for r in p2["scenarios"]:
        bd = '<span class="bad">미탐</span>' if not r["baseline_detected"] else '<span class="ok">탐지</span>'
        gd = '<span class="ok">탐지</span>' if r["gate_detected"] else ('<span class="ok">이상 없음</span>' if r["scenario"] == "clean" else '<span class="bad">미탐</span>')
        if r["scenario"] == "clean":
            bd = '<span class="ok">이상 없음</span>' if not r["baseline_detected"] else '<span class="bad">오탐</span>'
        a(f'<tr><td>{esc(r["label"])}</td><td>{esc(r["dimension"])}</td><td>{bd}</td><td>{gd}</td><td><code>{esc(", ".join(r["failed_checks"]) or "-")}</code></td>'
          f'<td>{"배포" if r["published"] else "배포 중단"}</td></tr>')
    a(f'</table></div><p class="note">검사 {g["clean_tests"]}: 유일성·필수값·허용값·값 범위·참조 무결성·개인정보 패턴(generic test), 체결-결제 대사·시장별 적시성·소비-표준 대사(singular test), 표준 마트 계약(contract). 평가 코드: src/eval_quality_gate.py</p></div></section>')

    # P3
    a('<section class="band" id="p3"><div class="wrap"><h2>3. 컬럼 리니지 기반 변경 영향 분석과 문서화</h2>')
    a('<h3>문제 정의</h3><ul><li>원천 컬럼이 바뀔 때 테이블 단위 리니지로는 하위 모델 전체가 영향 대상으로 나와 실제 영향 범위를 확인하기 어려움</li>'
      '<li>LLM이 지표를 조회하려면 사람용 문서와 같은 정의·동의어·제외 조건이 기계가 읽을 수 있는 형태로 있어야 함</li></ul>'
      '<h3>판단</h3><ul><li>컬럼 의존을 투영 의존(값이 흘러가는 경로)과 행 의존(WHERE·JOIN·GROUP BY 등 행 선택)으로 나눠 계산하고, LEFT JOIN 조회 조건은 조회 테이블에서 온 컬럼에만 적용</li>'
      '<li>영향 분석의 정답은 원천 값을 실제로 바꿔 다시 빌드한 결과로 만들어, 리니지 정확도를 직접 측정</li></ul>'
      '<h3>실행·성과</h3><div class="scroll"><table><tr><th>변경한 원천 컬럼</th><th class="num">실제 영향 컬럼</th><th class="num">테이블 리니지 판단(정밀도)</th><th class="num">컬럼 리니지 판단(정밀도)</th><th>영향 필드·측정값(metric view)</th></tr>')
    for r in p3["changes"]:
        a(f'<tr><td><code>{esc(r["source_column"])}</code></td><td class="num">{r["changed_columns"]}</td>'
          f'<td class="num">{r["table_level"]["predicted"]} ({pct(r["table_level"]["precision"],0)})</td>'
          f'<td class="num">{r["column_level"]["predicted"]} ({pct(r["column_level"]["precision"],0)})</td><td>{esc(", ".join(m.split(".")[1] for m in r["metrics"]) or "-")}</td></tr>')
    a('</table></div>')
    vp, rp = s3["value_path"], s3["row_path"]
    a('<h3>판단 근거별 정밀도</h3><div class="scroll"><table><tr><th>영향 판단 경로</th><th class="num">영향 후보 컬럼</th><th class="num">실제 영향</th><th class="num">정밀도</th><th>해석</th></tr>'
      f'<tr><td>값 경로(SELECT 투영)</td><td class="num">{vp["predicted"]}</td><td class="num">{vp["true_positive"]}</td><td class="num">{pct(vp["precision"])}</td><td>원천 값이 계산식을 거쳐 그대로 흘러가는 컬럼. 확정 영향으로 우선 검토</td></tr>'
      f'<tr><td>행 조건 경로(WHERE·JOIN·GROUP BY)</td><td class="num">{rp["predicted"]}</td><td class="num">{rp["true_positive"]}</td><td class="num">{pct(rp["precision"])}</td><td>바뀐 값이 조건 판정을 바꿀 때만 영향이 생기는 조건부 영향</td></tr></table></div>'
      '<p class="note">행 조건 경로에서 실제 값이 바뀌지 않은 컬럼은 변경 값이 조건의 경계를 넘지 않은 경우입니다. 예를 들어 <code>exec_tm</code>의 분 단위를 바꿔도 세션·거래일 경계를 넘지 않으면 체결 행 구성이 같아서 <code>fct_execution</code>의 가격·수량 같은 컬럼은 변하지 않습니다. '
      '<code>cust_tp_cd</code>로 내부 계정이 늘어도 해당 고객 행만 빠지므로 거래일·거래소 같은 그룹 키는 그룹 전체가 사라질 때만 바뀝니다. 그래서 리니지 결과를 확정 영향과 조건부 영향 두 단계로 나눠 검토 순서를 정합니다.</p>')
    a('<h3>영향 분석 조회</h3><p>원천 컬럼을 고르면 영향받는 표준·소비 마트 컬럼과 지표를 보여줍니다.</p>'
      '<select id="srcSel" aria-label="원천 컬럼 선택"></select><div id="impact" class="card"></div>')
    a(f'<p class="note">문서화 게이트: 컬럼·지표 설명 {doc["documented"]}/{doc["items"]}. 지표 정의·동의어·원천 컬럼은 <a href="catalog.html">지표 카탈로그</a>, 모델·테스트는 <a href="dbt-docs.html">dbt 문서</a>. 평가 코드: src/eval_lineage.py</p></div></section>')

    # 기술 선택 근거
    a('<section class="band" id="tech"><div class="wrap"><h2>기술 선택 근거</h2>'
      '<p><b>원칙</b>: 이 프로젝트는 Databricks에서 실행하지 않았고, 모든 구현과 검증은 로컬(dbt + DuckDB)에서 했습니다. 검토자가 계정 없이 <code>python run_all.py</code> 한 번으로 같은 결과를 재현할 수 있어야 하고, 넥스트증권 운영 환경(Databricks)으로 옮길 때 모델·지표 정의를 다시 쓰지 않아야 한다는 두 기준으로 기술을 골랐습니다. 오른쪽 열은 실행 검증 전의 전환 설계입니다.</p>'
      '<div class="scroll"><table><tr><th>구성 요소</th><th>선택</th><th>선택 근거</th><th>Databricks 전환 설계(미실행)</th></tr>')
    for t in TECH:
        a("<tr>" + "".join(f"<td>{esc(x)}</td>" for x in t) + "</tr>")
    a('</table></div><p class="note">근거 문서: <a href="https://docs.databricks.com/aws/en/uc-semantics/metric-views/">Unity Catalog metric views</a>, '
      '<a href="https://docs.databricks.com/aws/en/uc-semantics/metric-views/yaml-reference">metric view YAML 사양</a>, '
      '<a href="https://docs.databricks.com/aws/en/ldp/expectations">Lakeflow 파이프라인 expectations</a>, '
      '<a href="https://learn.microsoft.com/azure/databricks/getting-started/free-edition-limitations">Free Edition 제한</a>, '
      '<a href="https://docs.getdbt.com/docs/core/connect-data-platform/databricks-setup">dbt-databricks 설정</a></p>')
    a('<h3>개인정보·금융거래정보 처리 기준</h3><div class="scroll"><table><tr><th>항목</th><th>구현</th><th>근거</th></tr>')
    for t in PRIVACY:
        a("<tr>" + "".join(f"<td>{esc(x)}</td>" for x in t) + "</tr>")
    a('</table></div><h3>고도화 계획</h3><div class="scroll"><table><tr><th>영역</th><th>계획</th></tr>')
    for t in ROADMAP:
        a("<tr>" + "".join(f"<td>{esc(x)}</td>" for x in t) + "</tr>")
    a('</table></div></div></section>')

    # 직접 실행해 보기
    repo = "https://github.com/journey101/securities-semantic-data-platform.git"
    a('<section class="band" id="run"><div class="wrap"><h2>직접 실행해 보기</h2>'
      '<p>Python만 있으면 됩니다. macOS·Linux는 <code>python</code> 대신 <code>python3</code>를 씁니다.</p>'
      '<h3>1. 결과 화면 보기 (설치 없음)</h3>'
      f'<pre>git clone {repo}\ncd securities-semantic-data-platform\npython serve.py</pre>'
      '<p class="note">대시보드가 브라우저에서 자동으로 열립니다. 주소는 http://127.0.0.1:8000/ 이고, 포트가 사용 중이면 다음 빈 포트로 바뀝니다.</p>'
      '<h3>2. 데이터 생성부터 지표 측정까지 재현 (약 4분)</h3>'
      '<pre>python -m venv .venv\n.venv\\Scripts\\activate\npip install -r requirements.txt\npython run_all.py</pre>'
      '<p class="note">macOS·Linux는 두 번째 줄을 <code>source .venv/bin/activate</code>로 바꿉니다.</p>'
      '<p class="note">고정 시드로 생성하므로 이 페이지와 같은 지표가 다시 계산됩니다. 끝나면 <code>python serve.py</code>로 새로 만든 화면을 봅니다.</p>'
      '</div></section>')

    # 영향 분석 데이터
    lin = json.loads((R / "lineage.json").read_text())
    imp = {}
    for r in p3["changes"]:
        pass
    a('<script>')
    a("const IMPACT=" + json.dumps(build_impact_index(lin), ensure_ascii=False) + ";")
    a("""
const sel=document.getElementById('srcSel'),box=document.getElementById('impact');
Object.keys(IMPACT).sort().forEach(k=>{const o=document.createElement('option');o.value=k;o.textContent=k;sel.appendChild(o)});
function show(){const v=IMPACT[sel.value];const g={};v.columns.forEach(c=>{const t=c.split('.').slice(0,2).join('.');(g[t]=g[t]||[]).push(c.split('.')[2])});
box.innerHTML='<b>영향 컬럼 '+v.columns.length+'개</b>'+Object.entries(g).map(([t,cs])=>'<div><code>'+t+'</code> '+cs.map(c=>'<span class="pill">'+c+'</span>').join('')+'</div>').join('')+
'<div style="margin-top:8px"><b>영향 필드·측정값</b> '+(v.metrics.length?v.metrics.map(m=>'<span class="pill">'+m+'</span>').join(''):'없음')+'</div>'}
sel.value=Object.keys(IMPACT).includes('bronze.executions.exec_prc')?'bronze.executions.exec_prc':sel.options[0].value;sel.onchange=show;show();
const tip=document.getElementById('tip');document.querySelectorAll('[data-tip]').forEach(el=>{el.addEventListener('mousemove',e=>{tip.innerHTML=el.dataset.tip;tip.style.display='block';tip.style.left=(e.clientX+12)+'px';tip.style.top=(e.clientY+12)+'px'});el.addEventListener('mouseleave',()=>tip.style.display='none')});
</script></body></html>""")
    return "\n".join(lines)


def build_impact_index(lin):
    from lineage import impact, metric_impact, transitive
    direct = {}
    for e in lin["column_edges"]:
        direct.setdefault(e["target"], set()).add(e["source"])
    closure = transitive(direct)
    srcs = sorted({s for ss in closure.values() for s in ss if s.startswith("bronze.")})
    out = {}
    for s in srcs:
        cols = [c for c in impact(s, closure) if c.startswith(("standard.", "consumption."))]
        if cols:
            out[s] = dict(columns=cols, metrics=metric_impact(cols))
    return out


def build_catalog(cat):
    data = json.dumps(cat, ensure_ascii=False)
    return f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>지표 카탈로그 · 증권 데이터 Semantic Layer</title><style>{CSS}</style></head><body>
<section class="band hero"><div class="wrap"><p class="note"><a href="index.html">← 대시보드</a></p><h1>지표 카탈로그</h1>
<p class="sub">metric view YAML과 dbt 메타데이터에서 자동 생성한 지표 정의입니다. 업무 용어(동의어)로 검색하면 정의·공통 조건·Databricks 조회 SQL·원천 컬럼을 보여줍니다.</p>
<input id="q" type="search" placeholder="예: 거래대금, 애프터마켓, 순입금, DAU, 첫 거래" style="width:min(520px,100%);margin-top:14px" aria-label="지표 검색">
</div></section>
<section class="band"><div class="wrap"><div id="list"></div></div></section>
<section class="band"><div class="wrap"><h2>표준·소비 마트</h2><div id="models"></div></div></section>
<script>
const CAT={data};
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c]));
function score(m,q){{if(!q)return 1;const t=[m.name,m.display_name,m.comment,m.view,...m.synonyms,...(CAT.views[m.view].fields||[]).flatMap(f=>[f.name,f.display_name,...(f.synonyms||[])])].join(' ').toLowerCase();
return q.toLowerCase().split(/\\s+/).filter(Boolean).reduce((s,w)=>s+(t.includes(w)?(m.synonyms.join(' ').toLowerCase().includes(w)||String(m.display_name).toLowerCase().includes(w)?3:1):0),0)}}
function render(){{const q=document.getElementById('q').value.trim();const ms=CAT.metrics.map(m=>[score(m,q),m]).filter(x=>x[0]>0).sort((a,b)=>b[0]-a[0]).map(x=>x[1]);
document.getElementById('list').innerHTML=(ms.length?'':'<p>일치하는 지표가 없습니다.</p>')+ms.map(m=>`<div class="card"><h3>${{esc(m.display_name)}} <code>${{esc(m.view)}}.${{esc(m.name)}}</code></h3>
<p>${{esc(m.comment)}}</p><p class="note">${{esc(m.view_comment)}}</p>
<div>${{m.synonyms.map(s=>'<span class="pill">'+esc(s)+'</span>').join('')}}</div>
<table><tr><th>정의</th><td><code>${{esc(m.expr)}}</code></td></tr><tr><th>공통 조건</th><td><code>${{esc(m.filter||'-')}}</code></td></tr>
<tr><th>조회 가능 차원</th><td>${{m.fields.map(f=>'<span class="pill">'+esc(f)+'</span>').join('')}}</td></tr>
<tr><th>원천 컬럼</th><td>${{m.bronze_columns.map(c=>'<code>'+esc(c)+'</code>').join(', ')}}</td></tr></table>
<details><summary>Databricks 조회 SQL / 로컬 검증 SQL</summary><pre>${{esc(m.databricks_query)}}</pre><pre>${{esc(m.local_sql)}}</pre></details></div>`).join('')}}
document.getElementById('q').addEventListener('input',render);render();
document.getElementById('models').innerHTML=CAT.models.map(m=>`<details class="card"><summary>${{esc(m.layer)}}.${{esc(m.name)}} <small>${{esc(m.meta.grain||'')}} · ${{esc(m.meta.refresh||'')}} ${{m.meta.sla?'· SLA '+esc(m.meta.sla):''}}</small></summary>
<p>${{esc(m.description)}}</p><p class="note">입력: ${{m.inputs.map(esc).join(', ')}} · 검사: ${{m.tests.length}}개 · 계약: ${{m.contract?'적용':'-'}}</p>
<div class="scroll"><table><tr><th>컬럼</th><th>타입</th><th>설명</th><th>원천 컬럼</th></tr>${{m.columns.map(c=>`<tr><td><code>${{esc(c.name)}}</code></td><td>${{esc(c.type||'')}}</td><td>${{esc(c.description)}}</td><td class="note">${{c.sources.map(esc).join(', ')}}</td></tr>`).join('')}}</table></div></details>`).join('');
</script></body></html>"""


def main():
    p1, p2, p3 = load("p1_semantic_eval.json"), load("p2_quality_gate.json"), load("p3_lineage_eval.json")
    doc, cat = load("doc_check.json"), load("semantic_catalog.json")
    stats = json.loads((ROOT / "data" / "truth" / "data_stats.json").read_text())
    kpi = dict(p1={k: v for k, v in p1.items() if k != "chart_trade_value"}, p2=p2["summary"], p3=p3["summary"],
               docs=dict(items=doc["items"], documented=doc["documented"]), data=stats)
    (R / "kpi.json").write_text(json.dumps(kpi, ensure_ascii=False, indent=1))
    (ROOT / "index.html").write_text(build_index(p1, p2, p3, doc, stats, cat))
    (ROOT / "catalog.html").write_text(build_catalog(cat))
    static = ROOT / "dbt" / "target" / "static_index.html"
    if static.exists():
        shutil.copy(static, ROOT / "dbt-docs.html")
    print("site built")


if __name__ == "__main__":
    main()
