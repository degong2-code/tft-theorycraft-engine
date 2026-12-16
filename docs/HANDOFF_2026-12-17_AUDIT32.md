# TFT Theorycraft Engine (3chess) — 새 채팅 독립 복원 체크포인트 / Audit 32

기준: 2026-12-17 KST 인계 작성, 개발 증거는 2026-12-16 Audit 32까지. 이 문서는 **신규 세션의 방향을 고정하는 체크포인트**이며 지속 갱신되는 [CURRENT_STATE](CURRENT_STATE.md), 실제 Git/코드/CI를 대체하지 않는다. 이전 Audit15 체크포인트는 역사적 기록이다. 이전 채팅을 읽지 않아도 복원하되, 이 문서의 과거 SHA로 롤백하지 않는다.

## 1. 프로젝트 목적과 성공 정의 — 변경 금지

**현행 TFT 전투 규칙과 실제 데이터로, 주어진 조건에서 기대 DPS/총 피해를 최대화하는 합법적인 일반 완성 아이템 3개(3신기)를 전수 계산하고, 사용자가 가진 조합이 그 최적 대비 얼마나 좋은지 보여주는 한국어 웹앱.** 통계적 인기·승률 기반 추천, AI 추측, 단일 타격 계산, 후보 일부만 비교하는 계산기로 대체하지 않는다.

- 입력: 챔피언·성급·전투 시간 T>0, 대상의 체력/방어력/MR·수/종류·적중 조건, 팀 규모와 활성 특성, 지원되는 외부 효과, 보유/고정 아이템과 합법 장착 조건.
- 출력: 최적 조합 및 사용자 선택 조합(0~3 슬롯), DPS 절대 차이, 상대 효율, 손실률, 총 피해, 기본 공격/스킬/아이템 기여도 및 대상별/시간별 피해. 최적 DPS=0이면 비율 N/A.
- **스플래시/광역 피해 필수**: 주 대상 P, 나머지 대상 S, 전체 D=P+S 각각의 총 피해 및 고정 T 기준 DPS. PRIMARY 혹은 TOTAL 목적함수를 사용자가 선택한다. 단순 적 수=N을 모든 스킬의 N명 적중으로 사용하지 않는다. 명시적 적중 가정과 정밀 보드 모드는 구분한다.
- 합법 조합 생성(EXACT3 기본, AT_MOST 및 고정 슬롯 별도), 아이템 중복/고유 그룹/실제 점유 슬롯, 순서 효과가 있을 수 있는 경우를 고려. 동일 T 내 총 피해와 DPS 순위 동일. 주·전체 피해 최적은 다를 수 있다. 최적은 모델·조건·목적·탐색 범위 안의 기대값 최적이지 무조건 실제 게임 최고가 아니다.
- 초기 범위는 일반 TFT/일반 완성 아이템/조건부 단일 공격자 모델의 검증 가능한 대표 사례 → 해당 세트 전체 챔피언/일반 아이템/특성·팀 조건 → 패치 대응. 탱킹·유물·찬란한·증강·팀 배분은 후속 확장. 전체 게임 경제/애니메이션/실시간 자동 플레이 재현 자체가 목적 아님.
- 최종 성과는 실제 조건 입력→검증된 계산→합법 조합 완전 탐색→비교 출력→한국어 UI. 연구 보고서 숫자, 합성 테스트 수, UI 목업만 증가하는 것은 제품 완료가 아니다.

## 2. 변경 불가 개발 방식 — 재사용 및 메커니즘 우선

사용자가 강조한 근본 취지는 다른 사람들의 기존 연구를 최대한 활용하여 0부터 만들지 않는 것이다. **기능별 폭넓은 외부 탐색은 필수 게이트**([PROJECT_CANON](PROJECT_CANON.md) v0.4 §3.13~15, [QUALITY_POLICY](QUALITY_POLICY.md) §1.1). 관심 기능별 GitHub 코드/저장소·공개 웹앱·AI로 만든 프로젝트·연구/라이브러리·커뮤니티를 복수 경로와 필요시 한/영/중 및 타 분야까지 탐색한다. 기존 연구 기록으로 중복 탐색을 줄이되 새로운 기능의 공백을 빠뜨리지 않는다. 한 기존 저장소만 확인하거나 검색 결과만 나열하지 않는다.

