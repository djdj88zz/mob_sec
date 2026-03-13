# 모바일 취약점 자동 분석 프로그램 구현 계획

## 1) 목표 정의
- MobSF가 생성한 모바일 취약점 분석 JSON을 입력으로 받는다.
- 사용자가 제공한 엑셀(평가 기준표)과 취약점 항목을 규칙 기반으로 매칭한다.
- 매칭 결과를 근거(취약점 원문, 기준표 항목, 점수/판정)와 함께 자동 산출한다.
- 결과를 다시 엑셀/JSON/리포트 형태로 출력해 검토 가능하게 만든다.

## 2) 권장 시스템 아키텍처
- `ingest` 모듈: MobSF JSON 로더/검증
- `criteria` 모듈: 엑셀 기준표 로더 및 정규화
- `mapper` 모듈: 취약점 ↔ 평가 기준 매칭 엔진
- `scorer` 모듈: 점수 계산/등급 판정 로직
- `reporter` 모듈: 결과 파일 생성(Excel, JSON, Markdown/PDF)
- `orchestrator` 모듈: 전체 파이프라인 실행(CLI 또는 API)

## 3) 데이터 스키마 표준화(핵심)
### 3.1 MobSF JSON 정규화
- 최소 필드 표준화:
  - `vuln_id`
  - `title`
  - `description`
  - `severity`
  - `file_path`
  - `evidence`
  - `category` (예: crypto, webview, storage, network)
  - `cwe` / `owasp_mobile`

### 3.2 엑셀 기준표 정규화
- 기준표의 열 이름을 표준 컬럼으로 맵핑:
  - `criteria_id`, `criteria_name`, `keywords`, `condition_expr`, `weight`, `score_rule`, `compliance_level`
- 동의어/한영 혼용 키워드 사전 분리(`keywords.yml` 등)

## 4) 매칭 로직 설계
### 4.1 1차: 규칙 기반(필수)
- 제목/설명/카테고리/CWE 기준 키워드 매칭
- 정규식 기반 룰(예: `hardcoded.*key`, `allowUniversalAccessFromFileURLs`)
- severity 가중치 반영

### 4.2 2차: 보강 매칭(선택)
- 유사도 매칭(BM25/임베딩)으로 키워드 누락 케이스 보완
- 단, 결과는 항상 “설명 가능한 규칙 근거”를 함께 저장

### 4.3 충돌 해결
- 다중 기준 동시 매칭 시 우선순위:
  1. 명시적 `criteria_id` direct map
  2. CWE/OWASP 일치
  3. 키워드/정규식 점수
- 최소 임계치 미만은 `manual_review` 큐로 분류

## 5) 점수/판정 엔진
- 평가 항목별 기본점수 + severity 가중치 + 예외 조건
- 산식 예시:
  - `item_score = base_weight * severity_factor * confidence`
- 최종 결과:
  - 항목별 점수
  - 총점/등급
  - 필수 조치 항목(High/Critical 우선)

## 6) MobSF 연동 방식
- 로컬 MobSF API 사용(권장):
  1. 파일 업로드
  2. 스캔 실행
  3. 리포트(JSON) 조회
- 운영 모드 2가지:
  - `online`: MobSF API 호출부터 자동 수행
  - `offline`: 이미 생성된 JSON만 입력받아 매칭/평가

## 7) 구현 단계(실행 순서)
1. **요구사항 확정**: 엑셀 컬럼 정의 및 판정 산식 확정
2. **MVP 제작**:
   - JSON 로딩
   - 엑셀 로딩
   - 키워드/정규식 기반 매칭
   - 결과 JSON 출력
3. **정확도 개선**:
   - 오탐/미탐 로그 수집
   - 룰/동의어 사전 보정
4. **리포트 고도화**:
   - 결과 Excel 자동 생성
   - 근거 링크/증적 포함
5. **운영화**:
   - CLI 인자 표준화
   - 배치 실행/로그/에러 처리

## 8) 검증 전략
- 샘플 앱 5~10개로 골든셋 구축
- 지표:
  - 기준 항목 매칭 정확도(Precision/Recall)
  - manual_review 비율
  - 항목별 점수 일관성
- 회귀 테스트:
  - 룰 변경 시 기존 결과 차이 리포트 자동 생성

## 9) 기술 스택 제안
- 언어: Python
- 라이브러리:
  - `pandas`, `openpyxl` (엑셀)
  - `pydantic` (스키마 검증)
  - `rapidfuzz` (유사 문자열)
  - `typer` 또는 `argparse` (CLI)
- 산출물:
  - `config/` (매핑 규칙)
  - `sample_data/`
  - `reports/`

## 10) 초기 디렉터리 구조(예시)
```text
project/
  app/
    ingest/mobsf_loader.py
    criteria/excel_loader.py
    mapper/rule_engine.py
    scorer/scoring.py
    reporter/exporter.py
    main.py
  config/
    column_mapping.yml
    keywords.yml
    regex_rules.yml
    scoring_rules.yml
  tests/
  sample_data/
```

## 11) 즉시 착수 체크리스트
- [ ] MobSF 로컬 API 엔드포인트/키 확인
- [ ] 엑셀 샘플 1부 공유(실데이터 마스킹)
- [ ] 기준표 컬럼명 확정
- [ ] 점수 산식/등급 기준 확정
- [ ] MVP 완료 목표일 설정

## 12) 리스크와 대응
- 기준표 형식 변경이 잦음 → 컬럼 매핑을 설정 파일화
- MobSF JSON 버전 차이 → 버전별 파서 계층 분리
- 설명 불가능한 자동 판정 거부감 → 모든 매칭 근거 필수 저장

## 13) 다음 액션 제안
- 1차 미팅에서 아래 3가지만 확정하면 즉시 개발 가능:
  1. 엑셀 기준표 컬럼 정의
  2. 점수 산식
  3. 결과 출력 포맷(Excel/JSON/둘 다)
