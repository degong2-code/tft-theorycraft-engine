# 핵심 엔진 감사 06 — 통합 연구 API와 native reducer 수직 슬라이스

2026-12-16 KST. 최초 end-to-end 합성 계산 실증. 실제 직스/현행 TFT 계산은 아직 아님.

## 1. 이전 미기록 작업 복원

[Research contracts #1](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49717209461), HEAD c308b45f40b521fb2ec7983ea3bb1d6f4c657e7d, completed/success 재확인. 실제 job 153151765180 로그에서 effect_contracts 5, research_optimizer 6, loadout_search 5, coverage_guard 5: 21/21 PASS.
- effect_contracts.py (906f71777144dfa77d8a33f9efabee34b941936e): 독립 합성 증폭 및 치명타/마나 임계값 반례. 합산 140/복합 144; 두 공격의 정확한 상태별 기대 피해 52.5 vs 평균 마나로 단일 시전 가정 60. 실제 게임 수치 아님.
- research_optimizer.py (e8fee00c5bb4f15172d553a14f77ed53eac4c427): loadout_search와 coverage_guard 연결, 불완전한 catalog/비교 대상/시나리오/빌드에서 엔진 호출 전 차단. 비교 대상이 고정 조건 밖인 경우 구분. 유한 표본 순위는 기대값 전역 최적 증명 아님. 연구 API의 검증 플래그는 호출자의 주장일 뿐 자동 provenance 검증 아님; product_release_allowed 및 global_expected_optimum_proven 항상 false.

## 2. 기존 MIT 모듈 실제 재사용

pinned upstream calebyhan/tft_rl bf0ddd3bd54bac6c88439fdde0b13aa8ca189ca5, engine/native_stats.py blob 1dc2076f3813114f618e4a4228150bd1d834be61 직접 읽기. reduce_modifiers는 native float32 및 채널/연산 순서를 보존하는 독립 함수. engine/stats.py derive_stats의 legacy 가산 체계와 별개. native_stats.py의 Minimum은 ceiling, Maximum은 floor로 구현되어 있으므로 이름만 보고 반대로 해석하지 말 것. divide near-zero fallback, Override precedence, qualification 등은 실제 함수 계약을 연구해야 하며 현행 게임의 정확한 native 동작으로 승인한 것은 아님.

신규 자체 코드 research/experiments/native_vertical_slice.py (commit ac70d7db04d0b3db8d6c56d1ed40aed2470c6272). 실제 upstream 모듈을 import하여 계산; 외부 코드를 복사하지 않음.
- 10개 독립 기대값 사례: 합산/복합 증폭, 채널 순서, 미충족 qualification, override, 상하한, division, final addition. 결과 10/10.
- 가상 공격력 100, 공격 속도 1, 치명타/스킬/특성 비활성, 체력 100만·방어력 0의 대상, 10초, 0.05초 틱. historical fixture의 객체를 replace로 인위적으로 변형. 실제 champion 데이터로 해석 금지.
- 가상 아이템 flat(+20), ratio(합산 ×1.5 계층), amp(복합 ×1.25 별도 채널). native reducer 결과를 독립 Fraction 산식 (100+20*n_flat)*(1+0.5*n_ratio)*1.25^n_amp와 비교. 계산된 AD를 임시 챔피언 기본 스탯에 투영하여 upstream 전투 호출. 실제 장착/동적 효과는 이번에 연결하지 않았다.
- 3종 3슬롯 10개 전수, seed 2개씩 + 선택한 1슬롯 조합 2회 = 22회. 전투당 피해 이벤트 9, 피해량=공격 횟수×독립 계산 AD, 대상 실제 HP 차와 비교. 모든 경로 검증.
- 합성 최상위 amp/ratio/ratio: AD 250, 9회 적중/10초=225 DPS. 비교 flat 1개: AD 120, 108 DPS. 손실 117 DPS/52%, 효율 48%. 실제 TFT 추천 아님.
- 빌드 불검증 플래그로 재호출 시 엔진 호출 0회 증가 및 순위 차단. synthetic evidence만 확인했으므로 상품/게임 결과 출시 false.

[Research probes #7](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49717597311), HEAD ef25ce1bb9554390ec56166146954c53c50b346b, completed/success 및 두 job success 확인. upstream job 153153036785 로그: 83 upstream PASS, 기존 diagnostic 1750회 PASS, NATIVE_SLICE PASS(10 산술, 22회 전투). data job 153153036453 success. 전투 성능/게임 정확도 평가가 아니라 재사용 seam 실증.

## 3. 실제 챔피언 전환

[직스 필드 증거표](2026-12-16-ziggs-evidence-matrix.md) 신규 작성: C1 historical build의 실제 필드, 공식 19.2 공개 변경 목표, 다른 사이트 검색 색인의 버전과 제한, 필수 UNKNOWN/CONFLICT. 19.2 원시 상세 스냅샷은 여전히 미확보. 19.1c 마나 잠금 0.8 vs TFT Flow 0.78은 정의 또는 측정 차이 확인 전 단정 금지. 실제 역할 마나/치명타/피해/타이밍 및 전체 아이템 목록 부족. 구버전 + 패치 변경값만으로 라이브 승인하지 않는다. 

## 4. 결정 및 다음 작업

공통 계산 엔진/optimizer/reducer의 재사용 seam은 실행으로 실증. 직접 native reducer를 재구현할 이유가 줄었다. 다만 legacy derive_stats에 실제 dynamic AD/AP modifier 투영, 복수 아이템 effect_id, native 채널 맵은 미해결. 이번 synthetic AD 투영은 제한된 정적 실험용이며 운영 엔진의 스탯/효과 적용 순서 결정이 아니다. 전체 스택 ADR 미결정.
- 다음 데이터 작업은 evidence matrix의 UNKNOWN을 닫는 데 집중. 실제 최신 자료가 필요한 경우 정상 브라우저의 저장/사용 가능한 제공 경로 확보. 사용자가 제공한 자료 또는 운영자 허용 자료도 가능. 반복해서 동일 검색 색인을 최신 근거로 사용하는 행위 금지.
- 다음 엔진 작업은 실제 upstream hook/스탯 projection에서 공통 스탯 및 on-hit/마나 이벤트의 synthetic integration, 독립 시간/피해 검증; 대표 직스 모델에 연결 가능한 최소 조건을 확보한다. 전체 현행 데이터 확보 전에도 synthetic prototype 개선 가능, 실제 19.2 최적화는 차단.
- 연구 API의 scope/증거 플래그를 실제 provenance registry로 발전시키고 표본과 기대값 구분 유지. G0~G6 제품 전체 미통과.
