# 핵심 엔진 감사 14 — 다중 적중 발동 범위와 효과 소유권

2026-12-16 KST. audit 13의 실제 스플래시 피해 모델에 발동 범위 검증을 연결. 실제 TFT 아이템의 발동 규칙을 이 합성 실험으로 확정하지 않는다.

## 구현

- research/experiments/proc_contract.py: 전투별 ledger. Action(source UID, serial, kind), Packet(action, index, target UID, exact time, primary/secondary, HP loss), Rule(owner UID, effect instance, scope, kind, role, positive HP eligibility). 고유 장착 copy별 효과 소유권과 action/target/packet 범위. 한 action에서 첫 적격 피해에 1회, 같은 action의 각 적격 대상에 1회, 각 적격 packet에 1회 구분. action은 시전 시작 자체(ON_CAST)가 아니라 첫 적격 적중에 대한 scope. 다른 action이나 다른 공격자의 동일 시각 피해를 섞지 않음. 중복 입력, 뒤늦은 입력, 중복 instance, mid-combat rule changes를 ledger 변경 전에 거부.
- unified_clock_slice.py: 시전 승인 때 cast_serial 부여, 착탄 queue payload로 보존. multi_target_slice.py: 실제 MIT HP 감소를 대상별 Packet으로 구성, batch 완료 뒤 router 호출. 이전 모델의 damage/mana/시전/타이밍 회귀 유지. 기존 core의 victim hooks는 별도이며 trigger_effects=False가 모든 hook을 막는다고 가정하지 않음.
- scoped_proc_slice.py: 신규 합성 효과의 admission 결과를 실제 MIT grant_mana로 연결. +2 mana, 공격마다/스킬마다 등 실제 아이템 수치·규칙이 아님. 1회 시전과 그 대상별 실제 피해 및 마나 로그 대조.
- 구현 fe830ea9761464820316e4c2bcc2a92a5542530a. 후속 소유권 검토에서 owner 필드를 필수로 지정, 같은 슬롯 명칭의 두 공격자가 각자 효과만 발동하도록 개선 29cb03566dbf8bf5b78d35976aea52b6762cb87c.

## 검증 증거

[run #10](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49728771640) completed/success, [run #11](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49728885698) job 153189963829 completed/success 실제 로그 확인. 8 신규 unit tests + 9 통합 전투 PASS. 기존 기준 7/optimizer8 단위 테스트 및 adapter14/dynamic8/unified39/historical41/multi_target29 재통과. 여러 번 실행한 같은 시나리오를 새 고유 검증으로 세지 않는다. 전체 upstream 83 suite는 이번 workflow에서 실행하지 않음.

| 적중 대상 | 합성 범위 | 발동 승인 | 실제 추가 마나 |
|---:|---|---:|---:|
| 1 | action/target/packet 각각 | 1 | 2 |
| 3 | action | 1 | 2 |
| 3 | target | 3 | 6 |
| 3 | packet | 3 | 6 |
| 3 | action 독립 copy 2개 | 2 | 4 |
| 3 | 주 대상만 적격 | 1 | 2 |
| 3 | target, 마나 잠금 중 | 3 | 0 |

실제 합성 harness는 첫 착탄 직후 종료, 5회 기본 공격+패시브+1회 착탄, 1대상590/3대상800 피해. 기존 피해량/시전 수 불변. 같은 시전이 2개 대상에게 3개 packet(한 대상 2회)을 발생시키는 독립 unit test의 action/target/packet 발동 1/2/3. 다음 wave의 기존 대상 1회+새 대상 1회는 추가 0/1/2. 중복 packet 거부와 기존 ledger 불변 검사. 같은 시각 다른 시전/공격자 분리 및 실제 owner binding 검사.

## 실제 아이템 원천 재확인 (역사적)

Carson pinned f04d3276e695eebd4fe7f57f826f0dc1402fb978, build rls-19.1.0.6110175.Set19.Shipping.live.json blob 013c3d134eb6b6c71a90958c893c56211c4ba634 직접 파싱. 원시 텍스트/rows/script_effects 일치 비교, 아래는 역사적 근거만 기록. 실제 적용 순서/현행 게임 검증 아님.

| 아이템 | 확인된 역사적 효과 | 구현 시 검증해야 할 조건 |
|---|---|---|
| 공허의 지팡이 (DA_VoidStaff) | 공격/스킬 피해, 대상 MR 30% 감소 5초, 비중첩; raw stack limit1 | 적중 전후 적용 시점, 대상별 갱신, 중복 아이템, passive/secondary eligibility |
| 최후의 속삭임 (DA_LastWhisper) | 공격/스킬 피해, 대상 방어력 30% 감소 3초, 비중첩 | 위와 동일, 피해 유형 조건 및 대상별 저항 |
| 모렐로노미콘 (DA_Morellonomicon) | 공격/스킬, 최대 HP 기반 초당 1% 고정 피해, 치유 감소33%, 10초; raw burn period1, stack limit1, NeverReset, no tick on application | 최대 HP와 생존 가능한 HP 구분, 대상별 burn 갱신/틱, 중복/귀속/사망. 현재 HP100만 더미 그대로 적용 금지 |
| 붉은 덩굴정령 (DA_RedBuff) | burn1%/wound33%, 5초, 같은 raw burn stack/period 메타 | 위와 동일 및 고공속 |
| 내셔의 이빨 (DA_NashorsTooth) | 공격당 +2 mana, 치명타 공격 추가 +2, raw mana overflow BankIfOverflow / Item source | 공격 event와 damage packet 구분, 치명타 확률, overflow/lock source별 실제 검증 |
| 타격대의 철퇴 (DA_StrikersFlail) | 치명타 피해 증폭 +5%, 5초, 최대4중첩 | 광역 치명타별 발동 단위/순서 및 snapshot |

위 아이템의 실제 구현은 이번에 추가하지 않았음. 한국어 이름은 설명용이며 공식 카탈로그 명칭 매핑 필요. 19.2 원시 자료/권리/실제 관측은 여전히 부족.

## 경계와 다음 작업

- Ledger는 이미 resolve된 피해를 받아 발동 승인을 결정한다. 중복 packet 입력 차단이 중복 피해 실행 방지까지 보장하지 않음. 현재 clock은 한 시전당 한 착탄 batch이지만 이후 일반화할 때 피해 적용 전 ID 중복 차단 및 실패 처리 필요.
- Batch 후 proc dispatch는 선택한 연구 가설이다. 실제 효과가 개별 피해 직후 또는 피해 이전 발동하는지 별도 규칙 필요. 동일 시각 tie-order, recursive riders, attacker/victim effect ownership, shields/zero-damage eligibility, 여러 wave의 실제 engine 통합, 동적 대상/사망, 효과 등록 해제 및 유한 HP는 미검증. generic attack identity는 unit test만, 실제 기본 공격 이벤트에 적용하지 않음.
- 다음: 실제 아이템 대상별 저항 감소의 작은 통합 실험, 적중 전후 및 지속시간 검증. 높은 AS에서 중첩 projectile/공격 진행, 내셔 치명타를 별도 해결하고 실제 게임 근거 확보. 연구 UI/성능 실증. 전체 카탈로그와 19.2 정확도 미검증으로 제품/전역 순위 차단 유지. PR #4 draft/main 미병합.
