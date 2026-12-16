# 핵심 엔진 감사 01 — DPS 목적함수, 확률적 발동, 재사용 경계

2026-12-16 KST. TFT 작업 재개. 사용자 지시: 가능한 기존 성과 최대 활용. 이번 단계는 기존 엔진의 실제 계산 의미를 식별하고 독립 검증 사례를 만드는 작업이다. 외부 코드 복제 또는 실제 게임 검증 완료 보고가 아니다.

## 1. Carson set19 — 정확한 소스 버전 고정

Repository: https://github.com/carsonhu/tftsimulator/tree/f04d3276e695eebd4fe7f57f826f0dc1402fb978
GitHub commit 조회에서 set19 브랜치 HEAD = f04d3276e695eebd4fe7f57f826f0dc1402fb978 (2026-12-10 23:05:30 UTC, 공개 배포 커밋). 19.2 지원 증거 없음. 기존 조사에서 브랜치 ref만 사용한 한계를 해소했다. 이후 동일 SHA에서 원문 조회.

| 파일 | Blob SHA | 확인 사항 |
|---|---|---|
| simulator.py | 3287597738e993736ec1243b31156ff9dd2d996c | 한 공격자만 update; 더미 효과 만료/리스폰 처리; duration을 TPS에 맞춘 틱 반복 |
| stats.py | 092c97a20862b5860fa5f884083e9991389e938e | 순서가 있는 modifier channel, 가산·합산 배율·복합 배율·최종 가산·상하한·다른 속성에 의존하는 modifier |
| events.py | 0999a0e40a6170cf63798b490819275043c16890 | 발사·치명타·피해 전후·적중 태그, 아이템/특성/증강 귀속 |
| buildstore.py | 6feebfc08c82e46a5f1f37ef8133dd9453b0e1e2 | 빌드별 스탯·성급·역할·스킬 곡선·타이밍·아이템/특성/증강 테이블; 명시적 누락 오류 |
| champion.py | c5f4bf65a10c1839f64c698a2b40a389cfe15303 | 공격 시작·발사·적중·마나 잠금·시전·예약 이벤트; 0.25초 마나 재생 모델; 기대 치명타 피해와 누적 발동 |
| sim_entry.py | 3fbbe2f555571b51d9b88adb6f87eb60a3771bcc | 구간별 DPS 목적함수, 고정 대상 및 layout, 한 추가 효과 비교 |
| items/craftables.py | 93f23402d46afd202e6cf68bc54d0eb79b62b9df | 일반 완성 아이템별 효과 클래스, 치명타 발동형 버프 및 중첩 |
| layout.py | 8a562c68d29a6b4135e42bb7f82719f325dfdb77 | 배치 유형, 거리, 직선/인접/연쇄 타격 |
| stacking.py | 20ec6ec9b01506395577f7cd21710fe11026fb79 | 대상 중첩 없음/유지/리셋 및 체력 임계 리스폰 |

### 1.1 핵심 차이: 목적함수

sim_entry.py 260~269 및 479~498: 기본 DPS 창 10~20초, 20~30초. 피해 d가 시간 t에서 발생하고 비교 종료시각이 [a,b]에서 균등하다는 해석 아래 각 이벤트 기여는 d*ln(b/max(t,a))/(b-a) (t<=b). 이는 누적 피해/전투 종료시각의 구간 평균이다. 단순 30초 총 피해/30 또는 20~30초 동안 실제 발생한 피해/10과 다르다. 일부 출력은 정수화된다. 사용자 입력 duration도 최소 마지막 DPS 창 종료까지 확장한다.

우리 기본 목적은 사용자가 지정한 T에서 E[D(T)]/T. 구간 평균을 별도 선택지로 도입할 수 있지만 같은 DPS로 혼용하지 않는다. 비교 전 구간/분모/반올림을 통일해야 한다.

### 1.2 핵심 차이: 확률 근사

