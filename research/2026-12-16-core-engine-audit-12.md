# 핵심 엔진 감사 12 — 실제 아이템 3종 역사적 연구 모델

2026-12-16 KST. 실제 세트19 아이템 정의를 제한된 통합 엔진에 처음 연결했다. 현재 라이브 게임 재현, 19.2 데이터 승인 또는 실제 최적 3신기 주장이 아니다.

## 1. 출처 및 적용 범위

Carson set19 pinned f04d3276e695eebd4fe7f57f826f0dc1402fb978의 builds/rls-19.1.0.6110175.Set19.Shipping.live.json (blob 013c3d134eb6b6c71a90958c893c56211c4ba634) 직접 파싱. 필요한 사실값과 연산 의미만 자체 구현, 외부 원시 데이터 및 코드를 복제하지 않음.

| 아이템 / source ID | 역사적 사실값 | 연구 모델 |
|---|---|---|
| 라바돈의 죽음모자 / DA_RabadonsDeathcap | AP +60%, 모든 출처 AP +15%; raw channel 1 MultiplyAdditive 및 AddFinal 보정 | 기본 AP100 포함 총 AP에 1+0.15*n 배율. 기존 MIT 정규화 AP 기준에 맞춰 원시 보정항을 그대로 이식하지 않음 |
| 쇼진의 창 / DA_SpearOfShojin | AD/AP +18%, 초당 마나 1, 공격당 마나 +5 | 실제 ItemDef stat 및 ON_ATTACK hook, 0.25초당 0.25 mana 가정 |
| 대천사의 지팡이 / DA_ArchangelsStaff | AP +30%, 초당 마나 1, 5초마다 AP +20% | ItemDef stat, 5초마다 PERIODIC native AddBase .2, 전투 내 독립 누적 |

교차 자료: Riot 19.1 공식 https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-1/ (라바돈/쇼진 변경), https://tactics.tools/ko/info/items 및 https://tft-boost.net/ko/tierlist/items (검색 색인), https://lum.gg/tft/items/set19/archangels-staff 및 https://op.gg/tft/meta-trends/item/DA_ArchangelsStaff?detailsTab=items (19.1c 검색 색인). 직접 tft.tools open은 Set17 캐시이므로 현재 검증 제외. Riot 19.2 공식 https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-2/ (2026-12-15 19UTC) 공개 검색 색인에서 Nashor AS 10→15 등 확인. 위 3개 아이템의 변경 미기재는 전체 라이브 필드 일치 증거가 아님. LUM.GG의 일부 영문/한국어 챔피언 및 아이템 페이지는 12/16 19.2 색인 확인, 직스 대만어 페이지는 12/2 19.2 PBE 표기 및 이전 passive37. 버전 배지의 혼재, 직접 라바돈 페이지 open 실패. 실제 19.2 빌드/원본/권리 미확인.

추가 원시 발견: 구인수 base AP10%, AS10%, 매초 AS7% 누적 (MultiplyAdditive); 내셔 base HP150/AP15%/AS10%/crit20%, 공격당 마나2+crit 추가2, 19.2 공개 AS15%; 푸른 파수꾼 raw 19.1c에는 AD/AP15%/regen6/start10, Riot 변경 문구와 해석 대조 필요. 이번 구현에는 포함하지 않음. 구인수 고공속에서는 기존 recovery/flight 비중첩 조건을 벗어나므로 먼저 시간 모델의 범위를 늘린 후 연결.

## 2. 구현

research/experiments/historical_item_slice.py, 기존 unified_clock_slice.py의 regen 이벤트 추가. 실제 pinned MIT ItemDef, registry, native stat reducer, ON_COMBAT_START/PERIODIC/ON_ATTACK 및 피해/마나/시전/HP 처리 재사용. 초기 실패 [run #6](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49725269736): upstream CombatSimulator 생성 중 combat start hook이 호출되므로 research_clock 아직 없음. 라바돈 hook을 생성자 독립 상태 등록으로 수정하고 기존 상태를 clock이 소유하도록 채택; 수동 중복 dispatch 제거. 별도 독립 Fraction 시간/마나 ledger 및 AP 수식과 모든 공통 trace, 실제 피해 로그, cast/mana ledger, 종료 AP/mana 및 HP 감소 대조. 부동소수점 차이는 허용 오차로 비교. 동일 시각 regen/periodic은 action 이전, 마나 잠금 중 regen 폐기, overflow 유지, idle 즉시 시전 대신 action boundary에서 판단, 스킬 착탄 AP 평가. 모두 연구 가설, 실제 동작 확정 아님. 비치명타, 고정 2성 직스 모델, 단일 대상 방어0, 무특성/증강, 역사적 타이밍 고정. 모든 후보에 동일 조건. 각 20개 0~3슬롯 조합 x 10/30초 및 공개 passive 변경만 적용한 1개 = 41회 검증 PASS. 전체 카탈로그/빌드/시나리오 미검증이므로 research_search 실제 호출은 평가 함수 실행 전 BLOCKED_EVIDENCE; 직접 수행한 결과는 3종 부분집합 진단만.

## 3. 실제 CI 결과

[run #7](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49725343151), job 153178402110, commit 02a49a96e17869a589a2ffc6f5671e469185dd68, completed/success 실제 로그 확인. 기준 7 unit tests, optimizer 8 unit tests, 이전 adapter 14/dynamic 8/unified 39회 재통과 및 HISTORICAL_ITEMS 41회 PASS. 이전과 겹치는 회귀를 새 고유 테스트로 세지 않음.

| 부분집합 연구 조합 | 10초 DPS | 30초 DPS |
|---|---:|---:|
| 무장착 | 73.2 | 70.833333 |
| 대천사 | 100.07 | 135.986667 |
| 라바돈 | 125.868 | 121.933333 |
| 쇼진 | 86.376 | 111.313333 |
| 라바돈×3 | 265.062 | 256.983333 |
| 대천사×3 | 153.81 | 280.73 |
| 대천사+라바돈×2 | 224.753 | 280.902667 |
| 대천사+라바돈+쇼진 | 229.1374 | 262.446333 |
| 라바돈×2+쇼진 | 206.3838 | 272.727333 |

10초 3종 부분집합 3슬롯 leader 라바돈×3, 30초 대천사+라바돈×2. 30초 차상위 대천사×3와 차이 0.172667 DPS (약 0.0615%)로 가정 불확실성 대비 미미. 실제 게임 순위 및 추천 금지. 라바돈×3 AP406, 라바돈×2+대천사 30초 종료 AP481; 대천사×3 550. 종료 AP와 전 기간 DPS는 다른 지표. 라바돈+쇼진 10초 historical 140.7369, passive56→50 변경만 적용한 delta-only 132.1395. 실제 19.2 계산 아님.

## 4. 다음 작업

실제 아이템 정의로 전환은 시작되었다. 현재 우선순위는 정확한 타이밍 및 마나 regen 시점/잠금/idle admission, Rabadon 복수 장착 및 AP snapshot의 실제 관측. 3개 후보에 대한 가정 민감도와 실제 독립 관측으로 근소 순위의 불확실성 관리. 구인수 동적 AS 및 비중첩 제한, 내셔 치명타 의존 효과를 연결하려면 launch/hit overlap, AS scaling 및 확률적 상태 모델의 추가 근거 필요. 19.2 원시 빌드와 관측을 확보하거나 정상 브라우저 저장/사용자 제공 경로를 구체화. 실제 자료 없이 출시 금지. Draft PR #4 유지, main 미병합, 스택/라이선스 ADR 미완.
