# CURRENT_STATE — 최신 상태 (단일 정본)

갱신: 2026-12-16 KST / 단계: Phase 0 완료 → Phase 1 집중 심층 연구 (Phase 2 병행)

## 실제 상태

- 저장소: degong2-code/tft-theorycraft-engine. Public, 기본 main. 연결 계정 admin/push 권한 확인.
- 최초 HEAD: 4557bc201e98622070539273695db615ce473b5e.
- 초기 정본 커밋: 758613122225f244e903b40bdbbb636c27dc9760. README, .gitignore, docs 7개를 main에서 개별 재조회하고 HEAD 확인 완료.
- 초기화 패키지의 내용 기반 정리본이며 Public 결정과 실제 저장소 상태 반영(원문과 바이트 단위 동일하지 않음).
- 이슈 #1 RES-01, #2 DATA-01/02, #3 RULE-01/02 실제 등록.
- 초기 외부 연구 증거: [research/2026-12-16-initial-evidence.md](../research/2026-12-16-initial-evidence.md). 기존 시뮬레이터의 SHA·README·package.json 및 라이선스 파일 조회 결과, 공식 패치/Unreal 전환 및 데이터 접근 실패 기록.
- 현재 커밋 SHA는 Git 로그 기준. 외부 코드/원시 게임 데이터는 공개 저장소에 미포함. 자체 연구 probe/합성 테스트 및 Actions는 존재하며 실제 제품 계산 엔진/UI는 미구현.

- 사용자 추가 지시: 기존 프로젝트 심층 연구 우선, 가능한 검색 경로 확대. [외부 프로젝트 확장 조사](../research/2026-12-16-external-project-survey.md) 기록. Carson Hu set19 실제 배포 코드(타이밍/시뮬레이터/worker 및 19.1c 빌드 인덱스), tft_rl MIT 엔진/문서 일부, Fight Lab 19.1c, tftkit Set19 수집 설정, TFT Lab 등 확인. 기존 엔진 개발 결정 보류.

- 재개 후 핵심 엔진 감사: [core-engine-audit-01](../research/2026-12-16-core-engine-audit-01.md). Carson set19 정확한 HEAD f04d3276e695eebd4fe7f57f826f0dc1402fb978 고정, 실제 피해/목적함수/확률 발동/더미 모델 감사. tft_rl MIT의 기본 의존성 없음 및 스탯·효과·공격 세션·테스트 파일 확인. 코드 재사용 미결정.
- 자체 합성 검증 스크립트 [model_counterexamples.py](../research/experiments/model_counterexamples.py) 로컬 실행 PASS 2건 (커밋 a76e64a3353a610f0b522f8a0ce65a0cb8f9448e). 목적함수에 따른 순위 역전, 확률 발동 근사 오차 검증. 실제 TFT 수치/엔진 테스트가 아님.
- 소스 감사 커밋 9f9951bff6df99c1c0b37f69fadd241d619aa1f9.