champion.py 337~375: 타격의 치명타 기대 피해를 직접 계산하고 치명타 확률 누적 카운터가 1에 도달할 때 발동 이벤트를 발생시킨다. items/craftables.py 246~268에는 치명타 이벤트를 구독하여 일정 시간 중첩 가능한 피해 증폭 효과를 부여하는 아이템 구현이 있다. 기대 피해 자체는 선형 조건에서 정확할 수 있지만, 확률적 발동이 후속 상태를 바꾸면 누적 근사가 실제 확률 분포/기대 결과와 일치한다는 보장은 없다. 이는 특정 현행 아이템의 오차를 측정한 결과가 아니라 모델 검증이 필요한 이유다. 실제 게임의 난수/보정 방식은 별도 확인.

### 1.3 핵심 차이: 전투 범위

simulator.py 16~44 및 stacking.py: 공격자 중심의 고정 더미 실험으로, 모든 상대의 AI/공격/CC를 실행하는 완전한 양 팀 전투가 아니다. 적 체력 조건 및 중첩 리셋 모드는 실제 유한 HP 전투와 구분해야 한다. layout.py의 직선 조준은 적중 수 최대화 방향을 찾는 정책을 포함하며 실제 게임의 모든 스킬 조준 규칙으로 일반화 불가. sim_entry.py 479~498과 기존 sim_core.py에서 기본 구성에 추가 아이템/버프를 하나씩 비교하는 경로 확인. 전체 합법 3슬롯 조합을 최적화하는 경로는 이번 감사에서 확인되지 않았다.

### 1.4 활용 결정 (잠정)

- 매우 가치 있음: 공격 시작/발사/적중/마나 지급 분리, 효과 처리 순서/태그, 빌드별 역할 및 스킬 파라미터, 범위 제한이 명시된 단일 공격자 실험, UI와 엔진 독립 구조.
- 독립 검증 필요: 고정 TPS, 마나 지급 시점, 스탯 순서, 실제 치명타 발동 규칙, 타겟 조준, 피해 계산식, 빌드 데이터 provenance.
- 직접 사용 금지 상태 유지: 공개 배포본이지만 라이선스 미확인. 구현 아이디어와 검증 질문만 기록. 작성자에게 권한 문의할 수 있으나 허가 없이 복제/재배포하지 않는다.

## 2. MIT 후보 tft_rl — 실제 코드 및 테스트 구조

Repository: https://github.com/calebyhan/tft_rl/tree/bf0ddd3bd54bac6c88439fdde0b13aa8ca189ca5
기존 LICENSE 확인: MIT. 다음 파일의 원문 조회 완료(실행 전).

| 파일 | Blob SHA | 의미 |
|---|---|---|
| pyproject.toml | 97c1bc1009e1f6c0f2b3b79d76491131ba278c66 | Python >=3.12, 기본 runtime dependencies 없음, pytest/병렬 테스트와 RL 의존성 선택 분리 |
| engine/stats.py | 43c4824c2f3ac2c5dc63986c5f5e011b69e9b424 | StatBonuses, 파라미터 변환, DerivedStats, derive_stats |
| engine/attack_sessions.py | a9aa4969dc404a43ace5ceceb462a5eb763ce585 | 공격 session의 생성·취소·유효 조건 |
| engine/effects.py | 08332090943b050368bd958a59c00b7df4952cd6 | effect registry, hook, 파라미터 validator, 구현 여부 조회, 미지원 ID 검출; 개별 효과 구현 |
| tests/test_combat.py | 9b4464264007b248ac0dd4c49cbbe1576c70e217 | 1025행, 실제 테스트 정의 목록 확인. 재현 시드, 전역 RNG 격리, 타겟 유지/전환, 공속 변화, CC, 발사체 소멸, 마나/피격/시전 등 |

현재 Python 코어는 외부 런타임 패키지가 필요 없는 구조라는 점에서 headless 및 Pyodide 후보 가치가 상승했다. 다만 실제 import, 데이터/fixture 권리, 성능, 현행 세트19 규칙 호환성을 검증하지 않았다. 모듈별 재사용 경계는 dependency graph와 실제 실행 후 결정. 미지원 효과를 no-op 처리하는 경로는 전역 최적화 모드에서 차단해야 한다. 테스트 이름 존재와 테스트 통과/게임 일치를 구분한다.

