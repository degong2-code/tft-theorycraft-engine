# ENGINE_DESIGN — 계산 의미 및 구조 (설계 후보)

실제 규칙·데이터 수집·벤치마크 후 수정한다. TFT 규칙을 확정한 문서가 아니다.

## 1. 목적함수와 모델

- 지정된 T>0초 동안 특정 챔피언에게 귀속되는 유효 피해량 D(T)의 기대값 / T. 피해 원인별 귀속 규칙 정의, 지원에 의한 아군 피해 증가량은 개인 DPS와 별도.
- 유효 피해는 방어/피해 감소 후이며 과잉 피해 포함 여부를 구분한다. 고정 대상 모드는 무한 또는 명시적 고정 HP 상태로 모델링하고 고정/변동을 혼용하지 않는다. 유한 체력 모드는 HP/보호막/회복, 처치 후 타겟 변경 또는 종료를 다룬다.
- 기본 DPS 분모는 비교 가능한 고정 T. 유효 공격 시간 DPS, 처치 시간, 총 피해는 별도. 조기 종료 시에도 기본 분모 유지, 모드 설명에 표시.
- 주 대상 피해 P(T), 나머지 대상 피해 S(T), 전체 피해 D(T)=P(T)+S(T). 각 피해를 동일한 T로 나눈 DPS를 모두 제공. 최적화 목적 PRIMARY 또는 TOTAL을 명시하고 동일 후보/조건에서 독립 평가. 고정 T에서 DPS/총 피해는 순위 동일. 대상 수 N만으로 전 스킬 N명 적중 가정 금지. 명시적 적중 대상 또는 개수 가정과 실제 보드 배치를 분리한다. 스킬마다 주 대상/부 대상 피해 계수, 적중 제한, 거리 및 별도 조건을 검증한다.
- A* = argmax over legal builds A of E[D(T,A)]/T. 확률적으로 일어나는 사건의 최대치가 아니라 기대 성능. 최고점/분위수는 별도 지표.
- 상대 효율 = DPS_user / DPS_best × 100%; 손실률 = (DPS_best−DPS_user)/DPS_best × 100%; 절대 손실 = DPS_best−DPS_user. 동일 모델·조건·탐색 제약에서 비교. 범위 밖 비교 조합은 맥락 표시. 최적 DPS 0이면 비율 N/A.

M1: 고정 대상, 지정 공격 가능 시간, 검증 외부 버프, 전투 시작 효과, 스킬/공격 타임라인. 처치·피격·팀 조건 효과 제한.
M2: 고정 다중 대상은 먼저 M1의 제한 확장으로 실증하고, 유한 대상 HP/보호막, 타겟 전환·피격 시나리오·팀 규모/특성. 데이터 기반 적/아군 프리셋 또는 사용자 입력.
M3: 양 팀 유닛별 상태, 배치·타겟팅·이동·사거리·CC·아군 사망·팀 상호작용.

M1부터 모드·지원 효과 계약 제공. M3 필요 효과를 M1의 정상 계산으로 숨기지 않는다. 팀 규모의 의미(배치 유닛, 활성 특성, 생존 아군, 소환물)는 규칙별로 다르므로 별도 필드.

## 2. 입력 계약 (예정)

Scenario: patchRef(set, patchLabel, build, mode), modelLevel, unitId, starLevel, duration, items, allyBoard/allyCount, activeTraits, augments, targetProfile(s), targetPolicy, hitCountModel, positioning, externalEffects, incomingDamageModel, seedPolicy, objective, searchConstraints.

파생 가능한 값 중복 입력 금지. 실제 보드와 수동 특성 단계 충돌 시 오류 또는 명시적 가상 시나리오 모드. 단위·허용 범위 정의. 미지원 특성/증강은 validator가 실행 전에 식별.

## 3. 데이터 및 효과 엔진

PatchManifest: 소스/원본 해시, 지역/모드, 게임 빌드와 Data Dragon 버전, 스키마 버전, 수집 시각, 핫픽스/누락 상태. 정규화 후 원문 참조 유지.
Champion: ID, 한국어/영어명, 등급, 성급별 스탯, 마나, 사거리, 특성 ID, 스킬 파라미터/핸들러, 검증 상태.
Item: ID, 카테고리, 장착 제약, 중복/고유 그룹, 재료, 스탯 modifier, 발동 효과, 대상/조건, 지속시간·중첩·재사용, 근거 ID.
Trait/Augment: 활성 조건, 효과 범위, 단계별 파라미터, 이벤트 규칙, 근거 ID.

