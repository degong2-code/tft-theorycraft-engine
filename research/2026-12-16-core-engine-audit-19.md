# 핵심 엔진 감사 19 — 붉은 덩굴정령과 지속 피해 혼합 탐색

2026-12-16 KST. 역사적 19.1c 2성 직스 고정 대상 연구. 실제 게임/현행 추천 아님.

## 기존 결과의 활용과 신규 구현 경계

사용자 재확인: 기존 결과에서 얻기 어렵거나 미구현된 부분을 우리가 구현하는가? 원칙은 그렇다. 이 프로젝트는 외부 전투 엔진을 처음부터 재작성하는 작업이 아니다.
- calebyhan/tft_rl MIT pinned bf0ddd3bd54bac6c88439fdde0b13aa8ca189ca5에서 red_buff ON_HIT(과거 내부 effect ID item_TFT_Item_RapidFireCannon), Morellonomicon, void_staff, apply_burn, _advance_one_burn, wound, damage_amp, stat reducer, 실제 피해/HP/마나/시전 코어를 직접 재사용. 해당 함수와 item dispatch 순서, amp 적용 실제 본문 확인. 외부 엔진 코드를 저장소에 복사하지 않고 pinned checkout/격리 CI에서 실행.
- Carson pinned f04d3276e695eebd4fe7f57f826f0dc1402fb978 / build rls-19.1.0.6110175.Set19.Shipping.live.json blob 013c3d134eb6b6c71a90958c893c56211c4ba634의 DA_RedBuff 직접 재파싱: AS45%, amp3%, burn1%/wound33%/5초. GE_Burn period1, stack1, NeverReset, no tick on application. DA_Morellonomicon 수치 및 metadata 재확인. Carson 구현은 라이선스 미확정이므로 복제하지 않고 사실값과 비교 자료로만 사용. Fight Lab 등 또한 권리/정확도 미확정. 19.2 표는 Audit17 보조 증거, 이번 live 재검증 아님.
- 신규 구현은 Set19 ID/parameter mapping, 기존 Fraction clock과 공통 target status exact expiry, 독립 참조 계산, ordered exhaustive search, coverage preflight 및 회귀 검사. 기존 구현의 equal-strength 정책(장착 순서대로 마지막 발동이 duration/label 교체)을 관측하고 검증했을 뿐 실제 게임 규칙이라고 확정하지 않음.
- 고공속 관련 upstream _advance_projectiles 본문에서 다중 투사체/사망 시 fizzle, attack_sessions.py에서 세션 자격/소유권 구현 확인. 기존 구현 재사용 가능성 조사 후 다음 audit에서 실제 통합 검증. 아직 고공속 해법으로 채택하지 않음.

## 실제 통합

burn_slice.py의 공통 BurnClock에 void와 red ItemDef를 추가. void_staff_slice.py의 대상 status exact expiry helper를 burn/shred/wound에서 함께 사용(중복 시간 감소 방지). BurnSimulator가 existing tick cadence NeverReset과 exact wound deadline을 연결. Unified의 auto+passive HP loss assertion에 static amp 반영. 원래 공격·스킬·burn 피해는 실제 MIT 코어에서 계산. 별도 Fraction oracle에 아이템 AS/AP/regen/amp, MR 감소 및 burn phase/갱신, 피해 출처를 모델링하여 각 packet timestamp/대상/피해, HP, mana/AP, wound/burn/MR 상태 대조. Burn amp 적용은 upstream 모델 가정; 실제 TFT 동일성 미검증.

## 전체 탐색의 지원 경계

기존 역사적 timing(.43초 recovery, .17초 flight)에서 6종 0~3슬롯 84 multiset 중 다음 8개가 non-overlap 계약 위반: red×2(2슬롯), red×3, red×2+archangel/deathcap/morello/shojin/void(5종), red+void×2. 검색 전체를 evaluated0으로 차단하고 실패 후보를 숨기지 않는다. 정확히 3슬롯 56 multiset 중 7개 위반. 다른 두 범위를 별도 연구:
- 기존 timing, red 명시 제외한 5종: 0~3슬롯 56 multiset, exact3 35, 모든 순열 156(각 10/30초).
- recovery를 .2초로 설정한 인위적 대안 timing, 6종: 0~3슬롯 84 multiset, exact3 56, 모든 순열 259(각 10/30초). 실제 게임 timing 보정이나 overlap 구현 완료를 의미하지 않음.
- 모든 대상 최대 HP 명시/finite survival preflight. 사망 후보/미지원 타이밍 후보를 묵살한 순위 금지. 결과는 정밀 Fraction 참조 DPS로 순위를 계산하고 모든 후보 실제 engine 결과와 대조, 완전 동점 순열을 보존. 실제 장착 순서를 최적화해야 하는지 자체가 미검증이며 본 결과는 ordered research scope.

