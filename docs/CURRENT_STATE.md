# CURRENT_STATE — 최신 상태 (단일 정본)

갱신: 2026-12-16 KST / 단계: Phase 0 완료 → Phase 1 집중 심층 연구 (Phase 2 병행)

## 실제 상태

- 저장소: degong2-code/tft-theorycraft-engine. Public, 기본 main. 연결 계정 admin/push 권한 확인.
- 최초 HEAD: 4557bc201e98622070539273695db615ce473b5e.
- 초기 정본 커밋: 758613122225f244e903b40bdbbb636c27dc9760. README, .gitignore, docs 7개를 main에서 개별 재조회하고 HEAD 확인 완료.
- 초기화 패키지의 내용 기반 정리본이며 Public 결정과 실제 저장소 상태 반영(원문과 바이트 단위 동일하지 않음).
- 이슈 #1 RES-01, #2 DATA-01/02, #3 RULE-01/02 실제 등록.
- 초기 외부 연구 증거: [research/2026-12-16-initial-evidence.md](../research/2026-12-16-initial-evidence.md). 기존 시뮬레이터의 SHA·README·package.json 및 라이선스 파일 조회 결과, 공식 패치/Unreal 전환 및 데이터 접근 실패 기록.
- 현재 커밋 SHA는 Git 로그 기준. 외부 코드/원시 게임 데이터는 공개 저장소에 미포함. 자체 연구 probe/합성 테스트 및 Actions는 존재하며 실제 제품 계산 엔진/UI는 미구현.

- 사용자 추가 지시: 기존 프로젝트 심층 연구 우선, 가능한 검색 경로 확대. [외부 프로젝트 확장 조사](../research/2026-12-16-external-project-survey.md) 기록. Carson Hu set19 실제 배포 코드(타이밍/시뮬레이터/worker 및 19.1c 빌드 인덱스), tft_rl MIT 엔진/문서 일부, Fight Lab 19.1c, tftkit Set19 수집 설정, TFT Lab 등 확인. 기존 엔진 개발 결정 보류.

- 재개 후 핵심 엔진 감사: [core-engine-audit-01](../research/2026-12-16-core-engine-audit-01.md). Carson set19 정확한 HEAD f04d3276e695eebd4fe7f57f826f0dc1402fb978 고정, 실제 피해/목적함수/확률 발동/더미 모델 감사. tft_rl MIT의 기본 의존성 없음 및 스탯·효과·공격 세션·테스트 파일 확인. 코드 재사용 미결정.
- 자체 합성 검증 스크립트 [model_counterexamples.py](../research/experiments/model_counterexamples.py) 로컬 실행 PASS 2건 (커밋 a76e64a3353a610f0b522f8a0ce65a0cb8f9448e). 목적함수에 따른 순위 역전, 확률 발동 근사 오차 검증. 실제 TFT 수치/엔진 테스트가 아님.
- 소스 감사 커밋 9f9951bff6df99c1c0b37f69fadd241d619aa1f9.

