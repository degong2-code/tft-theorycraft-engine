# 핵심 엔진 감사 16 — 역사적 실제 아이템 4종 혼합 전수 탐색

2026-12-16 KST. 역사적 19.1c 직스 및 제한된 아이템/시간 가설. 현행 게임 추천 아님.

## 구현 및 재사용

- 기존 HistoricalClock → SplashClock → ShredClock 경로에 라바돈·쇼진·대천사·공허 정의를 주입. VoidClock은 호환 wrapper. 기존 MIT hook과 대상별 만료/갱신, 스탯, 마나, 피해, 시전, 명시적 적중/인접 계산을 재사용. 새 독립 전투 엔진을 작성하지 않음.
- historical_item_slice.py의 독립 Fraction oracle에 flat AP 입력을 추가하여 공허 AP35가 라바돈의 모든 출처 AP 배율에 포함되도록 모델링. 공허 AS15% 및 regen1/copy도 반영. 기존 시간 가설과 후적용 MR 감소 유지. 별도 interval oracle로 적중 시점별 대상 MR 및 raw→mitigated 피해, AP/마나/시전, 대상 HP와 엔진 피해 로그/packet 수를 대조.
- mixed_item_slice.py의 search/summarize: 실제 연구 pool의 ItemRegistry로 장착 제한 검사, 순서 무관 중복 허용 0~3슬롯 35개 및 exact3 20개(ordered Cartesian→canonical 독립 열거 대조). 이 카탈로그 정의가 실제 TFT의 장착 제약을 완전히 증명하지 않음. 모든 후보의 비중첩 시간 조건을 평가 전 검증. 미지원 후보 자동 생략 금지.
- PRIMARY/TOTAL, EXACT/AT_MOST 순위를 같은 평가 결과에서 독립 정렬. 고정 multiset, 임의 합법 비교(검색 제약 외 가능), 절대 차이/손실률/효율, 주·추가·전체·개별 피해/DPS. 공허 1개 고정 exact10/at-most15, 3개 고정 1후보. 고정 제약 외 비교의 signed loss 허용. 한 혼합 조합의 역순 및 명시적 비인접 적중 비교(모든 순열 증명 아님).
- 구현 e73df91d7b4e4241952a932f4a828d5bf616a4a7, 임의 비교 및 고정 슬롯 개선 d4d6af39ed503b5db3d3b56fbe39aded85a24fe9.

## 실제 CI

- [run #13](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49732511758) job 153201712253 completed/success, 원본 로그 확인.
- [run #14](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49732662320) job 153202204456 completed/success, 원본 로그 85,144자 재조회. 23 단위 tests, 기존 151 통합 실행, 신규 harness 338회 PASS: 6조건×35후보 210회, 기존 3종·공허 단독 직접 회귀 126회, 명시 적중/역순 비교 2회. 이전 실행과 중복 포함, 고유 실제 게임 검증 사례 수 아님. 별도 순위/고정/비교/차단 assertion도 통과. upstream starter 전체 83 tests는 이번 workflow 미실행.
- 로컬 git ls-remote DNS 실패; GitHub connector로 코드 커밋 및 readback, Actions 실제 실행 검증. 강제 push/병합 없음.

## 결과 (역사적 가설)

2성 직스, 무치명타·무특성·무증강, 고정 고체력. 단일은 저항0, 다중은 주 대상과 인접 2·비인접1. 이질 저항 주 armor/MR100, 인접 MR100/50, 비인접 MR100. 아래는 4종 부분집합의 정확히 3슬롯 최고, 6조건 모두 최대3슬롯 결과와 동일. 라=라바돈, 쇼=쇼진, 대=대천사, 공=공허.

| 시간/조건 | 주 대상 leader | 주 DPS | 전체 leader | 전체 DPS | 전체 누적 피해 |
|---|---|---:|---|---:|---:|
| 10초 단일0 | 라×3 | 265.062 | 라×3 | 265.062 | 2650.621 |
| 10초 다중0 | 라×3 | 265.062 | 라×3 | 350.322 | 3503.221 |
| 10초 이질 저항 | 라×2+공 | 139.185 | 라+쇼+공 | 194.586 | 1945.864 |
| 30초 단일0 | 대+라×2 | 280.903 | 대+라×2 | 280.903 | 8427.081 |
| 30초 다중0 | 대+라×2 | 280.903 | 대×2+쇼 | 412.177 | 12365.320 |
| 30초 이질 저항 | 대+라+공 | 156.902 | 대+라+공 | 223.818 | 6714.530 |

30초 이질 저항 전체 기준 비교: 쇼진 1개 84.566667 DPS, 최고 대비 139.250984 DPS 차이, 손실 62.2163%, 효율 37.7837%. 공허 고정 검색에서 라바돈+쇼진(고정 조건 외 비교) 142.366678 DPS, 차이 81.450973, 효율 63.6083%.

## 경쟁 가설 및 한계

후적용 baseline과 적격 피해 전 MR 감소 대안을 독립 oracle에서 비교. 6조건×2목적의 EXACT leader는 동일. 10초 이질 저항 전체 194.586→198.761, 30초 이질 저항 전체 223.818→233.127. 이 대안은 실제 엔진에서 별도 실행한 것이 아니며, 단일 가설 비교로 순위 안정성 또는 실제 게임 규칙 확정 불가. 30초 단일0 주 1·2위 간격 0.172693 DPS, 30초 이질 저항 전체 간격 3.767664 DPS. 타이밍, 복수 AP 배율, passive eligibility, regen/lock/overflow 등 다른 불확실성은 미검증.

공식 최신 패치 목록 19.2 (2026-12-15 UTC 게시) 재확인: https://teamfighttactics.leagueoflegends.com/en-us/news/tags/patch-notes/ . Carson set19 실제 HEAD f04d3276e695eebd4fe7f57f826f0dc1402fb978 및 builds/index.json 재조회 결과 최신 19.1c 그대로. 현행 상세 데이터 및 한국 live/핫픽스 매핑·실제 전투 관측 미확보. 전체 일반 완성 아이템 탐색/게임 검증/출시 차단 유지. 다음은 P0-2 가정 민감도, 지속 피해/유한 체력 및 고공속/치명타 실제 아이템 연결, 19.2 근거 확보 병행. 기술 스택 미확정.
