# 핵심 엔진 감사 10 — 동적 공속, 주기 효과 및 투사체 스냅샷

2026-12-16 KST. audit 09의 정적 타이밍 모델을 실제 MIT 아이템/능력치 처리와 결합할 수 있는지 검증. 실제 TFT 아이템 및 게임 규칙 검증은 아님.

## 1. 변경 및 실행

- 작업 브랜치 work/timing-adapter-20261216, Draft PR #4. main 변경 없음.
- 구현 commit ce38afb9eb57faf1e1caf1b238f76173ab4ef845. 신규 research/experiments/dynamic_clock_slice.py, blob 45b64475e14f7e2642ede9339075b751af1d75c7. explicit_clock_adapter.py의 build에 선택 장착 아이템 및 ability_id 주입을 추가하여 공통 초기화 재사용.
- [Explicit clock adapter #2](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49720703522), job 153163306616, completed/success 및 실제 로그 확인. 독립 기준 7 unit tests, 기존 adapter 14 시나리오 재통과, 신규 dynamic 8 시나리오 PASS. 실제 MIT upstream calebyhan/tft_rl 고정 SHA bf0ddd3bd54bac6c88439fdde0b13aa8ca189ca5, 동일 격리 환경. 전체 upstream 83 테스트는 이번 workflow에서 실행하지 않았음.

## 2. 시간 및 효과 계약

- 실제 ItemDef를 장착하고 기존 ItemRegistry, PERIODIC hook 등록/dispatch, StatusEffect, native modifier projection, tick_statuses(0)의 정확한 만료/cache invalidation 및 _land_attack의 실제 피해/마나/패시브 처리를 재사용. 기존 엔진의 주기적 tick dispatch 자체를 사용한 것은 아니다. 외부 clock에서 명시적으로 pulse를 호출한다.
- 가상 아이템의 각 pulse는 독립적인 AS +0.5, normalized AD/AP +0.5(가상 기본 AS1, AD/AP100에 대한 +50) 상태를 지정된 시간만큼 부여한다. 중복 copy는 각각 hook을 발동. 실제 아이템 값/중첩 규칙 아님.
- 정확한 Fraction deadline을 관리하고 매 이벤트에서 소유 상태의 remaining을 절대 deadline으로 갱신. [start,end) 유효 구간, 동일 시각 만료 → pulse → 공격 시작 → 발사 → 적중. 다른 상태가 있으면 assertion. 같은 상태명이라도 독립 copy의 만료는 별도.
- 공격 시작 시 AS로 주기 및 windup을 결정하고 현재 공격 주기를 재조정하지 않는 가설. 발사 시 AD 스냅샷, 적중 시 passive AP 재평가, flight 0.25초 고정. AS1~2 및 비중첩 공격만 지원. 실제 게임의 스냅샷/공속 변화 타이밍 확정 아님.
- 독립 oracle은 이벤트 큐나 엔진을 호출하지 않고 시간별 활성 구간의 개수로 스탯, 공격 시각, 피해를 계산한다. timestamped trace 대조 및 실제 MIT damage log/비반올림 damage_dealt/HP 감소/종료 상태를 별도로 검증. 코드 주석의 closed interval 표현과 달리 구현의 구간은 반개구간 [start,end)이다.

## 3. 실제 결과

| 시나리오 | 시간 | 적중 | 피해 | DPS |
|---|---:|---:|---:|---:|
| 가상 무장착 | 4 | 4 | 560 | 140 |
| 주기 버프 중첩(1장) | 4 | 5 | 880 | 220 |
| 적중과 동시 만료 | 0.5 | 1 | 190 | 380 |
| 적중 직전 종료 | 0.4999 | 0 | 0 | 0 |
| 2장 독립 발동 | 4 | 5 | 920 | 230 |
| 만료와 동일 시각 재부여 | 4 | 5 | 910 | 227.5 |
| 발사와 동시 만료 | 1 | 1 | 140 | 140 |
| 종료와 동시 만료 | 0.75 | 1 | 210 | 280 |

모두 PASS. 시나리오별 pulse schedule도 일부 다르므로 1장/2장 결과를 같은 조건의 순수 중복 장착 효율로 비교하지 않는다. 종료 시 AS는 모두 1로 복귀했으나 적중 직전 종료 시나리오는 아직 유효한 버프가 있어 1.5.

### 스냅샷 및 동시 시각 반례

0초 공격 시작(AS1), 0.25초 pulse 및 발사(AD150), 0.5초 buff 만료 및 적중. 발사 시 AD를 보존하므로 150 물리 피해, 적중 시 AP100의 40%인 40 마법 피해. 합 190. 적중 직전 horizon=0.4999에서는 피해 0. 발사 시 전체 스탯을 저장하는 가설이라면 150+60=210, 적중 시 전체 스탯 재평가라면 100+40=140. 각 가설은 20 또는 50 피해의 차이를 발생시키므로 효과별 평가 시점을 명시해야 한다. 실제 게임의 적용 방식으로 승인한 것은 아님.

## 4. 판단과 제한

기존 native stat 및 상태 시스템을 별도 시간 모델에서 활용할 수 있다는 실제 근거 확보. 다만 fixed clock과 dynamic clock이 별도의 연구 코드에 존재하며, 실제 제품에 두 스케줄러를 병존시키는 결정을 하지 않았다. 다음은 공통 scheduler/event contract에 통합하고 dynamic AS + cast/mana + 실제 item effect를 함께 검증하는 것. 기간 만료와 periodic hook은 이번 제한 scope에서만 검증. 공속 변화 도중 공격 진행률 재계산, cancellation, crit, target death, overlapping flight, shields, movement, general status effects는 아직 미구현. 현재 private API 의존, pinned upstream 유지 및 회귀 필요. 실제 게임 19.2 원본 및 관측 미확보. 연구 가설을 현행 데이터로 선언하지 않음. G0~G6 전체 제품 미통과, 제품/전역 최적 출력 차단 유지.

다음 단계는 단일 scheduler로 통합한 제한적 직스 모델에서 공격 및 스킬 진행 중 변하는 공속/AD/AP/마나를 연결하고, 검증된 작은 아이템 부분집합의 조합 탐색까지 연결하는 것이다. 실제 데이터/게임 검증이 없는 경우 명시적 historical/synthetic 연구 결과로만 제한한다.
