# 핵심 엔진 감사 20 — 외부 구현 재사용 기반 고공속 및 구인수

2026-12-16 KST. 역사적 19.1c 직스 고정 대상 연구. 실제 19.2 정확도나 전역 최적 추천 아님.

## 선행 연구 및 필수 게이트

[고공속·투사체·공격 진행 외부 구현 탐색](2026-12-16-projectile-reuse-survey.md) 참조. 일반 웹 한국어/영어/중국어, GitHub 실제 pinned 소스/트리, 다른 게임의 진행률 처리 연구로 범위를 확장. 기존 MIT 엔진은 직접 재사용, Carson은 권리 미확정이므로 비교만, SuriZhang은 GPLv3/과거 세트/즉시 착탄 가정 및 주석 처리 테스트로 직접 결합 보류, 기타 후보는 실제 확인 수준 기록. 모든 외부 프로젝트의 완전 탐색을 주장하지 않는다. 사용자 확정으로 PROJECT_CANON v0.3, QUALITY_POLICY §1.1 및 HANDOFF_PROTOCOL에 기능 구현 전 폭넓은 탐색을 필수 절차로 기록했다.

## 구현 범위와 근거

- pinned MIT calebyhan/tft_rl bf0ddd3bd54bac6c88439fdde0b13aa8ca189ca5의 실제 _auto_attack, Projectile, _advance_projectiles→_land_attack, AD snapshot/피해/마나/사망 fizzle을 재사용. Unified의 기존 비중첩 경로는 기본값 유지. opt-in projectile_mode에서 native launch가 생성한 projectile의 정확 Fraction deadline을 보존하고 native ticker에 투영. 실제 launch/land를 호출하며 별도 물리/피해 엔진을 복제하지 않음. 중복 impact identity, horizon 이후 대기 projectile 보존, native death fizzle 경계. 동시 만료 projectile은 고정 거리·단일 공격자 조건에서 발생하지 않는 범위.
- 선택 가설: attack-start 공속 snapshot, windup .4s 및 actor phase .60s(.17+.43 기준 분해에서 파생)를 공속 역비율로 스케일. flight 독립, 시전은 ready/decide 경계, 착탄이 action 이후로 넘어갈 수 있음. 기존 모델에서 actor phase와 flight가 결합되어 발생한 8개 고공속 후보의 차단을 별도 가설 경로로 해결. 실제 게임의 회복 규칙, 동적 진행률 및 cast interrupt/launch 지급 시점 확정 아님. 원래 baseline을 덮어쓰지 않음.
- historical_item_slice의 periodic dispatch를 구인수 1초와 대천사 5초로 통합. 기존 archangel hook은 5초 경계에만 동작. 신규 ItemDef DA_GuinsoosRageblade historical AP10/AS10/초당 AS7, 실제 MIT guinsoos_stacking_attack_speed 및 NativeFirstTickAfterInterval 재사용. 각 copy의 status 및 초당 stack 수 대조. upstream cap5 사용, 19.2 cap 별도 확인 필요.
- 독립 action-boundary recurrence 및 pending impact ledger로 rational timing/AS/AD/AP/mana 계산, 기존 burn_slice reference의 MR/burn/HP 검증을 재사용. 모든 후보의 finite HP admission 전 검증, 실제 각 packet timestamp, 피해, mana/AP 및 stack count/최종 AS/적중 수/착탄 수 대조. rank는 rational 값, 정확 동점 유지.
- 코드 위치: projectile_slice.py, unified_clock_slice.py, historical_item_slice.py, burn_slice.py, clock-adapter.yml. 구현 6258a7438e46feec199344771a1de7224d7ac8c2.

## CI

[run #19](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49737837314), job 153219118343 completed/success, 원본 로그 231268자 직접 재조회. 기존 23 unit 및 5974 기타 harness 실행(총5997) 회귀 PASS. 신규 535 실행 PASS: 6종 0~3슬롯 84 multiset/259 순열×2 시간=518 실제 engine+oracle, 구인수 선택 사례 14, long-flight 1, native fizzle 1, legacy no-item 비교 1. 총6532 실행, 이전 검증과 중복 포함. upstream 전체 83 tests 및 별도 pytest suite는 이번 실행하지 않음.

## 결과

동일 고체력 가상 HP(20000,12000,16000,1000), 이질 저항/배치, 역사적 2성 직스. 기존 비중첩 모델에서 실패했던 8개 multiset을 포함해 새 가설의 6종 전수 탐색 통과. 모든 순열을 검사, EXACT/AT_MOST 최고 동일(이번 조건만). 
| 시간 | 목적 | 최고 조합 | DPS |
|---|---|---|---:|
| 10 | 주 | 라바돈+붉은 버프+공허 | 333.070191 |
| 10 | 전체 | 붉은 버프+쇼진+공허 | 542.004025 |
| 30 | 주 | 라바돈+붉은 버프+공허 | 346.803525 |
| 30 | 전체 | 라바돈+붉은 버프+공허 | 650.287062 |

이 최고값은 Audit19 recovery .2초 대안과 이번 조건에서 동일하지만 가설 전체의 동등성/실게임 정확도 증거 아님. 기본 flight .17에서 모든 6종 후보 및 이번 구인수 사례 최대 in-flight1. 별도 stress 조건(flight1s, recovery0, 붉×3)은 실제 native 동시 비행2, 12공격 적중/2착탄, 425.754 전체 DPS. 발사 후 대상 사망 경계는 native fizzle 및 mana/damage0 확인. 실제 retarget는 미구현. 기준 무장착10초 기존 전체 DPS48.85 동일.

구인수 30초 선택 사례(7종 전수 아님):
| 장착 | 최종 AS | 공격 적중 | 스킬 착탄 | 전체 DPS |
|---|---:|---:|---:|---:|
| 없음 | .70 | 20 | 3 | 47.667 |
| 구인수1 | 2.24 | 37 | 7 | 108.837 |
| 구인수2 | 3.78 | 50 | 9 | 154.900 |
| 구인수3 | 5.00 | 61 | 11 | 203.663 |
| 대천사+구인수+쇼진 | 2.24 | 34 | 10 | 251.075 |
| 구인수+붉은 버프+공허 | 2.66 | 44 | 9 | 646.563 |
| 구인수+모렐로+붉은 버프 | 2.555 | 43 | 8 | 589.974 |

10초 및 target별 피해/누적 burn은 CI JSON. 고체력으로 burn 비중이 높은 제한 실험. 7종 전체 순위/현행 추천 주장 금지.

## 남은 범위

실제 공격 진행 중 AS 변화의 잔여시간 갱신, cast interrupt와 이미 발사된 투사체 처리, mana 발생 moment 및 flight distance scaling, 실제 actor recovery/AS cap/구인수 stack 규칙 검증은 별도. 기준 .17에서 진짜 겹치는 투사체가 발생했다는 주장 금지. long-flight는 합성 stress. 현행 19.2 실측·권리·빌드 매핑, 치명타/내셔, finite HP/retarget/다중 공격자, burn 우선권 및 amp 가설, 제품 UX/perf 미완. 다음 7종 전수 및 치명타-마나 개발에서도 외부 탐색 게이트 유지. PR#4 draft/main 미병합, 전역 최적 및 출시 차단.