## 검증 결과

2성 역사적 직스, HP (20000,12000,16000,1000), 주 armor/MR100, 인접 MR100/50, 비인접 MR100. 고체력 가상 평가 조건. 0~3 및 정확3 최고 동일(이번 조건에서만). 라=라바돈, 대=대천사, 쇼=쇼진, 모=모렐로, 공=공허, 붉=붉은 버프.

| 시간 | 모델/부분집합 | 주 대상 최고 | 주 DPS | 전체 최고 | 전체 DPS |
|---|---|---|---:|---|---:|
| 10 | 기존 5종 | 라+모+공 | 285.336324 | 라+모+쇼 | 480.120200 |
| 30 | 기존 5종 | 라+모+공 | 315.525637 | 대+모+쇼 | 596.730333 |
| 10 | 대안 .2s 6종 | 라+붉+공 | 333.070191 | 붉+쇼+공 | 542.004025 |
| 30 | 대안 .2s 6종 | 라+붉+공 | 346.803525 | 라+붉+공 | 650.287062 |

기존 5종에서 모든 순열 피해 동일. 대안 6종에서는 10초 순열별 전체 DPS 차이0, 30초 모+붉 및 라+모+붉 두 multiset에서 전체 DPS 범위9.613333 차이. 이 결과는 upstream hook dispatch 순서의 차이이며 실제 TFT 장착 순서 영향 증거 아님. 30초 기존 5종 전체에서 모렐로1 464.466667 DPS vs 최고596.730333, 차이132.263667, 손실22.164729%. 
경계: HP1000/2000 두 대상, 첫/재적용/대상별 tick phase 동일. 아래 총 화상 피해는 amp 포함, 2대상 합산. 
| 장착 dispatch 순서 | 최종 burn label | 총 tick | 총 burn |
|---|---|---:|---:|
| 붉 | red_buff | 10 | 154.5 |
| 붉→모 | morellonomicon | 20 | 309 |
| 모→붉 | red_buff | 10 | 154.5 |
| 붉×2 | red_buff | 10 | 159 |

붉×2가 burn 두 배를 발생시키지 않음. amp +6%의 효과만 확인. 모→붉에서 짧은 burn 만료 후 모렐로 wound33%는 10초 수명까지 유지(upstream 여러 status의 strongest projection). 모/붉 source label/기간 충돌의 실제 규칙은 미확정, 다른 실제 공격자 간 귀속/갱신 미검증.

## CI

구현 e39401873c2d046cedf4d516076cb57050e7ea4c, exact Fraction ranking 수정 48472b53a0108a2ec033f01be4be2d6879d085c7. [run #17](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49736798252), [run #18](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49736866141) completed/success. 최종 job 153215949515 원본 로그 217990자 재조회. 신규 830 순열 실행/독립 oracle 대조(2×(156+259)) +4 경계+2 timing 차단=836 harness PASS. 이전 23 unit+151 통합+338 혼합+4620 민감도+29 burn=5161 실행 회귀 PASS. 합계 5997, 중복 회귀 포함. 실제 게임 관측 수 아님. upstream 전체 83 tests 이번 미실행. PR #4 draft/main 미병합.

## 다음

고공속 지원이 실제 6종 pool 완전 탐색의 다음 차단 원인으로 드러났다. 기존 MIT projectile/attack session/attack progress의 실제 재사용 가능성과 테스트를 우선 점검하고, .2s 대안으로 회피하지 않고 필요한 시점 처리 차이만 구현한다. 구인수의 동적 공격속도, 내셔 치명타-마나, finite HP retarget, shared burn 실제 source 우선권 및 amp 검증. 19.2 라이브 상세/실측/권리 미완. 전역 최적/출시 차단 유지. 불필요한 외부 코드 재작성 금지.