- [core-engine-audit-02](../research/2026-12-16-core-engine-audit-02.md) (커밋 f9b845952b03c46b9a3f28ba2aa4e0053589f2c9): 로컬 DNS 장애를 Actions로 해결. 두 실제 workflow run [#1](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49695622042), [#2](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49695859071) 모두 success 및 job 로그 확인. tft_rl 고정 MIT SHA에서 동일 83개 starter 전투 테스트 각각 통과, container exit 0. 실제 TFT 정확도/전체 테스트는 별도.
- [source_probe.py](../research/experiments/source_probe.py) 및 [research-probes.yml](../.github/workflows/research-probes.yml) 추가. 공식 Data Dragon 16.23.1/16.24.1 HTTP 200, 로스터 94/특성 50, 최신 아이템 카탈로그 170/증강 346, ko_KR 94; 원본 및 data-only 해시, 두 버전 diff 확보. 수치/로직 부족, CDN 버전과 TFT 라이브 빌드 구별.
- CDragon 16.24 en_us JSON 전체 setData 35개 검사: 세트19 0개. 해당 경로 제외. LoLChess 지정 페이지 두 번 202/빈 응답. TFTKIT의 역사적 16.23.1 생성 결과 94/94 조인, 불일치 2건 확인. Fight Lab Rust 원본은 pinned tree에 없음; 공개 WASM/TS fallback 및 실제 schema 메타 patch=pbe, README 19.1c와 불일치. 상세는 감사 02.

- [core-engine-audit-03](../research/2026-12-16-core-engine-audit-03.md) (커밋 ed8fa1b15a49b77cc2254bfc7592e6f5c678174b): 독립 [upstream_dps_harness.py](../research/experiments/upstream_dps_harness.py), [Actions #3](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49697726254) success/job 로그 확인. historical fixture 8종→120 후보→112 합법/8 제외, 2개 샘플·3 seed·10초 더미 실험, 총 890회 PASS. 비반올림 HP loss/로그/실제 HP 감소 대조, seed replay, 역순 210회 차이 없음(모든 순열 증명 아님). 중앙값 2.719ms, p95 5.937ms, 실행 시간 합 3.176초. 세트19 수치/게임 검증이나 실제 최적 순위가 아니다.
- 추가 탐색: ThiTobal/tft-smeech-unlocker README에서 MetaTFT Set19 latest lookup 경로 및 DA_<Name>19 ID 형태 발견. 원본 접근/권리/19.2 최신성 미확정, 반복 요청 미도입. TFT Ninja/TFTSet 등 후보의 버전·출처 계보 불확실. 상세 데이터 확보가 최대 병목.

- [core-engine-audit-04](../research/2026-12-16-core-engine-audit-04.md) (커밋 02c7087ce3ba06d8ea859ec53702636e09d5e2b6): Carson set19 고정 SHA의 19.1 계열 JSON 4개 직접 파싱. 실제 export 88 champions/45 traits/91 items/31 augments, meta counts와 다름, 최신 19.2 데이터 아님. 공식 19.2 노트의 4개 필드 앵커(Ziggs/Ashe/Graves/Aphelios) 대조: 16/16 이전 값. 자체 [patch_anchor_audit.py](../research/experiments/patch_anchor_audit.py) 및 최소 사실 관측 JSON, [Actions 실행](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49698730823) success, unit test 5건 통과 및 역사적 4개 스냅샷 이전값 검출. 부분 일치로 최신/출시 승인하지 않음.
- 새 유력 프로젝트 Prismatic Playbook(CaoNhatLinh/tft-prismatic-guide, pinned 9d008493889941f871c2144fc655f8dc7e360fba): Tactics.tools 19.1 기반 보정과 19.2 published 상태 분리, DataTFT 팁/상호작용, patch-data 구조 조사. 신규 후보 HexKey(19.2 표시), Tactics.tools 상세 페이지, DataTFT simulator, TFT Flex. 실제 최신 수치 및 권리 미검증. MetaTFT/LoLChess 접근 문제 계속. 운영자 연락 경로는 확인, 연락하지 않음.

## 확정 및 후보

- 사용자 결정: Public 저장소. SHA-1 설정 권장 안내, 저장소 해시 방식 자체는 별도 검증하지 않았다.
- 핵심 목표: 한국어 웹앱, 조건별 최적 3신기 및 DPS 비교. 일반 TFT/일반 완성 아이템 우선은 초기 설계 범위.
- TypeScript, 이벤트 기반 또는 틱 모델, React, 브라우저 병렬 계산은 연구 후 선택할 후보.
- 프로젝트 라이선스와 제품 배포 미결정.

## 미완료 및 차단

- 공식 19.2 공개 확인. 한국 라이브 빌드/핫픽스/상세 전투 데이터 미확인. Data Dragon 공식 카탈로그 실제 확보·재현 성공이나 전투 수치/효과 원본 부족. 기존 CDragon 경로는 세트19 부재, LoLChess 자동 접근 실패. 새로운 허용 데이터 경로 필요.
- 기존 Teamfight Simulator 조회 최신 커밋은 2024-03-16, README는 6.5 기준. package.json에 ISC 표기 있으나 LICENSE 및 LICENSE.md 미조회. 실제 코드/의존 권리/실행 감사 미완료. 직접 재사용 보류.
- TFTraits 실제 기능·계산 방식 미검증. Fight Lab의 WASM/자료 라이선스 및 버전 미확인. tft_rl MIT의 전투 테스트 83개 3회 통과 및 자체 890회 DPS/조합 실험 성공. Python headless adapter 유력, 전체 엔진 채택/19 전환/브라우저 성능 미결정.
- 전투 수식·타이밍·효과·상호작용 및 관측 미검증.
- G0~G6 제품 전체 미통과. G0/G1 일부 공식 카탈로그 접근 및 패치 필드 감시 증거 확보. 합성 연구 반례 2건 PASS, tft_rl 83개 제한 테스트 3회 PASS, historical fixture 독립 DPS adapter 890회 PASS; 패치 앵커 5개 단위 테스트 및 16개 역사적 필드 비교 PASS; 실제 제품 엔진/게임 일치 테스트는 없음. 계산 정확도 주장 금지.

## 다음 작업

1. #2 DATA-01/02: HexKey/Tactics.tools/MetaTFT 등의 정상적인 상세 데이터 제공 및 이용 권리, 19.2 실제 빌드 및 필드별 앵커 확인. 최신 전체 자료가 막혀도 대표 챔피언 최소 검증 데이터(스탯/스킬/타이밍/일반 아이템 효과)부터 확보. 공식 노트의 변경 의도만으로 전체 최신 스냅샷이라고 부르지 않는다. 사용자 제공 정상 브라우저 저장 또는 운영자 허용 경로를 대안으로 유지.
2. #1 RES-01: 검증된 tft_rl adapter 확장(0~3슬롯·고정 아이템·장착 순서·피해 귀속), 후보/시드별 성능 및 검증. 세트별 결합부 최소화. 데이터가 없는 부분은 합성 시험으로만 명시.
3. RES-02/#3 RULE-01/02: DataTFT, Carson, Prismatic Playbook의 상호작용 가설을 실제 게임/공식 근거 및 독립 테스트와 연결. Lulu의 on-hit 적용과 Kayle 타이밍은 값뿐 아니라 동작 검증 대상.
4. ADR-01: 검증된 데이터·규칙·재사용·정확도·성능 근거를 토대로 제품 엔진 및 스택 결정. 전체 데이터 확보가 아니라 검증된 대표 범위로 첫 수직 슬라이스를 시작. 기존 성과 최대 활용.

계획만 늘리지 않고 구체적 검증 증거/코드/테스트를 남긴다.