데이터와 코드 분리. 숫자 변경은 값 교체, 의미 변경은 핸들러·테스트 변경. 임의 문자열/거대 if-else 대신 검증 가능한 공통 primitives(스탯 수정, 피해, 마나 변화, 상태 적용, 예약 발동)와 제한된 특수 핸들러. 미지 필드의 조용한 무시 금지.

### 3.1 메커니즘 우선 전환 (Audit 22)

실제 지원 계약을 기반으로 공통 계산/상태/이벤트 엔진과 데이터 레코드를 분리한다. 기존 MIT core의 stat reducer, status, item/ability hooks, damage, resource 및 native projectile을 우선 재사용. 별도 범용 엔진 전면 개발 금지. 연구용 `mechanism_catalog.json`의 규칙을 `mechanism_slice.py`가 검증·컴파일하고 공통 dispatch에서 실행한다. 현재 범위는 AP multiplier, periodic AP/AS, attack mana(치명타 조건 입력만, 실제 확률은 미지원), MR shred, burn/wound, 제한 stat fields. 기존 독립 oracle과 회귀를 유지한다. 이를 최종 범용 규격으로 확정하지 않는다.

ChampionCombatProfile: base stats/star/role/trait refs + attack phase/variant and projectile parameters + resource policy (gain moments/lock/overflow) + spell/action timing + damage/target selectors + custom behavior reference. 자료가 부족하면 필수 필드를 UNKNOWN으로 남기고 계산 차단한다. 능력치 동일성과 전투 프로필 동일성은 별개다. 초기 JSON profile은 직스 가설과 합성 반례이며 현행 다른 챔피언 지원이 아니다. 이후 다양한 역할/공격/스킬 유형에서 공통 primitive를 검증하고 예외만 구현. 능력치와 효과 값만 바꾸면 가능한 경우 데이터 갱신으로 처리. 모델의 지원 규칙·조건이 충분한지 전체 후보에 대해 사전 검사.

## 4. 전투 엔진

이산 이벤트 큐 또는 검증 가능한 틱 모델 비교. 실제 서버의 처리 순서·시간 해상도가 불명확하므로 방식 선결정 금지. 이벤트 방식은 time/phase/sequence ordering, 결정론적 tie-break, 무한 0시간 루프 방지, 스탯 변경 시 공격 예약 갱신, 취소/만료 처리. 틱 방식은 양자화 오차와 틱 경계 의미 테스트.

상태: HP/보호막, 마나, 공격 진행, 스킬 시전/잠금, 이동/CC, 버프·디버프, 중첩, 대상 참조, 생존 여부, RNG.
이벤트 후보: 전투 시작, 스탯 갱신, 공격 시작/발사/적중, 피해, 마나 변화, 시전 시작/적중/종료, 버프 발동/만료, 처치, 소환, 종료. 나열 순서는 실제 처리 순서가 아니다.

피해 처리 규칙은 공격력/AP 계수, 피해 타입 변환, 치명타, 증폭, 방어/저항력, 피해 감소 및 보호막, 후속 발동의 순서를 조사 후 확정. 공격 시간·마나 획득/잠금도 패치 근거 없이 가정하지 않는다.

피해 기록 계약: 공격자·대상 ID·시각·원인·타입·실제 HP 감소·보호막 흡수·저항 후 피해(지원 범위에서). 하나의 시전과 그 시전의 복수 피해 패킷을 구분하여 공격/마나/처치 등 후속 발동을 중복시키지 않는다. 원인별 로그 정밀도와 내부 합산 정밀도를 구분한다. 다중 대상에서는 각 대상의 저항·HP·중복 적중 제한을 적용하고 지원하지 않는 효과 또는 이동/사망은 명시한다. 발동 식별자는 전투 내 공격자 UID·행동 일련번호·종류·피해 packet 번호·대상 UID 및 효과 소유자/인스턴스 ID를 구분한다. 시전 시작 발동과 첫 적격 피해 발동은 서로 다르다. 한 행동당/행동의 대상당/개별 피해당 범위와 적격 조건을 근거로 명시하고 중복 전달·재귀·시점·효과 수명 및 피해 적용 전 ID 검증을 별도로 다룬다.