1. 해결할 제품 공백과 수락 조건을 먼저 정의.
2. 유력 후보 실제 소스/데이터/테스트/버전/라이선스/실행 범위 확인.
3. 직접 재사용 / 일부 재사용 / 설계 비교만 / 보류 결정. 이미 있는 기능은 새로 쓰지 않고 정확도·권리·호환성 때문에 불가능하거나 미구현인 최소 차이만 구현. 기존 완성제품이 목표를 충족한다면 중복 개발을 축소.
4. 독립 기준값/실행/통합 회귀로 검증하고 재사용 부분과 자체 차이를 기록.
5. 제품 결정의 가치가 낮은 반복적인 조사나 합성 probe 증식을 중단한다. 모든 외부 성과를 조사했다고 주장하지 않는다.

UDRP 0.1.0-alpha.4 사용자 제공 방법론을 Audit30부터 실제 참고 적용했다. 전문은 공개 저장소에 복제하지 않는다. 최신 사용자 제공본이 있으면 읽어 적용하며, D0(검색 언급)/D1(원문 문서)/D2(실제 구현·테스트)/D3(실행)/D4(과제 적용·독립 검증)를 구분한다. 과거 검증 범위보다 넓게 등급을 승격하지 말고 원자료 계보가 같으면 독립 근거로 중복 계산하지 않는다. UDRP 성능 자체는 검증되지 않았다.

**공격력·AP·AS·치명타·저항·마나·상태·피해 패킷·발동·틱·스택 등 공통 primitive부터 구현/검증 → 아이템·특성·증강·챔피언 효과를 데이터로 매핑 → 필요한 예외만 제한 핸들러.** 개별 아이템마다 새로운 계산기나 전용 시계/핸들러를 만드는 접근 금지. 실제 수치/조건이 달라지면 데이터 교체로 처리 가능한 구조가 우선이다. 그러나 같은 능력치라도 공격 준비/발사/착탄/회복, 거리/투사체, 마나 획득·잠금과 스킬 시전/패시브/대상 선택이 다르면 DPS가 달라진다. 챔피언별 CombatProfile은 반드시 보존한다. 근거 없는 일반화, 과도한 DSL, 전면 엔진 재작성 금지.

## 3. 실제 저장소 및 복원 순서