## 3. 실제 실행한 독립 실험 (합성 입력)

신규 자체 코드: research/experiments/model_counterexamples.py
로컬 Python 실행 완료. SHA-256: 58732ff39998c4b771e84a3bc81b3575ef8c016e7d36422140696a9eab5dd706.
실제 TFT 상수·외부 소스코드 없음.

| 사례 | 결과 |
|---|---|
| A: 0초 100피해 / B: 25초 150피해, 30초 고정 DPS | A=3.333333, B=5.000000 → B 우위 |
| 동일 이벤트, 종료시각 20~30초 균등 평균 DPS | A=4.054651, B=2.734823 → A 우위 |
| 합성 치명타 연쇄: 2회 타격, 독립 50% 치명타, 첫 치명타가 다음 타격 20% 증폭 | 4개 경로 완전열거 기대 총 피해=315 |
| 기대 피해 + 2회째에만 확률 누적 발동, 이후 타격에만 버프 | 총 피해=300, 실제 합성 기대 대비 -4.761905% |

PASS: 두 독립 반례. 실제 TFT 계산이나 외부 엔진 실행 테스트가 아니다. 향후 optimizer와 engine의 회귀 검증에 사용한다. 평균값과 확률적 상태 전이의 구별을 품질 게이트에 포함.

## 4. 현행 패치 및 정보원 추가 검증

- 공식 19.2: https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-2/ (2026-12-15 19:00 UTC). 공개 노트 재확인. 실제 한국 빌드 미확인.
- CommunityDragon 탐색기 https://explore.communitydragon.org/lol/latest/cdragon/tft/?C=M&O=D : 조회 결과 16.24, 12월 10일 언어별 파일(ko_kr 포함) 목록이 있으나 도구 설명은 Set 18이라고 표시. 일부 다른 서비스는 같은 CDragon 계열을 Set19 자료 출처로 주장. 경로/날짜만으로 세트19 데이터 존재를 확정할 수 없음. payload의 실제 set/mode/id와 원시 해시 필요.
- https://tftraits.com/ 검색 결과는 Set19 DPS 도구 표시, 직접 open 응답은 Set17. https://www.tftclimb.com/en/tools/tft-dps-calculator?c=kayn 직접 조회 실패. https://tftalphasim.com/en 검색 결과에 19.2, 패치 노트 https://tftalphasim.com/en/patch-notes 는 PBE Sync 표기. 실시간 19.2 독립 비교에 사용하지 않음.
- 신규 후보 https://tftset.com/about, https://tftcodex.com/set-19/ : 게임 데이터 출처 후보. 전자는 직접 조회 실패, 후자는 검색 결과상 12월14일 기준. 원시 데이터/권리/라이브 빌드 미검증.

## 5. 다음 실행 순서

1. tft_rl pinned MIT 코드의 실제 clone/import/test 가능한 네트워크 경로 검증. 외부 코드 원본을 현재 공개 저장소에 무단 적재하지 않는다. Python headless 프로토타입의 dependency와 Set19 migration 비용을 측정.
2. tftkit 실제 builder 데이터 병합과 데이터 source probe, 세트/빌드 충돌 검사. 공식 원시 확보 전 19.2 계산 주장 금지.
3. Fight Lab Rust source/테스트/데이터 provenance 확인. 후보 검색 및 비교 계속.
4. 같은 버전·조건에서 외부 제품의 원시 이벤트와 동일 목적함수 결과를 비교. 치명타 상태 변화/누적 효과/유한 HP/다중 타겟을 독립 실험.
5. 모듈별 라이선스와 재현·성능 근거로 ADR-01. 아직 스택 및 직접 재사용 미결정.

이번에는 연구 자체가 구체적인 목적함수/확률 반례를 산출했다. G0~G6 및 실제 TFT 엔진 검증은 미통과. RES-01/02/DATA/RULE 이슈 유지.