출력: 원인/유형/대상별 피해, 주 대상/범위 추가/전체 총 피해 및 DPS, 첫 시전, 공격/시전 횟수, 시계열, 지원 시 생존/처치 시간, 가정/경고, 필요 시 trace. 대량 탐색에서는 이벤트 로그를 저장하지 않고 상위 및 사용자 조합 재실행으로 생성.

## 5. 탐색 및 통계

일반 완성 아이템 n종의 순서 무관 3슬롯 중복 허용 상한 C(n+2,3). 장착 제한·슬롯·재료·고정 아이템으로 축소. 일반 후보 1개=1슬롯과 실제 점유 슬롯은 분리한다. 도적의 장갑처럼 하나의 아이템이 3슬롯을 차지하는 경우 EXACT3에 단일 레코드가 포함되며 하위 랜덤 아이템 분포는 별도 전투 시작 상태 모델로 계산한다. Audit23 공개 36종 인벤토리 후보와 occupied-slot-cost 구조는 가설 범위이고 실제 합법성 및 전체 제품 범위는 별도 승인한다. 중복/고유 그룹/특수 슬롯 데이터 제어. 장착 순서 영향 증거가 있다면 순서 있는 탐색 또는 명시적 장착 순서 조건 도입.

1. 합법 후보 생성 → 검증/제외 사유 집계 → 전수 계산 → 동일 목적함수 정렬 → 최적·비교 조합 상세 로그 재계산.
2. 확률 없는 모델은 결정론적. 확률적 상호작용은 단순 기대값 치환이 부정확할 수 있으므로 공통 난수/반복 샘플링 검토. 이벤트 수 변화에도 난수 대응이 깨지지 않도록 스트림 분리 검증.
3. 전체 후보 동일 최소 실험 정책. 상위 추가 반복은 독립 검증 seed, 쌍별 비교, 동점/불확실 처리. 탈락 후보가 실제 최적일 가능성 관리.
4. 단일 아이템 성능으로 사전 제외 금지. 병렬화·캐시·대칭성·증명된 pruning 우선. 근사 탐색 별도 모드.
5. 캐시 키에 데이터 해시, 엔진 버전, 모든 시나리오·제약·RNG·목적함수 포함. 패치 변경 무효화, 후보/결과 건수·취소 지원.

## 6. 기술 구조 후보

TypeScript 순수 계산 모듈 + Vite/React + Vitest + 필요 시 Web Workers. 데이터 수집은 Node.js/Python 중 소스 실험 후 결정. UI는 headless engine API 소비자. 브라우저와 CLI 동일 계산. 정적 웹 배포는 정책 검토 후. 기존 프로젝트 연구 전 확정 금지.

- src/engine/: 상태·규칙·전투
- src/optimizer/: 합법 조합·통계·탐색
- src/ui/: 입력·표시(계산 규칙 금지)
- scripts/: 수집·정규화·패치 diff
- data/: 매니페스트·허용된 정규화 스냅샷
- tests/: 단위·골든·통합·회귀
- research/: 실제 근거·실험·외부 감사

초기는 단일 저장소·단순 모듈. 원시 대용량/권리 미확정 자산은 Git에 적재하지 않고 허용된 위치에 해시/획득법 기록. DB·마이크로서비스·AI 런타임은 필요 입증 전 미도입.

### Audit32 timing integration decision

See [Audit32](../research/2026-12-16-core-engine-audit-32.md). Native autonomous step and explicit attack/cast phase model demonstrably differ on the same synthetic input (up to +39.74% finest tested dynamic AS+cast relative to explicit); neither is validated live. Continue reuse of native combat primitives and native finite/reference behavior; do not adopt default native scheduling as exact champion timing or build another scheduler without actual source/measurement. Champion profile acquisition, identity joins and field-level provenance are prerequisites. No production timing decision until actual evidence.
