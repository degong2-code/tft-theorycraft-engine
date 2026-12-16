# 핵심 엔진 감사 07 — 동적 효과 연결과 직스 역할 마나 근거

2026-12-16 KST. 목표: 정적 AD 투영에서 실제 등록 item/ability hook 및 전투 중 native stat projection으로 전환. 실제 TFT 19.2 직스 계산은 아님.

## 1. 기존 MIT 엔진 재사용 범위

pinned calebyhan/tft_rl bf0ddd3bd54bac6c88439fdde0b13aa8ca189ca5의 실제 코드 확인.
- engine/effects.py 36~90,157~210: 같은 effect_id에 다중 trigger 등록, 중복 trigger 차단. primary active와 passive 분리.
- engine/unit.py 58~115,563~703,892~930: StatusEffect.native_modifiers, cache invalidation 및 수명; native_artifact_stats.py 1~125,295~372: legacy baseline을 정규화된 native AD/AP로 투영하고 modifier 채널 처리 후 실제 stat으로 복원. 이름에 artifact가 있으나 active status modifier도 처리함. 기존 모듈을 재작성하지 않고 사용.
- engine/combat.py 1086~1172,1468~1598: 공격 발사/투사체/적중 및 기본 마나/아이템/능력/특성 hook. 일반 legacy 경로는 적중 후 마나, item ON_ATTACK, ability ON_ATTACK 순서. 1625~1845: 실제 시전, mana cost/lock, hook. 1885~1916: 일반 마나 증가는 cap으로 clamp하지 않으며 시전 비용 차감 후 overflow 유지. lock 중 새 gain 거부. 3551~3618: 장착 copy별 dispatch.
- 위는 기존 엔진의 실제 코드 의미이며 TFT 19.2에서 모든 규칙이 동일하다는 증거 아님. 특히 원거리 발사/적중/공속별 애니메이션/시전 timing은 별도 모델 검증 필요.

## 2. 실제 동적 통합 실험

자체 research/experiments/dynamic_hook_slice.py (commit 98d2163680498729a37698254bee137624999331). workflow commit c5190faf39ae67bdcd0cae9c8732a3ed18774043.
[Research probes #8](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49718355700): completed/success, data-probe job 153155562301 및 upstream-combat 153155562650 success. 실제 로그에서 DYNAMIC_SLICE PASS, 기존 83 upstream 및 native slice 재실행 통과 확인.

가상 챔피언: AD/AP 각각 100, AS 1, 무치명타, 사거리 1, 마나 0/25, 적중 10 mana, lock 0.5s. 무한에 가까운 고체력/방어 0/공격력 0 더미, 10초(0.05s tick). ability active+passive 같은 ID로 등록: 적중 때 AP*0.4, 시전 때 AP*0.8의 합성 마법 피해. 실제 게임 데이터 아님.

가상 item 1개를 실제 ItemDef/UnitInstance 장착, registry 검증. 적중 시 native AddBase AD 0.2 및 AP 0.1(normalized) 상태를 각각 추가, mana +5. 각 적중 후 다음 공격의 AD가 증가, 해당 공격의 passive는 item hook 이후 AP로 계산. 실제 source-owned status 및 cache projection 사용, 이전처럼 champion base AD를 조합마다 덮어쓰지 않음. 능력 시전 hook에서 잠금 중 +7 시도 → 실제 grant 반환 0. 실제 로그에 해당 지급 없음.

| 결과 | 무장착 | 가상 아이템 1개 |
|---|---:|---:|
| 공격 적중 | 9 | 9 |
| passive 피해 이벤트 | 9 | 9 |
| active 시전 | 3 | 5 |
| 총 피해 | 1500 | 2776 |
| DPS | 150 | 277.6 |

각 피해 이벤트별 독립 산식, 마나 지급/비용 차감 ledger, 최종 AD/AP, 실제 HP 감소, 비반올림 총 피해 대조. 두 경우 overflow 발생 및 lock 중 지급 차단 확인. 2회 synthetic execution PASS. 장착 순서 및 전수 탐색 통합은 이전 audit 06의 별도 정적 실험으로 검증했으며 이번 동적 실험 자체에서는 0/1개만 비교함. 시전은 즉시 피해 처리하는 legacy hook, 실제 직스의 폭탄 비행/시전 애니메이션을 아직 재현하지 않음. 현재 테스트는 무치명타, 단일 근접 대상, 영구 중첩만 다룬다. 기간 만료·원거리·다중 대상·치명타 연계 이벤트는 별도.

중요한 교훈: audit 06의 effect_contracts.mana_gain은 clamp를 사용하는 **합성 가설**이었다. 기존 일반 mana engine은 overflow를 보존한다. 그 합성 함수는 게임 구현에 그대로 사용하지 않으며, 현행 자료와 실제 관측으로 mana source별 overflow/lock 규칙을 확정해야 한다.

## 3. 데이터 근거 개선

[직스 증거표](2026-12-16-ziggs-evidence-matrix.md) 갱신 (bd88a4419210cbdf155a428e2d5ddfe7c6fe5971).
- Carson pinned 19.1c 실제 roles.MagicMarksman JSON에서 ManaPerAttack AddBase 10, channel 1 및 ManaMax lower bound 10 직접 확인.
- Tactics.tools https://tft.tools/info/units/da_ziggs19 및 TFTraits https://tftraits.com/champions/ziggs 의 12월16일 검색 색인도 공격당 10, 시작/최대 0/50으로 일치. Tactics.tools 직접 open은 실패. 구버전 passive 37/56/84 표시; 현행 서버 빌드 증명 불가.
- TFTraits 기존 모델은 0.8s lock, 0.57s hit delay, 첫 시전 6.71s 및 overflow 유지 명시. TFT Flow 0.78s/AS 의존 cast 설명 및 Carson timing과 비교할 구체적 검증 목표. 서로 동일한 데이터 계보 가능, 독립 실측으로 간주 금지.
- 공식 19.2 patch https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-2/ 공개 상태 검색 재확인; 직접 open 실패. 19.2 전체 상세 자료와 한국 라이브 빌드 미확보.

## 4. 다음 작업

기존 엔진 hook 및 동적 stat projection을 실제 사용 가능하다는 근거가 확보됨. 이제 반복 합성 예시의 추가보다 대표 챔피언의 시간 모델/실제 데이터 연결이 우선이다. historical 직스 모델(19.1c 원천, 가정 명시) 또는 19.2 공개 변경값 적용 가설을 각각 구분하여, 시간·공격·마나·피해에 대한 독립 타임라인 비교를 구현한다. 실제 게임 추천/전역 최적 순위는 출시 차단 유지. 정확한 현행 데이터는 정상 브라우저/허용 원천 및 실제 게임 관측이 필요하며, 동일 검색 색인을 반복 확인하는 것만으로는 해결되지 않음. ADR 및 G0~G6 제품 전체 미통과.
