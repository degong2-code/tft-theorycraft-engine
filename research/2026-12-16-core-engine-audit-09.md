# 핵심 엔진 감사 09 — 독립 시간 스케줄러와 MIT 전투 코어의 실제 결합

2026-12-16 KST. audit 08의 시간 처리 차이를 분리하기 위한 연구 실험. 실제 TFT 19.2 또는 완전한 19.1c 모델이 아니다.

## 변경과 실행 증거

- 작업 브랜치 `work/timing-adapter-20261216`, main 기준 `24284be2a8a8b4ff1fb03dc3b4363569d8e3cab7`. 구현 commit `df0b2c40ff50342e549dfc3e059661e1957cc441`.
- `research/experiments/explicit_clock_adapter.py` blob 983aeda7c4808c47d7f5b0eb4a9adbb87d1636ed. `.github/workflows/clock-adapter.yml`은 해당 브랜치 push에서 별도 검증.
- [Actions 실행](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49720241965), job 153161800276 success 및 실제 로그 확인. 기준 모델 7 tests 재통과, 독립 adapter 14개 시나리오 PASS. 2026-12-16 04:41 UTC.
- 외부 엔진 calebyhan/tft_rl MIT, 고정 SHA bf0ddd3bd54bac6c88439fdde0b13aa8ca189ca5. 외부 코드 및 원시 fixture를 공개 repo에 복제하지 않음. 동일 sparse checkout/격리 container에서 사용.

## 구조

기존 일반 tick loop는 그대로 두고, 제한된 단일 공격자 실험에서 외부 Fraction 기반 우선순위 큐가 공격 시작·발사·적중·후딜·시전 시작·발사·착탄·행동 재개 시간을 관리한다. 실제 엔진의 derived_stats, _land_attack, _try_cast, effect registry, grant_mana, deal_damage를 연결. 시전 등록 hook에서 후속 이벤트를 예약한다. 마나 lock 경계는 정확한 rational deadline을 기존 float 속성으로 투영한다. 독립 reference simulate()는 실제 실행 후 검증에만 호출한다. 원본 reference 이벤트를 재생하지 않는다.

비교: adapter의 공통 timestamp/kind/damage/resource multiset과 독립 기준 전량 대조, 실제 MIT 로그의 기본 공격/패시브/스킬 피해·마나·시전 이벤트 및 대상 HP 감소와 비반올림 damage_dealt 별도 대조. 실제 엔진 로그 시각은 4자리 반올림. spawn은 추가 trace 이벤트(기준 모델에 없음), 실제 원거리 투사체 객체가 아님. 같은 시각의 hook 순서 동일성을 검증한 것은 아님(기존 engine mana before ability hook). 일반 tick_index가 아니라 event index 사용.

| 시나리오 | 공격 적중 | 시전/착탄 | 최초 시전(초) | DPS |
|---|---:|---:|---:|---:|
| 역사적 가설 10초 | 7 | 1/1 | 6.7143 | 73.2 |
| 20초 | 14 | 2/2 | 6.7143 | 73.2 |
| 30초 | 20 | 4/3 | 6.7143 | 70.833333 |
| 공개 passive delta만 적용 10초 | 7 | 1/1 | 6.7143 | 69.0 |
| recovery 제거 10초 | 7 | 1/1 | 6.2843 | 73.2 |
| 첫 적중 전 종료 | 0 | 0/0 | — | 0 |
| 최초 시전 시각에 종료 | 5 | 1/0 | 6.7143 | 52.872340 |
| 첫 착탄 0.0001초 전 종료 | 5 | 1/0 | 6.7143 | 47.243975 |
| 첫 착탄 시각에 종료 | 5 | 1/1 | 6.7143 | 78.517110 |
| 3초 cast impact delay | 7 | 1/1 | 6.7143 | 73.2 |
| 시작 마나 48/lock 3초 | 7 | 1/1 | 1.0 | 73.2 |
| 빠른 cadence 가설 | 10 | 1/1 | 4.75 | 94.5 |
| 긴 auto flight 가설 | 7 | 1/1 | 6.8843 | 73.2 |
| 즉시 cast impact 가설 | 7 | 1/1 | 6.7143 | 73.2 |

첫 착탄 직전 355 vs 착탄 시점 590 피해. 같은 235 피해의 포함 여부를 정확한 horizon으로 검증. 기존 #10의 7.32~7.45초와 달리 시간 기준 가설을 adapter가 재현. 이는 가설과의 일치이며 실제 게임 정확도는 여전히 미검증.

## 경계 및 다음 작업

- 전체 MIT loop 대체가 아니다. 이동, 죽음/취소, in-flight overlap, 주기/상태 만료, 동적 공속, 아이템 장착, 확률적 crit 및 다중 대상이 없는 경우만 실행. _land_attack/_try_cast 등 private seam이므로 upstream 변경 시 회귀 필요. launch/cast_spawn은 adapter trace; launch hooks/실제 projectile actor 미연결. 실제 stat/effect/damage/마나 및 HP 관측은 검증.
- 0.3183초 spawn은 historical 근거에 기반한 trace 가정, cast impact delay .8은 이전 기준의 가정. 실제 거리나 공속 scaling 규칙으로 승인하지 않음. 빠른 cadence/긴 flight는 합성 민감도 검사.
- 다음 구현은 동일 clock에서 동적 효과/공속 변화와 launch/hit snapshot을 결합하는 제한 모델, 기존 status/periodic/expiry를 명시적인 수명·이벤트 계약과 연동. 현행 데이터의 불확실성과 실제 게임 관측은 별도 해결. 아직 제품 ADR/출시 허용 없음.
