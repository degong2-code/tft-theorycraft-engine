# CURRENT_STATE — 최신 상태 (단일 정본)

갱신: 2026-12-16 KST / 단계: Phase 0 완료 → Phase 1 집중 심층 연구 (Phase 2 병행)

## 실제 상태

- 저장소: degong2-code/tft-theorycraft-engine. Public, 기본 main. 연결 계정 admin/push 권한 확인.
- 최초 HEAD: 4557bc201e98622070539273695db615ce473b5e.
- 초기 정본 커밋: 758613122225f244e903b40bdbbb636c27dc9760. README, .gitignore, docs 7개를 main에서 개별 재조회하고 HEAD 확인 완료.
- 초기화 패키지의 내용 기반 정리본이며 Public 결정과 실제 저장소 상태 반영(원문과 바이트 단위 동일하지 않음).
- 이슈 #1 RES-01, #2 DATA-01/02, #3 RULE-01/02 실제 등록.
- 초기 외부 연구 증거: [research/2026-12-16-initial-evidence.md](../research/2026-12-16-initial-evidence.md). 기존 시뮬레이터의 SHA·README·package.json 및 라이선스 파일 조회 결과, 공식 패치/Unreal 전환 및 데이터 접근 실패 기록.
- 현재 커밋 SHA는 Git 로그 기준. 외부 코드·원시 게임 데이터·계산 엔진·테스트·UI 미구현/미포함.

- 사용자 추가 지시: 기존 프로젝트 심층 연구 우선, 가능한 검색 경로 확대. [외부 프로젝트 확장 조사](../research/2026-12-16-external-project-survey.md) 기록. Carson Hu set19 실제 배포 코드(타이밍/시뮬레이터/worker 및 19.1c 빌드 인덱스), tft_rl MIT 엔진/문서 일부, Fight Lab 19.1c, tftkit Set19 수집 설정, TFT Lab 등 확인. 기존 엔진 개발 결정 보류.

- 재개 후 핵심 엔진 감사: [core-engine-audit-01](../research/2026-12-16-core-engine-audit-01.md). Carson set19 정확한 HEAD f04d3276e695eebd4fe7f57f826f0dc1402fb978 고정, 실제 피해/목적함수/확률 발동/더미 모델 감사. tft_rl MIT의 기본 의존성 없음 및 스탯·효과·공격 세션·테스트 파일 확인. 코드 재사용 미결정.
- 자체 합성 검증 스크립트 [model_counterexamples.py](../research/experiments/model_counterexamples.py) 로컬 실행 PASS 2건 (커밋 a76e64a3353a610f0b522f8a0ce65a0cb8f9448e). 목적함수에 따른 순위 역전, 확률 발동 근사 오차 검증. 실제 TFT 수치/엔진 테스트가 아님.
- 소스 감사 커밋 9f9951bff6df99c1c0b37f69fadd241d619aa1f9.

## 확정 및 후보

- 사용자 결정: Public 저장소. SHA-1 설정 권장 안내, 저장소 해시 방식 자체는 별도 검증하지 않았다.
- 핵심 목표: 한국어 웹앱, 조건별 최적 3신기 및 DPS 비교. 일반 TFT/일반 완성 아이템 우선은 초기 설계 범위.
- TypeScript, 이벤트 기반 또는 틱 모델, React, 브라우저 병렬 계산은 연구 후 선택할 후보.
- 프로젝트 라이선스와 제품 배포 미결정.

## 미완료 및 차단

- 공식 19.2 공개 확인. 한국 라이브 빌드/정적 데이터/핫픽스/커버리지 미확인. 공식 문서의 신·구 안내 혼재, 웹 원본 접근 실패, 로컬 DNS 실패. 네트워크 허용 환경에서 재검증 필요.
- 기존 Teamfight Simulator 조회 최신 커밋은 2024-03-16, README는 6.5 기준. package.json에 ISC 표기 있으나 LICENSE 및 LICENSE.md 미조회. 실제 코드/의존 권리/실행 감사 미완료. 직접 재사용 보류.
- TFTraits 실제 기능·계산 방식 미검증.
- 전투 수식·타이밍·효과·상호작용 및 관측 미검증.
- G0~G6 미통과. 합성 연구 반례 2건 PASS; 실제 TFT 엔진 테스트는 아직 없음. 계산 정확도 주장 금지.

## 다음 작업

1. #1 RES-01 심층 연구 우선: tft_rl MIT 코어의 실제 clone/import/test 및 모듈 의존성·세트 이전 비용 확인. Fight Lab Rust 원본/테스트 및 tftkit builder 실응답 연구, Carson의 주요 구현 가설 검증과 후보 추가 탐색.
2. RES-02: TFTraits/Carson/TFTClimb/AlphaSim 등의 같은 빌드·조건 벤치마크 및 차이 원인 분석. 상호작용 페이지 접근 제한 기록.
3. #2 DATA-01/02 병행: tftkit Set19 소스 및 공개 공식/보조 자료 실제 응답·버전·권리 확인. 19.2 대응 미검증.
4. #3 RULE-01/02: 기존 연구를 규칙 가설 및 테스트에 연결. 과거 세트 또는 타 시뮬레이터 결과를 게임 진실로 간주 금지.
5. ADR-01: 연구 수락 기준 충족 후 모듈별 재사용/독자 구현 및 스택 결정. 이후 대표 챔피언/최소 엔진.

이번 조사는 부분 소스 감사 및 독립 합성 반례 실행이며 외부 엔진 실행·현행 게임 검증은 아직 없음. 계획만 늘리지 않고 구체적 검증 증거/코드/테스트를 남긴다.
