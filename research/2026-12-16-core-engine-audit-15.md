# 핵심 엔진 감사 15 — 실제 공허의 지팡이, 대상별 저항 감소 및 피해 중복 방지

2026-12-16 KST. 역사적 19.1c 데이터 및 제한적 시간 가설. 19.2 현행 게임과 일치하거나 전체 최적 조합을 확정하지 않는다.

## 1. 근거 및 재사용

Carson pinned f04d3276e695eebd4fe7f57f826f0dc1402fb978, build rls-19.1.0.6110175.Set19.Shipping.live.json blob 013c3d134eb6b6c71a90958c893c56211c4ba634 실제 DA_VoidStaff rows/text/script_effects 재조회. 기본 AP +35%, AS +15%, 초당 마나 1. 공격 및 스킬 피해로 대상 MR 30% 감소 5초, 비중첩. GE_MRShred stack limit1. 적용 전후, 패시브별 적격성, 복수 copy의 실제 refresh/priority 및 현행 빌드는 독립 검증 미완.

기존 MIT tft_rl pinned bf0ddd3bd54bac6c88439fdde0b13aa8ca189ca5의 engine/effects.py 843행 부근 void_staff hook은 역사적 ID item_TFT_Item_StatikkShiv에 등록되어 있다. 이름만 보고 새 효과를 작성하지 않고 실제 구현을 조회하여 재사용한다. MRShred/MRShredDuration params를 전달하고 새 ID research_s19_void_staff로 래핑한다. 기존 StatusEffect(provider_uid,item_index,shred_pct), refresh 및 UnitInstance.derived_stats의 strongest active shred(max) 처리, tick_statuses(0) expiry/cache invalidation을 그대로 활용. 자체 clock은 대상별·copy별 정확한 Fraction deadline만 관리. 원시 외부 파일과 소스코드 복제 없음.

## 2. 변경 및 계약

- 구현 commit 8054813a7809400542421e60a8d0fa6cc5f75393, void_staff_slice.py blob 596f1b76aedac52539e8cf150d2e3c28c531cfa0. historical_item_slice.py의 정의 주입/regen stat 기반 스케줄 및 독립 oracle의 regen override; multi_target_slice.py의 spell_packet 확장점. 고정/동적/기존 아이템 회귀 보존.
- 별도 복수 대상 연구 clock에서 기본 공격과 실제 주/부 대상 스킬 피해에 outgoing hook 활성화. 첫 피해 후 저항 감소를 부여한다는 명시적 가설. 일반 공격 물리 피해 이후 패시브 마법 피해에는 감소된 MR 적용, 패시브 자체는 추가 refresh하지 않는 현 연구 경로. 동일 시각 피해/디버프 순서는 실제 게임 승인 아님.
- 실제 원시 item stats/공격 주기/마나 재생을 조합별로 연결. 0~3개 단일 아이템 종류만 비교, 다른 아이템과 혼합 탐색 미실시. 독립 oracle은 attack cadence, mana/cast timeline, 대상별 [apply,expiry) 구간, K/(K+MR) 산식으로 실제 engine log/HP/최종 마나/저항 및 상태를 대조한다.
- 같은 cast action의 착탄 재호출을 피해 적용 전에 거부. 실제 이전 착탄 ID 재입력에서 모든 대상 HP, 로그 길이 및 packet 수 불변 검증. 현재는 한 시전 한 batch에 한정. 일반 공격/다중 wave의 packet-level preflight 및 partial failure rollback은 미구현.

## 3. 실제 실행

[Explicit clock adapter #12](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49729901725), job 153193274990 completed/success 및 실제 로그 확인. 신규 11회(10/30초 각 0~3 copies 8회 + 만료/갱신 3회) PASS. 기존 단위 7+8+8 및 실행 14+8+39+41+29+9 전부 재통과. 전체 upstream 83 suite는 이번 workflow 범위 아님.

2성 직스 역사적 가설, 주 대상 armor/MR100, 인접 2명 MR100/50, 비인접 1명 MR100, 고정 고체력, 무치명타/무특성/무증강. 아래는 실제 실행 결과이며 현행 추천 순위 아님.

| 공허의 지팡이 수 | 10초 주 DPS | 10초 전체 DPS | 30초 주 DPS | 30초 전체 DPS | 30초 전체 피해 |
|---:|---:|---:|---:|---:|---:|
| 0 | 36.6 | 48.85 | 35.416667 | 47.666667 | 1430 |
| 1 | 60.238235 | 76.775735 | 64.726471 | 86.776471 | 2603.294118 |
| 2 | 80.65 | 101.475 | 92.083333 | 126.791667 | 3803.75 |
| 3 | 124.202941 | 177.921650 | 121.701961 | 177.749809 | 5332.494281 |

직접 100 raw magic damage 경계 검사: MR100 대상 t=0 최초 피해50 → MR70, t=4 피해58.823529 및 refresh, t=5 다른 대상 최초 피해50, t=9 주 대상 갱신 만료와 동일 시각 피해50 및 재부여. t=10 다른 대상만 MR100으로 복구, 주 대상 MR70 유지. 1/2/3 copy 모두 동일한 MR 감소(30%, 90% 아님). 0~3 copy 실제 DPS 차이는 기본 stats/mana/시전 타이밍까지 포함하며 저항 감소 단독 효과로 해석하지 않는다.

## 4. 남은 위험 및 다음 작업

실제 19.2 데이터/관측, MR 감소 최초 타격 적용 및 피해별 eligibility, 동적 이동/사망/보호막/다른 디버프 및 서로 다른 공격자 사이의 효과 중첩은 미검증. 기존 3종 catalog와 새 void 정의는 아직 통합된 혼합 조합 탐색에 연결하지 않았다. 다음은 기존 3종+공허의 지팡이 혼합 조합 및 가정 민감도 실증, 지속 피해를 위한 실제 최대 HP/평가용 HP 구분 및 유한 대상 피해 계약, 구인수/내셔의 고공속/치명타 처리. 실제 전역 최적·제품 출시 차단 유지. PR #4 draft, main 미병합.