- [core-engine-audit-02](../research/2026-12-16-core-engine-audit-02.md) (커밋 f9b845952b03c46b9a3f28ba2aa4e0053589f2c9): 로컬 DNS 장애를 Actions로 해결. 두 실제 workflow run [#1](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49695622042), [#2](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49695859071) 모두 success 및 job 로그 확인. tft_rl 고정 MIT SHA에서 동일 83개 starter 전투 테스트 각각 통과, container exit 0. 실제 TFT 정확도/전체 테스트는 별도.
- [source_probe.py](../research/experiments/source_probe.py) 및 [research-probes.yml](../.github/workflows/research-probes.yml) 추가. 공식 Data Dragon 16.23.1/16.24.1 HTTP 200, 로스터 94/특성 50, 최신 아이템 카탈로그 170/증강 346, ko_KR 94; 원본 및 data-only 해시, 두 버전 diff 확보. 수치/로직 부족, CDN 버전과 TFT 라이브 빌드 구별.
- CDragon 16.24 en_us JSON 전체 setData 35개 검사: 세트19 0개. 해당 경로 제외. LoLChess 지정 페이지 두 번 202/빈 응답. TFTKIT의 역사적 16.23.1 생성 결과 94/94 조인, 불일치 2건 확인. Fight Lab Rust 원본은 pinned tree에 없음; 공개 WASM/TS fallback 및 실제 schema 메타 patch=pbe, README 19.1c와 불일치. 상세는 감사 02.

- [core-engine-audit-03](../research/2026-12-16-core-engine-audit-03.md) (커밋 ed8fa1b15a49b77cc2254bfc7592e6f5c678174b): 독립 [upstream_dps_harness.py](../research/experiments/upstream_dps_harness.py), [Actions #3](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49697726254) success/job 로그 확인. historical fixture 8종→120 후보→112 합법/8 제외, 2개 샘플·3 seed·10초 더미 실험, 총 890회 PASS. 비반올림 HP loss/로그/실제 HP 감소 대조, seed replay, 역순 210회 차이 없음(모든 순열 증명 아님). 중앙값 2.719ms, p95 5.937ms, 실행 시간 합 3.176초. 세트19 수치/게임 검증이나 실제 최적 순위가 아니다.
- 추가 탐색: ThiTobal/tft-smeech-unlocker README에서 MetaTFT Set19 latest lookup 경로 및 DA_<Name>19 ID 형태 발견. 원본 접근/권리/19.2 최신성 미확정, 반복 요청 미도입. TFT Ninja/TFTSet 등 후보의 버전·출처 계보 불확실. 상세 데이터 확보가 최대 병목.

- [core-engine-audit-04](../research/2026-12-16-core-engine-audit-04.md) (커밋 02c7087ce3ba06d8ea859ec53702636e09d5e2b6): Carson set19 고정 SHA의 19.1 계열 JSON 4개 직접 파싱. 실제 export 88 champions/45 traits/91 items/31 augments, meta counts와 다름, 최신 19.2 데이터 아님. 공식 19.2 노트의 4개 필드 앵커(Ziggs/Ashe/Graves/Aphelios) 대조: 16/16 이전 값. 자체 [patch_anchor_audit.py](../research/experiments/patch_anchor_audit.py) 및 최소 사실 관측 JSON, [Actions 실행](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49698730823) success, unit test 5건 통과 및 역사적 4개 스냅샷 이전값 검출. 부분 일치로 최신/출시 승인하지 않음.
- 새 유력 프로젝트 Prismatic Playbook(CaoNhatLinh/tft-prismatic-guide, pinned 9d008493889941f871c2144fc655f8dc7e360fba): Tactics.tools 19.1 기반 보정과 19.2 published 상태 분리, DataTFT 팁/상호작용, patch-data 구조 조사. 신규 후보 HexKey(19.2 표시), Tactics.tools 상세 페이지, DataTFT simulator, TFT Flex. 실제 최신 수치 및 권리 미검증. MetaTFT/LoLChess 접근 문제 계속. 운영자 연락 경로는 확인, 연락하지 않음.

- [core-engine-audit-05](../research/2026-12-16-core-engine-audit-05.md) (커밋 595103d0159561e268d25756b0cffaa8b88e431d): 엔진 독립 loadout_search, 확장 harness v2, coverage_guard 구현. Actions [#4](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49700178593) success 및 [#6](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49716627861) 두 job success 로그 확인. 0/1/2/3슬롯 1/8/35/112 합법 조합, 고정 제약 210건, 순열 812건(1 seed) 차이 없음, 각 run 1750회 PASS, 자체 loadout 5 + coverage 5 unit tests PASS. upstream 83 PASS 재확인. historical fixture 8종 중 미등록 effect ID 3종, 합법 3슬롯 77/112에 포함. 이는 과거 fixture ID와 registry 불일치이며 실제 현행 구현 부재와 동일하지 않다. 순위 확정 차단(0~3슬롯 모두 false), 진단 실행은 가능. 실제 게임 정확도/최적 조합 검증 아님.
- 세트19 공식 AD/AP 증폭 변경 및 Carson의 역사적 파라미터 확인; item export Craftable 27 중 tactician 3 포함, 전체 일반 아이템 미포괄. Prismatic Playbook main 8bc2f5b04033b4bd3024a4ced2a6147567dfd385 재조회: 최신 커밋에도 champion 19.1c 및 item 원천 build PBE 표기. 현행 데이터 확보/권리/빌드 검증 미완료.

- [core-engine-audit-06](../research/2026-12-16-core-engine-audit-06.md) (commit 511831acf4311cb6ea26692718dc4a84296129e7): 이전 미기록 effect_contracts/research_optimizer 및 [Research contracts #1](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49717209461) completed/success, 총 21 unit tests PASS(신규 11 + 기존 10). 자체 [native_vertical_slice.py](../research/experiments/native_vertical_slice.py)는 pinned MIT native_stats reducer와 전투 엔진 및 기존 research optimizer 실제 연결. [Research probes #7](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49717597311) completed/success 로그 확인: native arithmetic 10건, 가상 3종 10조합/선택 조합 22회, 9회 적중, 합성 225 vs 108 DPS, 117/52% 차이, 48% 효율. 불검증 빌드 엔진 호출 전 차단. 실제 아이템·직스·현행 게임 수치 아님. upstream 83 및 diagnostic 1750회 재통과. native reducer 재사용 seam 검증, 실제 dynamic AD/AP projection 미구현.
- [직스 필드별 증거표](../research/2026-12-16-ziggs-evidence-matrix.md): 역사적 스탯/스킬/타이밍, 공개 19.2 변경 목표, UNKNOWN/CONFLICT 분리. 최신 원시 상세 데이터, 역할 마나·치명타·실제 타이밍·완전 카탈로그 검증 필요. 검색 색인만으로 최신 확정 금지.

- [core-engine-audit-07](../research/2026-12-16-core-engine-audit-07.md) (commit aa62f3dfd8d468c1291f20506aea04d6c95eeff0): [dynamic_hook_slice.py](../research/experiments/dynamic_hook_slice.py), [Research probes #8](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49718355700) completed/success 및 job 로그 직접 확인. 실제 MIT ItemDef 장착, registry 다중 hook, StatusEffect.native_modifiers AD/AP 동적 투영, passive/active 피해, 마나 overflow 및 잠금 중 지급 거부 통합. synthetic 10초 전투 2회 PASS: 무장착 9적중/3시전/150 DPS, 가상 1장착 9적중/5시전/277.6 DPS; 매 피해 이벤트·마나 ledger·최종 스탯·HP 감소 독립 대조. 실제 직스나 실제 아이템 아님. legacy 시전 즉시 피해, 근접·무치명타·영구 중첩 제한. 기존 83 upstream 및 native slice 재통과.
- 직스 evidence matrix 갱신 bd88a4419210cbdf155a428e2d5ddfe7c6fe5971: 19.1c Carson 실제 role JSON 및 Tactics.tools/TFTraits 검색 색인에서 공격당 마나 10 근거 확보. TFTraits 기존 모델 0.8s lock/0.57s hit delay/첫 시전 6.71s, TFT Flow 0.78s 및 공속 의존 설명과 검증 필요. 19.2 실제 build/상세 데이터 미확보. 이전 합성 mana_gain clamp를 실제 일반 마나 규칙으로 사용 금지(overflow 보존의 별도 검증 필요).

- [core-engine-audit-08](../research/2026-12-16-core-engine-audit-08.md) (commit a1d32b249f124f151583ecae07b95672bedf3719): [champion_timing_reference.py](../research/experiments/champion_timing_reference.py)와 [upstream_timing_audit.py](../research/experiments/upstream_timing_audit.py). [Research probes #10](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49719079345) completed/success 및 실제 두 job 로그 확인. 독립 rational timing 7 tests PASS(초기 #9 fixture 타입 오류 수정), pinned MIT engine 실제 타이밍 비교 8회 PASS. 역사적 2성 직스 무장착/무치명타/방어0 가정에서 first cast 6.714s, 30s 20타/4시전/3착탄 70.833 DPS; 공개 passive 변경만 반영 66.833 DPS, recovery 제거 가설 81.033 DPS. 기존 엔진 first cast 7.45(.05 tick)/7.32(.01 tick), 30초 즉시 cast 78.667 DPS, delayed/disarm 66.1/68.467 DPS. 모델 차이 확인, 실제 게임 정답 아님. 단순 tick 변경 또는 delayed callback만으로 일치 불가. 기존 계산/효과 재사용 유지, 시간 adapter 검증 필요.
- 직스 evidence matrix commit 2b6d1a63d968331b2de7cb003e892e83ee8f7e8c: Carson 19.1c 원시 chrono attack launch .4/unlock .7, cast unlock .779, bomb spawn .3183 및 speed 1900(source units), timing 집계 .8/.8333 확인. TFTraits 시작→적중 .57/후딜 .43/first cast 6.71은 외부 모델 설명. .57을 비행시간으로 오인 금지. 현행 실제 거리/공속/착탄/타이밍 검증 미완.

- [core-engine-audit-09](../research/2026-12-16-core-engine-audit-09.md): 작업 브랜치 work/timing-adapter-20261216, 구현 commit df0b2c40ff50342e549dfc3e059661e1957cc441. [explicit_clock_adapter.py](../research/experiments/explicit_clock_adapter.py), [Actions 49720241965](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49720241965) job success/로그 확인. 기존 reference 7 tests 및 14개 adapter 시나리오 PASS. 독립 Fraction 이벤트 큐 + 실제 MIT stat/land_attack/cast/resource/damage hook, 기준 모델 공통 timestamped multiset 및 실제 engine log/HP 대조. 10/20/30초 73.2/73.2/70.833 DPS, 최초 시전 6.7143s, 착탄 경계 355→590 피해. 모두 역사적 가설, 실제 게임 검증 아님. launch/spawn trace만, dynamic AS/periodic/status expiry/overlap/crit/이동/죽음/실제 아이템 미구현. 전체 tick loop 대체 아님. main은 이전 기준, 작업 브랜치에서 검토.

- [core-engine-audit-10](../research/2026-12-16-core-engine-audit-10.md): Draft PR #4 작업 브랜치 구현 commit ce38afb9eb57faf1e1caf1b238f76173ab4ef845, [dynamic_clock_slice.py](../research/experiments/dynamic_clock_slice.py), [Actions #2](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49720703522) completed/success 및 로그 확인. 기준 7 + 기존 adapter 14 재통과, 신규 dynamic 8 시나리오 PASS. 실제 MIT ItemDef/PERIODIC/native stat/status expiry/on-hit hook 연결, 정확한 deadline 및 만료→pulse→action 순서, 공격 시작 AS/발사 AD/적중 AP 가설 검증. 합성 4초 무장착 140 DPS, 1장 중첩 pulse 220 DPS, 2장 별도 pulse 230 DPS(조건 다름). 만료와 동시 적중 시 150+40=190, 직전 종료 0. 고정·동적 clock은 별도 연구 코드, 동적 cast/mana 통합·실제 아이템/현행 검증 미완. main 미병합.

- [core-engine-audit-11](../research/2026-12-16-core-engine-audit-11.md): 통합 clock + 기존 MIT 효과/마나/시전/상태 + 기존 optimizer 실제 결합. 구현 f601eceffbd30769fae4c7dcd130e8c06a82019c, at-most 489bea1c6c06331bcb8bbc97a94770a9add86ba5, CI 파서 수정 6c102ee8a375b85a013a309867ff95906d0e9bc4. [run #5](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49723370418) success/log 확인, 기준 7 + optimizer 8 unit tests, 기존 14+8 회귀, 통합 39회 PASS(일부 중복 시나리오). run #4 JSON 키 순서 parser failure 수정. 역사적 직스+합성 2종 아이템 0~3슬롯 7 후보에서 2슬롯 116.7 DPS > 정확히 3슬롯 113.1 DPS; 비단조 반례. slot_policy EXACT/AT_MOST 분리(기본 EXACT), 불완전 카탈로그 계산 전 차단. 73.2 DPS 비교 대상 대비 손실 39.9/43.5. 실제 아이템/현행 게임 검증 아님. main 미병합.

- [core-engine-audit-12](../research/2026-12-16-core-engine-audit-12.md): 실제 역사적 라바돈/쇼진/대천사 3종의 사실값을 독립 구현해 unified clock/기존 MIT 효과와 연결. 구현 348adb1685900297b203dc07a2c96fd3714ee35c, 생성자 combat-start hook 수정 02a49a96e17869a589a2ffc6f5671e469185dd68, [run #7](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49725343151) success/실제 로그. 10/30초 각 20 조합 및 delta-only 1회=41 PASS. 10초 3종 부분집합 leader 라바돈×3 265.062, 30초 대천사+라바돈×2 280.902667 vs 대천사×3 280.73(근소 차이). 실제 게임/현행 추천 아님. 0.25s mana regen, AP 합산 배율/착탄 snapshot/action boundary 등 가설. 실제 research_search BLOCKED_EVIDENCE(전체 데이터/게임 미검증). 구인수/내셔/푸른 파수꾼 사실값 추가 조사, 미연결. main 미병합.

- [core-engine-audit-13](../research/2026-12-16-core-engine-audit-13.md): 사용자 확정 DPS/총 피해 및 스플래시 핵심 범위. 실제 MIT 다중 대상/hex 거리/저항/피해 코어 재사용, 역사적 직스 2성 주 대상 235/인접 105(100 AP). 구현 cbd7a8422e7ba07f8ab0f8b49ce7535419933012 및 정밀도/차단 검증 cd0742a241df18741ae583cd3c7799729ac7cb26. [run #8](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49728024936) 및 [#9](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49728110718) job success/실제 로그: 신규 29회 PASS(경계 7, 10/30초 각 10개 정확히 3슬롯, 비교 2), 잘못된 입력 5개 차단, 기존 회귀 7+8 unit tests 및 14+8+39+41 실행 통과. 무장착 10초 주 732/인접2명 추가210/전체942, 비인접0. 30초 부분집합 주 대상 1위 라바돈×2+대천사 280.9027 DPS, 전체 1위 대천사×2+쇼진 412.1773 DPS(동일 배치의 전체 기준). 실제 게임 추천 아님. 간편 명시 대상/정밀 고정 배치 지원 연구, 실제 19.2/다중 유닛 이동·사망·광역 proc 미검증. 두 목적 모두 전역 탐색 차단. 정본/설계/로드맵 갱신. main 미병합.

- [core-engine-audit-14](../research/2026-12-16-core-engine-audit-14.md): Action/Packet/Rule owner identity 및 once-per-action/target/packet 연구 계약. 구현 fe830ea9761464820316e4c2bcc2a92a5542530a, owner binding 29cb03566dbf8bf5b78d35976aea52b6762cb87c. [run #11](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49728885698) job success/로그 확인: 신규 단위8 + 실제 MIT 합성 발동 통합9 PASS, 기존 7+8 unit 및 14+8+39+41+29 실행 회귀. 3명 적중에서 action +2 vs target/packet +6 mana, 독립 copy 2개 +4, 마나 잠금 +0. 같은 대상 복수 hit/추가 wave/동일 시각 다른 공격자/중복 packet/잘못된 scope 검증. 실제 아이템 효과로 승인 아님. 역사적 공허 지팡이/최후 속삭임/모렐로/붉은 버프/내셔/철퇴 원시 효과 재확인, 미구현. batch 이후 발동 및 피해 적용 전 중복 방지 미완. main 미병합.

- [core-engine-audit-15](../research/2026-12-16-core-engine-audit-15.md): 역사적 공허의 지팡이 실제 ItemDef + pinned MIT void_staff ON_HIT hook 직접 재사용, 대상/copy별 정확한 expiry·refresh, 비중첩 MR 감소. 구현 8054813a7809400542421e60a8d0fa6cc5f75393, [run #12](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49729901725) job success/로그 확인: 신규 11회 PASS, 기존 23 unit tests 및 140 통합 실행 회귀(14+8+39+41+29+9). MR100→70, raw100 최초50/감소 후58.823529/만료50, 1~3 copy 동일 저항 효과. 30초 0/1/2/3 copy 전체 DPS 47.6667/86.7765/126.7917/177.7498, 동일 고정 배치/저항·가설. 동일 cast batch 재호출을 피해 이전 차단, HP/log/packet 불변. 다른 아이템 혼합 최적화 및 실제 19.2 검증 미완. main 미병합.

## 확정 및 후보

- 사용자 결정: Public 저장소. SHA-1 설정 권장 안내, 저장소 해시 방식 자체는 별도 검증하지 않았다.
- 핵심 목표: 한국어 웹앱, 조건별 최적 3신기 및 DPS 비교. 일반 TFT/일반 완성 아이템 우선은 초기 설계 범위.
- TypeScript, 이벤트 기반 또는 틱 모델, React, 브라우저 병렬 계산은 연구 후 선택할 후보.
- 프로젝트 라이선스와 제품 배포 미결정.

## 미완료 및 차단

- 공식 19.2 공개 확인. 한국 라이브 빌드/핫픽스/상세 전투 데이터 미확인. Data Dragon 공식 카탈로그 실제 확보·재현 성공이나 전투 수치/효과 원본 부족. 기존 CDragon 경로는 세트19 부재, LoLChess 자동 접근 실패. 새로운 허용 데이터 경로 필요.
- 기존 Teamfight Simulator 조회 최신 커밋은 2024-03-16, README는 6.5 기준. package.json에 ISC 표기 있으나 LICENSE 및 LICENSE.md 미조회. 실제 코드/의존 권리/실행 감사 미완료. 직접 재사용 보류.
- TFTraits 공개 모델의 타이밍 설명 및 일부 수치 확인, 실제 동일 조건 실행/게임 일치 미검증. Fight Lab WASM/자료 권리·버전 미확인. tft_rl MIT의 83개 전투 테스트 반복 통과, 자체 전수 탐색 및 native reducer/실제 dynamic item/ability hook 통합 실증. 전체 제품 엔진 채택/Set19 이전/브라우저 성능 미결정.
- 전투 수식·타이밍·효과·상호작용 및 관측 미검증.
- G0~G6 제품 전체 미통과. audit 01~15 참조. 실제 역사적 공허의 지팡이 11회 PASS 및 기존 회귀. 실제 게임 정확도/현행 데이터/제품 미검증.

- [core-engine-audit-16](../research/2026-12-16-core-engine-audit-16.md): 역사적 실제 아이템 4종 통합 ShredClock 및 혼합 전수 탐색, 구현 e73df91d7b4e4241952a932f4a828d5bf616a4a7, 임의 비교/고정 슬롯 d4d6af39ed503b5db3d3b56fbe39aded85a24fe9. [run #14](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49732662320) job 153202204456 completed/success 및 원본 로그 확인. 23 unit, 기존 151 통합 재통과, 신규 harness 338회(6조건×35=210 평가, 기존 모델 126회 직접 회귀, 명시적 적중/역순 2회). EXACT20/AT_MOST35, 공허 1개 고정 EXACT10/AT_MOST15, 임의 비교 조합(고정 제약 외 포함) 검증. 10초 이질 저항 다중 대상: 주 139.185 DPS 라바돈×2+공허, 전체 194.586 DPS 라바돈+쇼진+공허. 30초 동일 저항: 대천사+라바돈+공허 전체 223.818 DPS. 최초 피해 전 MR 감소 대안은 독립 oracle만 비교, 12개 목적·조건에서 leader 불변이나 30초 이질 저항 전체 233.127 DPS로 변화; 다른 가설 민감도 미검증. 19.2 자료/관측 및 실제 게임 합법성 미확정, 전역 최적·출시 차단 유지. main 미병합.

- Audit 17 구현 후보: 4종 전수 가설 민감도, exact rational 순위/동률/최악 regret, 일부 타이밍 대안 실제 엔진 검증. **CI 결과 미확정**.

## 다음 작업

1. P0-2: 실제 4종 혼합 연구의 순위 민감도 확장. MR 최초 피해 전/후 oracle 결과를 시작점으로 passive eligibility, 라바돈 복수 배율, regen/lock/overflow, 타이밍/스냅샷 가설별 상위 조합 차이와 순위 안정성 검증. 근소 순위는 확정 금지. 필요시 엔진 대안 가설 경로를 명시적으로 검증.
2. RULE-03: 최대 체력 기반 지속 피해에서 실제 최대 HP와 평가용 HP 분리 및 유한 HP/사망/과잉 피해 계약. burn tick/refresh/귀속/비중첩. 구인수 높은 AS와 중첩 투사체, 내셔 치명타 연계 마나, 일반 packet 피해 전 중복 차단 및 failure scope 확장.
3. 실제 19.2 자료·관측 확보 병행. 공식 패치 목록 재확인, Carson set19 HEAD 및 build index는 19.1c 그대로. 반복 검색보다 허용된 신규 원천/실응답/빌드 매핑 필요. 제한 범위 UI/성능 실증, 전역 최적/출시 차단 유지.
4. PR #4 검토, 스택/권리 ADR. main과 작업 브랜치 구분.
