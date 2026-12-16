# 핵심 엔진 감사 18 — 모렐로노미콘 및 실제 최대 HP 기반 지속 피해

2026-12-16 KST. 역사적 19.1c 연구, 현행 게임 추천 아님.

## 원천 및 재사용
- Carson pinned f04d3276e695eebd4fe7f57f826f0dc1402fb978, build rls-19.1.0.6110175.Set19.Shipping.live.json, blob 013c3d134eb6b6c71a90958c893c56211c4ba634의 DA_Morellonomicon 직접 재파싱: HP150, AP0.2(표시20%), ManaPerSecond1, BurnPercent1, WoundPercent33, duration10. GE_Burn period1/stack limit1/NeverReset/no tick on application, GE_Wound stack limit1. Audit17 LBB 보조 19.2 표 사실값과 일치하나 라이브 원시 검증 아님. 원문/외부 코드 무단 복사 없음.
- calebyhan/tft_rl MIT pinned bf0ddd3bd54bac6c88439fdde0b13aa8ca189ca5의 engine/effects.py morellonomicon ON_HIT, combat.py apply_burn, _advance_burns/_advance_one_burn, apply_grievous_wounds, deal_damage, unit.py healing_reduction/tick_statuses 실제 본문 감사. 기존 tests/test_item_effects.py의 burn true damage/expiry/weaker overwrite/crit suppression/wound/heal 관련 테스트 읽음; upstream 전체 suite는 이번 실행 아님.
- 신규 burn_slice.py: 실제 upstream 등록 hook 직접 재사용, BurnSimulator에서 명시 NeverReset 정책을 전달하고 기존 Fraction clock에 target별 tick/expiry 시각을 예약. upstream burn/피해/치유/사망 처리 재사용, 새로운 전투 시뮬레이터 재작성 없음. 동일 시각 tick은 일반 행동보다 먼저(가설), 만료 시각 tick 포함, 재적용 시 phase 유지, 만료 후 새 phase. burn은 true/noncrit/trigger_effects=False, 주·부 대상별 효과, 비인접0. 기존 직스 passive는 outgoing hook 제외. 단일 공격자/동일 burn source에 제한.
- explicit_clock_adapter.build 및 HistoricalClock/SplashClock 확장: target_max_health 명시 입력 및 simulator_cls 주입. 양수 finite HP 검증. DoT 경로는 실제 finite HP 필수, 100만 HP 더미 기본값은 기존 비DoT harness만 유지. 평가용 무한 체력에 실제 max HP를 섞지 않음. 실제 max HP와 현재 HP는 별도 의미, HP loss 합산/고정 시간 분모. 고정 생존 범위 내 oracle 사전검사 및 actual runtime 사망차단. 저체력 시 retarget/전체 전투 모델은 아직 구현 안 됨; 경계 harness에서만 실제 사망과 과잉피해 처리 검증.
- 독립 Fraction oracle은 각 대상의 refresh interval union 및 최초 hit anchor 정수 tick을 구성, 직접 피해/저항/마나/AP는 기존 oracle 재사용. 실제 engine log timestamp/대상/피해량, raw true 및 crit flag, HP/누적 피해/마나/AP/wound/burn 상태 대조. 서로 다른 최대 HP의 target마다 1% 적용. 1~3 copy의 burn 강도와 wound는 비중첩, 마나/AP에 의한 공격/시전 시점 변화는 별도. Wound는 upstream 여러 status의 strongest projection을 사용, 원시 single stack object 동일성까지 입증한 것은 아님.

## 실제 CI
구현 d815a415b9f667eb54ff39679cd3f7ee8cfc0a10, [run #16](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49736045135), job 153213254291 completed/success, 원본 로그 203130자 직접 조회. 신규 29회 PASS(6 loadouts×2 durations×2 max HP vectors=24, 1/2/3 copy boundary=3, oracle/runtime reject=2), 이전 23 unit+151 통합+338 혼합+4620 민감도 실행 PASS. 합계 5161, 중복 실행 포함, 실제 게임 관측 횟수 아님.

## 경계 검증
1000/2000 HP 대상, MR100, 0초 첫 적중, .5초 첫 대상 갱신 및 두 번째 대상 첫 적중. direct raw100→50, burn 각각 10/20. 첫 대상 1초에 tick(갱신해도 지연 없음), 두 번째 1.5초 tick. 첫 대상 1~10초/두 번째 1.5~10.5초 각각 10틱, 총300 burn; 10.5초 wound/burn 만료, 20초까지 추가 tick0. 1/2/3장착 결과 동일. 상처 상태에서 30 heal→20.1. 20초 재적용 후 현재 HP5, 21초 burn raw10→실제 HP loss5 및 사망, 25초까지 추가 피해0. 사망 후 retarget 일반화 아님.

## 실제 결과
2성 역사적 직스, 주 armor/MR100, 인접 MR100/50, 비인접 MR100. 최대 HP A=(20000,12000,16000,1000), B=(12000,20000,12000,1000). 생존 검증을 위한 의도적 고체력 실험값이며 일반 TFT 실제 대상 체력이라고 주장하지 않음. 30초 결과:
| 장착 | A 주 DPS | A 전체 DPS | A burn 누적 | B 전체 DPS | B burn 누적 |
|---|---:|---:|---:|---:|---:|
| 없음 | 35.417 | 47.667 | 0 | 47.667 | 0 |
| 모렐로 1 | 239.533 | 464.467 | 11960 | 416.467 | 10520 |
| 모렐로 2 | 246.400 | 483.933 | 12240 | 437.267 | 10840 |
| 모렐로 3 | 259.533 | 506.867 | 12240 | 460.200 | 10840 |
| 라바돈+모렐로+쇼진 | 295.247 | 584.367 | 12800 | 540.367 | 11480 |
| 대천사×2+모렐로 | 308.977 | 584.893 | 12240 | 538.227 | 10840 |

A/B에서 후자의 두 혼합 조합 전체 DPS 우열 변화. 이 6개 선택 사례는 전수 탐색이 아니며 공허 미포함. 10초 결과 및 대상별 실제 피해 로그는 CI JSON 참조. 고체력으로 인한 burn 비중 과대 해석 금지.

## 남은 경계
- 기존 HP 100만 더미를 burn 기준으로 사용하지 않음. 무한 체력 평가 모드/별도 raw theoretical DPS ledger는 구현하지 않았음. 생존이 불가능한 조건은 지원하지 않으며 후보 제거로 대체하지 않음. 유한 HP의 retargeting, cast batch death, HP scaling, heal/shield 포함 실제 전투는 다음 과제.
- 공허+모렐로 및 붉은 덩굴정령, 서로 다른 공격자/동일 강도·다른 기간 burn 갱신과 귀속, damage amp의 burn 적용, Wound 정확한 소유권/갱신, generic pre-damage duplicate guard 미검증. 같은 시각 및 float boundary 확대 검증 필요. 19.2 빌드/실측 미확인, 제품/전역 최적 차단 유지. PR #4 draft, main 미병합.