- 저장소: [degong2-code/tft-theorycraft-engine](https://github.com/degong2-code/tft-theorycraft-engine) (Public).
- 개발 브랜치: `work/timing-adapter-20261216`, 인계의 개발 기준 HEAD `6e6c85382cdbf4340936856af846d53bcfaa89bf` (Audit32).
- main HEAD `24284be2a8a8b4ff1fb03dc3b4363569d8e3cab7`; [PR #4](https://github.com/degong2-code/tft-theorycraft-engine/pull/4) open/draft, 작업 브랜치→main, 미병합. main만 읽으면 Audit 후반 개발을 놓친다. 인계 문서 커밋 때문에 브랜치 HEAD가 위 기준보다 전진할 수 있다.
- 최신 실행 코드 커밋 `2b94fbe189747084c709653b3ec33b32720d5550` (Audit31). [run31](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49754967341), job 153275391642 completed/success, 원본 로그 338,008자 인계 시 재조회. NATIVE_TIMELINE result cases=19, global_search_blocked=true, product_release_allowed=false 직접 확인. Audit32는 증거/문서·coverage JSON 변경, 새 전투 실행 없음.
- Audit30 [run30](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49753922772), job153271890014 success. Audit30까지 11,337회, Audit31 신규19 → 11,356회 기존 기록상 PASS(누적된 회귀/오라클/실행 체크 포함, 독립 실게임 검증 건수 아님). 이전 upstream 83 starter tests는 별도 workflow에서 반복 실행한 값.
- 단계는 Phase0 완료 후 Phase1 집중 연구/Phase2 병행, 제한 연구용 prototype·탐색 실증 있음. 실제 현행 제품 엔진/웹앱은 미구현이고 G0~G6 전체 통과 없음. 현재 제품/전역 최적 출시 차단 유지.

**새 세션 첫 턴은 읽기 전용 독립 복원**:
1. 실제 최신 branches/HEAD/PR/최근 commit/workflow 상태를 조회한다.
2. 작업 브랜치의 README → docs/PROJECT_CANON.md → QUALITY_POLICY.md → CURRENT_STATE.md → ROADMAP.md → ENGINE_DESIGN.md → RESEARCH_PLAN.md → HANDOFF_PROTOCOL.md를 읽는다. 이 체크포인트 및 후속 변경도 확인.
3. research/2026-12-16-core-engine-audit-30.md, -31.md, -32.md, roster-source-coverage.json(같은 날짜 접두어), mechanism-coverage-audit.md, external-project-survey.md 및 필요한 Audit16~29 원문/실제 코드/CI 로그를 읽는다. 이전 감사 전체를 무조건 재수행하지 않는다.
4. 상태 충돌은 실제 해당 ref의 코드/테스트/실행 기록 우선, CURRENT_STATE는 최신 설명 정본, 프로젝트 목표·확정 사용자 결정은 PROJECT_CANON 기준. 전투 규칙 자체는 해당 패치 근거/실측 우선. 오래된 요약을 새 사실로 승격 금지.
5. 복원 보고: 현재 목표/금지 사항, 실제 브랜치/HEAD/PR와 CI, 검증 범위 및 차단, 첫 재개 작업, 미조회 근거를 밝힌 뒤 사용자 '진행'을 기다린다. 복원 단계에서 코드 수정/커밋/PR 병합/배포 금지.

## 4. 주요 마일스톤 — 완료한 연구를 반복하지 말 것

| Audit | 검증된 범위/전환점 | 보존할 한계 |
|---|---|---|
| 01~15 | 기존 프로젝트 심층 탐색, pinned MIT engine의 83 starter tests, stat/damage/resource/hook 연결, 명시적 clock·탐색·coverage guard, 독립 oracle, 직스 historical profile, 광역/대상별 피해 및 proc identity, 공허 MR shred | 초기 체크포인트 [Audit15](HANDOFF_2026-12-16_AUDIT15.md); 역사·합성 범위 |
| 16~17 | 4종 혼합 0~3슬롯/고정 슬롯/임의 비교/PRIMARY·TOTAL 전수, 16개 가설 민감도(12개 전투조건×목적 모두 최소 한 가설에서 leader 변경) | 미검증 타이밍·효과 해석이 최적 조합을 바꿀 수 있음 |
| 18~19 | 실제 native burn/wound/hook 재사용, 유한 maxHP, 비중첩·refresh/expiry, 6종 혼합 ordered search | 100만 HP dummy를 실제 burn 기준 maxHP로 사용 금지; 순서 차이는 모델 결과이지 실제 장착 순서 효과 확정 아님 |
| 20~21 | native projectile launch/tick 및 구인수 재사용, actor phase와 flight 분리, 7종 120 multiset/400 ordered candidates, 10/30초 전수 | 동적 AS 진행률 보존 가설은 별도 oracle 비교; 실제 타이밍 미검증 |
| 22 | **메커니즘 우선 전환 확정**. 7종 JSON rule migration parity, 동일 스탯의 다른 profile에서 DPS 차이 입증 | 고유 프로필/스킬 무시 금지, 전용 아이템 핸들러 증식 금지 |
| 23 | 일반 완성 36종 후보(8기본 재료 36쌍) 전수 mapping, 42 requirement label, historical 24/36. upstream registry 36/36 존재. occupied-slot cost, 도적의 장갑 3슬롯; EXACT 7771/AT_MOST 8437 구조 후보 | Registry 존재≠제품 구현. 합법성은 별도; 전체 runtime 실제 탐색 0, BLOCKED_EVIDENCE |
| 24~27 | bounded exact probability replay/독립 oracle, stat/mana multiplier·role 조건·per-copy stacks·packet event·capstone·HP threshold shield | 평균 마나 치환 반례: 1.6초 exact243.75 vs 평균치 대입287.5(+17.95%). 미지 RNG·크리티컬 상한·상관, controlled packet과 전체 전투 경로 분리 |
| 28 | 피해 적용 전 stable action/packet identity batch 승인, armor/MR 공통 감소, native finite HP/shield/heal/death/retarget/fizzle 검증 | 일부 controlled probe only; 전체 native call dedup과 survival scheduler 보증 아님 |
| 29 | 일반 36행 재매핑: historical parity7, fixed-profile3, compile-only7, rule gap7, source missing12; 공통 compiler로 10 record 추가 | 새 fixed-profile 3(죽음의 검/푸른 파수꾼/적응형 투구), compile 가능≠runtime 승격. 현행 검증0 |
| 30 | UDRP 적용. 기존 exact replay와 oracle 재사용해 IE/JG/Nashor 역사적 레코드 19 profiles/265 terminal paths, 1028 신규 PASS | 2.6초·base crit0·고정 생존 합성 제한. 7 historical parity 및 3 fixed-profile과 별도 증거 축 |
| 31 | 실제 native whole-step vs explicit clock 비교 19 PASS, native finite scenario 및 seeded replay | PASS는 비교 수행/불변조건 성공, 두 모델 일치 아님 |
| 32 | 통합 방향 결정, 실제 TFTKit 94 챔피언 기초 필드 파싱·Carson ID join/타이밍 커버리지 JSON, 19.2 필드 충돌 발견 | live verified0, 현재 raw 및 실측/권리 미확정; 신규 합성 엔진 테스트 없음 |

주요 파일: research/experiments/ 아래 loadout_search.py, coverage_guard.py, research_optimizer.py(탐색·차단), effect_contracts.py, proc_contract.py, scoped_proc_slice.py, event_packet_slice.py, finite_packet_slice.py(효과/이벤트), explicit_clock_adapter.py, dynamic_clock_slice.py, unified_clock_slice.py, projectile_slice.py, native_timeline_slice.py(시간 비교), mechanism_catalog.json/mechanism_slice.py(공통 데이터 규격 및 compile), normal_item_coverage.json/mechanism_coverage.py/historical_item_mapping.json/mapping_slice.py(카탈로그/커버리지), probability_slice.py/mapped_probability_slice.py(확률), patch_anchor_audit.py/patch_anchor_observations.json/source_probe.py(데이터 근거). 개별 역사적 slice와 독립 oracle은 회귀 기준으로 유지; 이것을 완성 제품 모듈로 오인하지 않는다.

## 5. 엔진 통합 결정 — Audit31~32의 핵심

재사용 핵심: [calebyhan/tft_rl](https://github.com/calebyhan/tft_rl) MIT pin `bf0ddd3bd54bac6c88439fdde0b13aa8ca189ca5`. native stat reducer/status/resource/damage/resistance/item registry & hooks/crit/마나, native target selection/death/retarget/projectile 등을 계속 활용. 현재 컨테이너 CI에서 pinned source/fixture를 sparse-checkout 후 네트워크 없이 실행한다. 외부 원본을 저장소 전체에 복제하지 않았다. upstream Set18 이전 과정 및 과거 final-fight winner accuracy 58.5%는 실제 Set19 DPS 정확도가 아니다.

| 동일 합성 10초 조건 | explicit clock DPS | native dt 1/8 | dt 1/16 | dt 1/32 |
|---|---:|---:|---:|---:|
| 기본 공격 |100|90|90|90|
| 동적 공속 |140|120|130|130|
| 시전 |130|150|150|150|
| 동적 공속+시전 |156|208|186|218|

마지막 조건 +39.7436%(finest native vs explicit hypothesis), first launch/impact .25/.5 vs 1/1.25초. **실제 게임과의 오차율이 아님.** 틱 축소만으로 해결되지 않음: native elapsed timer, ready cast tick, 즉시 피해 vs explicit windup/cast/impact 및 진행률 가설. native finite target 두 대상 HP loss150/300, 고정 10초 DPS45는 해당 합성 검증만.

결론: 공통 native primitives를 재사용하고 explicit profile clock/독립 oracle 및 native finite/reference 테스트 유지. native 기본 스케줄러를 모든 챔피언 실제 시간으로 채택하거나 새 스케줄러를 무작정 작성하지 않는다. 실제 빌드/챔피언별 launch/length와 cast timing, dynamic AS progress, 마나 gain/lock, 거리·flight 및 각 행동/효과 순서에 대한 근거로 최소 adaptor를 결정한다. 기술 스택 및 production scheduler 최종 ADR은 미결정. Python 연구를 TS로 성급하게 재작성하지도, Python을 최종으로 선결정하지도 않는다.

## 6. 자료 확보 및 실제 게임 검증의 경계

목표 기준은 Set19 공식 19.2(공식 노트 2026-12-15 19 UTC, KST 16일 04시) 일반 TFT. 한국 라이브 빌드·중간 패치/핫픽스·정적 데이터 버전 매핑 미확정. 새로운 패치가 있는 경우 사용자 목표와 버전 스냅샷을 구분하여 재확인한다.

| 자료 | 실제 확인한 범위 | 활용 및 차단 |
|---|---|---|
| 공식 [Riot 19.2 노트](https://teamfighttactics.leagueoflegends.com/ko-kr/news/game-updates/teamfight-tactics-patch-19-2/) / Developer Portal | 공식 delta, Unreal 19.1 전환; DDragon 16.23.1/16.24.1 카탈로그 실응답/해시 | package version≠TFT live build. 채워진 이름/ID 카탈로그≠전투 상세 |
| TFTKit (nkhoit/tftkit) `9797d3b2a47047b6da900d13363794785dca3974`, web/traits/sets/19/data.json blob `39016b0a46bac44807705d8c1e8be0013f219f11` | Dec1 16.23.1 snapshot, 실제 JSON 파싱: roster94, 성급별 HP·AD/AS/armor/MR/range/초기·최대 mana/ability text 각각 94/94 populated. DDragon roster + LoLChess/Blitz 상세 결합 | 정적 레코드 100% 존재는 최신/검증 완료가 아님. 원자료 계보 관리, 라이선스 미확정 원본 공개 금지 |
| Carson set19 `f04d3276e695eebd4fe7f57f826f0dc1402fb978`, blob `013c3d134eb6b6c71a90958c893c56211c4ba634`, historical build rls-19.1.0.6110175.Set19.Shipping.live | shop79; TFTKit94와 exact ID77/alias 후보2/무후보15; exact attack launch+length 75/94. 연구용 19.1c historical data | 17 exact-ID gaps(15+2), 19 launch/length gaps(17+2; 기존 exact Nunu/Sona pair 없음). 실제 전체 cast/projectile/profile 커버리지는 더 낮거나 미상. Ahri/Seraphine alias 자동 승인 금지. Hero augment/별도 form 혼합 금지 |
| CommunityDragon | 기존 LoL CDragon 경로 Set19 부재; 신규 TFT 전용 Unreal 19.1 PBE export dir 확인 | 조회 목록의 19.2 미확인, 상세 combat JSON 미확보. PBE를 라이브로 승인 금지 |
| 최신 표시 공개 DB (HexKey/Little Buddy Bot/LUM.GG 등) | HexKey roster94, Little Buddy Bot Hero variants 포함 다른 범위, LUM.GG 19.2 직스 1성 passive 37% AP vs 공식 변경 33% | 사이트 전체 patch label이나 count가 필드 검증 증거가 아님. 단위/성급/form/빌드/조건별 검증. 19.2 변경 예: Adaptive Helm 30→35 resist, Dragon's Claw 6→9% maxHP, Nashor AS10→15, Steadfast HP250→300, Aurora projectile speed 증가(정확 값 미확인) |

핵심 현황: [roster-source-coverage.json](../research/2026-12-16-roster-source-coverage.json)은 실제 94 ID의 출처/필드 존재/alias/누락 상태 기록이며 runtime profile 데이터가 아니다. 기본 데이터 94/94(100% historical field presence), exact ID 77/94(81.9%), exact timing pair75/94(79.8%), 현행 게임 profile 검증 **0/94**. 아이템 36 후보의 historical source24/36, 12 source gaps, live verified0. 실제 관련 source subsets는 캐시/빌드 혼재. 필드별 source/build/hash/원문 위치/단위/해석/검증 상태와 conflict 기록. 공식 delta는 동일 엔티티/조건 확인 시 해당 필드 변경 근거일 뿐 전체를 current snapshot으로 승격하지 않는다.

외부 제품/코드: TFTraits의 top12 single-item prefilter는 전역 전수 요건 충족 증거 없음; AlphaSim/SIMTFT 200 fights 및 skill calibration, 데이터/코드/권리/실제 정확도 미확정. Carson historical 비교 및 replay-timing 도구 후보(D1, 실행/권리 미확인), TFTKit 상세 데이터, CommunityDragon, Fight Lab, Prismatic Playbook 등은 기존 감사에서 확인한 범위만 이용. 기존 자료 접근 실패(LoLChess 202·빈 응답, 특정 DDragon/Blitz 접근 실패, 다른 원본 빌드 혼재)를 기록하고 다른 허용된 경로 탐색; 실패를 서버 부재나 권리 승인으로 오인 금지. 동일 데이터 계보의 사이트끼리 독립 교차 검증했다고 주장하지 않는다.

## 7. 다음 개발 순서 — 지금부터 바로 실제 작업에 사용

**P0 / 다음 회차의 첫 과제: 실제 19.2 data/profile 병목 해결.** Audit32 이후 합성 primitive를 추가하기 전에 기존 확보 자료를 기반으로 실제 patch 계보를 복원한다. 19.1 출시/중간 패치(핫픽스 포함)/19.2 공식 변경을 필드 단위로 정리, 최신 실응답·build/region/mode 및 기존 94 roster에 대응. 전수 검토 가능한 patch delta ledger를 만들고 이전/새 값, identity, 적용 조건, 출처, conflict/unknown, 확인 가능한 범위를 연결한다. 가능한 새 raw/정규화 레코드·수집 방법을 확보하되 출처 권리 검토를 선행한다. 공식 수치와 제3자 값 충돌 시 이전/현재를 섞지 않는다. 성공 기준: 확인된 필드/미확인/충돌과 남은 수집 과제, 변경별 regression anchor를 실제 증거로 남김. 자료 확보 실패 시 정상 경로/원인/대안/차단을 남기고 독립적으로 가능한 다음 과제로 이동.

**P0 병행: 타이밍 및 아이템 source gaps.** coverage JSON의 19 launch+length gaps(별도 17 ID gaps)를 목록화해 타이밍 자료/공개 구현/허용 관측 도구 탐색; 75 historical pair도 19.2 변경 가능성 점검, cast/ability resource/공격 속도 변화/투사체 및 AoE 실제 프로필은 별도 채운다. 12 일반 완성 아이템의 상세 값과 효과 규칙 근거 확보; historical_item_mapping/normal_item_coverage를 전수 비교하고 누락/미구현/source/합법 슬롯 차원을 분리. 36 후보 및 전략가 3종/소비성/도적의 장갑 범위와 랜덤 생성 분포는 검증 전에 일반 EXACT 3슬롯으로 확정하지 않는다.

**P1 / 실제 프로필 통합 수직 슬라이스.** 최신성이 확인된 대표 일반공격형, 마나/시전형, 누적/다중대상형 챔피언을 골라 성급/스탯·고유 행동 및 특성/대상/적중 조건을 공통 메커니즘에 연결한다. 필수 필드 UNKNOWN이면 계산 차단 또는 명시 가설의 제한 연구 결과. 동일 조건의 독립 golden/가능한 통제 게임 관측/외부 모델 비교(외부 모델 동등성≠실게임 검증). 발사·착탄·시전·마나 락/regen·동적 AS·crit·피해 packet·유한 HP/retarget 및 상호작용의 end-to-end 검증. 이미 있는 primitive/테스트 재사용, 예외만 근거 있는 최소 보완. 실제 증거로 native/explicit timing 통합 ADR를 결정.

**P1 / 전수 탐색과 기대값 및 성능.** 지원되는 실제 전체 후보·제약 검증, EXACT/AT_MOST/고정 슬롯/임의 비교, PRIMARY/TOTAL, 같은 분모, 누락/중복/제약 위반 0. 단일 아이템 점수로 후보 사전 탈락 금지, 증명된 pruning만. 독립 베르누이 단기 exact model을 장기/실제 crit correlation·overcap으로 일반화하지 않는다. 정확 가능한 경우 exact; 불가능한 경우 재현 가능한 RNG, 독립 seed, 동일 최소 표본정책, 오차/상위 쌍별 순위 불확실성·모델 민감도 기록. 평균 마나로 임계점 대체 금지. 검증된 프로필로 장시간 및 전체 탐색 벤치마크, 대표 PC/브라우저 성능/취소, 필요 입증 후 병렬화/캐시. 미검증 조합 때문에 전체 검색 차단되면 사실대로 출력, 최적 badge 금지.

**P2 / 한국어 MVP와 전체 세트·패치 대응.** 검증된 headless 계산 계약 소비 UI만 구현, 엔진에 없는 수식 UI에서 만들지 않는다. 공식 한글명·허용 아이콘, 조건/가정/지원·제외 범위와 DPS/총 피해/비교 결과 및 시계열 확인. 제품 입력→엔진→탐색→출력 실증 뒤 점진적으로 모든 챔피언/일반 아이템/특성을 적용. 수집/정규화/매니페스트/diff/회귀가 실제 2개 이상의 버전에서 반복 가능한 구조(특정 set19 ID만 하드코딩 금지). 라이선스·Riot 정책 및 제품 등록/공개 배포 별도 결정. G0~G6 통과와 사용자 승인 이전 출시 금지.

## 8. 품질·효율 및 작업 종료 원칙

- UNKNOWN/DOCUMENTED/ESTIMATED/IMPLEMENTED/VERIFIED/UNSUPPORTED를 규칙·버전·조건별로 기록. 소프트웨어 PASS는 live verification 아님. 숫자 필드 존재·compile·hook 등록·historical parity·합성 profile·실게임 검증을 분리한다.
- G0 범위/빌드, G1 data, G2 규칙, G3 전투, G4 탐색, G5 UX/성능, G6 출시. 부분 통과를 전체 통과로 표시 금지. 저항 후 피해·실제 HP loss·shield·overkill의 의미 명시, 동일 고정 T, 독립 계산과 테스트/실측 근거 연결.
- 연구용 Python 모듈과 pinned engine, .github/workflows/clock-adapter.yml, research-probes.yml, patch-anchor-audit.yml, research-contracts.yml 활용. 실제 최신 HEAD와 해당 코드 실행 확인. 성공/실패/대기/미실행 구분. 로컬 네트워크 제약이면 허용된 CI 활용. 로그의 구조/필드 순서에 불필요하게 의존 금지. 누적 회귀와 신규 통계, 실제 라이브 관측 구분.
- Git 공개 저장소: 권리 미확정 외부 원시 숫자·데이터 전체·소스, 사용자 제공 사적 문서 전문/개인정보/비밀키 업로드 금지. 허용된 최소 관측·메타데이터/해시/공개 접근 경로 유지. 라이선스/공개 배포/실시간 연동 승인 전 임의 결정 금지. main merge 및 force 금지.
- 매 '진행' 회차에 실제 가치 있는 공백을 조사→판단→가능한 구현/검증→Git 기록까지 수행. 실제 개발을 할 수 없으면 차단 근거 및 독립적으로 할 수 있는 일을 명확히 보고. 우선순위가 달라질 때 근거와 영향 기록. CURRENT_STATE 최신 유지, 상세 실험은 audit에 저장, 체크포인트는 누적 전문을 복사하지 않도록 압축. 새 인계 때 최신 링크 갱신. 코드 변경 없는 인계 작업이 엔진 완료를 뜻하지 않는다.

## 9. 복원 완료 판정용 새 채팅 프롬프트

> 3chess / TFT Theorycraft Engine 프로젝트를 GitHub 정본 기준으로 **읽기 전용 독립 복원**하라. 저장소: degong2-code/tft-theorycraft-engine. main이 아닌 실제 작업 브랜치와 PR #4, 최신 HEAD/CI부터 확인하고 README와 docs/HANDOFF_PROTOCOL.md가 지정한 정본/최신 체크포인트를 읽어라. Audit32 기준 체크포인트 및 CURRENT_STATE, 실제 코드/CI와 후속 커밋을 대조하라. 핵심 목표는 현행 일반 TFT 전투 규칙 기반 한국어 조건별 최적 3신기 전수 탐색 및 사용자 조합 비교, 주 대상/스플래시 추가/전체 DPS와 총 피해다. 기존 외부 연구 최대 재사용 및 모든 신규 기능 전 폭넓은 탐색 필수, 공통 메커니즘과 데이터 기반 효과·챔피언별 전투 프로필 우선, 필요한 차이만 구현. 역사적/합성 검증과 현행 게임 검증을 혼동하지 말라. Audit31~32에서 native primitives 재사용 + 실제 profile/timing 추가 근거 필요 결정을 내렸고, 다음 병목은 19.1 중간 패치/19.2 field-level provenance 및 19개 timing/12개 item source gaps이다. 복원 중 변경하지 말고 목표·원칙·실제 개발 상태·검증 한계·최우선 작업을 보고한 후 '진행'을 기다려라. 임의 병합·출시 금지.

