# 핵심 엔진 감사 02 — 실제 실행·데이터 접근·버전 검증

2026-12-16 KST. Phase 1 집중 연구/Phase 2 병행. 결과는 직접 API/코드 조회 및 실제 GitHub Actions 로그에 근거한다. 실제 TFT DPS 검증 완료나 라이브 서비스 출시가 아니다.

## 1. 실행 환경의 장애 해결

로컬 Python 3.13.5 환경에서 git ls-remote https://github.com/calebyhan/tft_rl.git HEAD 실패: Could not resolve host: github.com. 공식 versions.json 직접 호출도 URLError, Errno -3 DNS 해석 실패. 원본의 부재가 아니라 로컬 네트워크 제한이다.

사용자 저장소에 자체 작성한 메타데이터 조사기와 제한된 외부 엔진 테스트 워크플로를 커밋하여 GitHub Actions에서 실행. 공개 저장소에 원시 게임 데이터/외부 코드/외부 테스트 로그 원문을 저장하지 않는다.
- source_probe.py 최초 커밋 ff5d33e8ba3d29cb671343e195f4cd63632910f2.
- workflow .github/workflows/research-probes.yml 커밋 bdbaa94be477d6c31f19cc62d1a25574390398c0.
- probe 개선 커밋 1623ac9d800c24e74aa6f3e3bc383317d680b45a; 파일 blob 3fc305784dd93ea3d03830566bd60d8a76d226df, 로컬 파일 SHA-256 14c3446c742f87f16646a5d812d6f52be5473cfe61bbb40f4131f6570dc9907b. 로컬 파일 git hash-object 결과와 원격 blob 일치.
- 로컬 schema summary 최초 2개 fixture 통과, 개선판 5개 assertion 통과(40개 앞선 모드 뒤 세트19 탐지, 버전 헤더만 다른 데이터 해시 동일, diff 동일/변경, 누락 입력). 자체 합성 모델 반례 2건 Actions 재실행 통과.
- workflow는 contents: read, 저장된 checkout 자격증명 없음. 외부 테스트는 고정 SHA sparse checkout, Python 3.12 Docker, 네트워크 없음, non-root, 읽기 전용 mount, capability drop, 메모리/CPU/시간 제한. 원본 stdout은 임시 로컬 파일에만 저장하고 결과 수/exit code만 공개 로그에 출력. 테스트 컨테이너의 실행 성공은 게임 재현 증명이 아니다. 이미지 태그 및 pytest 간접 의존성의 완전 고정은 추후 보강 가능.

| 실행 | HEAD | 결과 | 데이터 job | 외부 테스트 job |
|---|---|---|---|---|
| [#1](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49695622042) | bdbaa94be477d6c31f19cc62d1a25574390398c0 | success | 153080000725 | 153080001089 |
| [#2](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49695859071) | 1623ac9d800c24e74aa6f3e3bc383317d680b45a | success | 153080802579 | 153080802033 |

두 실행 모두 API로 workflow/job 상태와 실제 로그를 재조회했다. #1에서 CDragon setData 표본 출력 30개 제한 문제를 발견, #2에서 전체 35개 모드를 집계하도록 개선했다. 소스 probe의 성공은 HTTP/스키마 관측 완료이지 필수 자료 전체 확보 통과를 뜻하지 않는다.

## 2. tft_rl — 실제 실행 검증 완료(제한 범위)

Upstream: https://github.com/calebyhan/tft_rl/tree/bf0ddd3bd54bac6c88439fdde0b13aa8ca189ca5
MIT LICENSE 확인(이전 감사). 두 실행에서 git rev-parse로 고정 SHA 확인, 기본 엔진과 starter_data 및 tests/test_combat.py만 sparse checkout하여 pytest 실행.

- 실제 테스트 결과: **83 passed, container exit 0** (#1, #2 각각 동일한 83개; 166개 서로 다른 테스트가 아니다).
- tests/paths.py (e2bc37caba1b84060e91a259fb4e38bd4b646402) 설명: 고정 starter_data는 13개 유닛의 손작성 샘플로 기대값을 독립 계산하기 위해 유지. 세트17/18 규칙이며 실제 19.2 일치 보장 없음.
- tests/test_combat.py (9b4464264007b248ac0dd4c49cbbe1576c70e217): fixture가 load_all → ItemRegistry → UnitInstance → place_team → CombatSimulator 경로를 실제 호출한다. 효과/시드/타겟/공속/이동/시전/투사체/피해 등 구조적으로 검증.
- Git recursive tree 조회: 엔진 135개 blob, 약 2.43MB; 테스트 트리 7113 blob 약 530MB. starter_data 5개 파일 약 21KB. 전체 upstream을 그대로 복제하여 유지하는 것은 불필요한 부담이며 코어/fixture 단위 선택이 효율적이다.
- engine/stats.py 137~249: 스탯 파생 및 레거시 상한/보너스 순서, native level profile 분기. 세트19 규칙으로 확인 전 그대로 채택 금지.
- engine/combat.py 75~155: timestamp, tick, actor, target, detail, 팀별 등록, 이벤트 필터; DPS 집계 adapter의 유력한 입력.
- engine/loader.py 1~90: strict schema, 그러나 unimplemented effect_id를 runtime에서 처리한다고 명시. 우리 전역 최적화에서는 불완전한 효과를 차단/표시해야 함.
- 코어 imports에 세트18 전용 ability/native 모듈이 존재. 기본 의존성 없음과 세트 독립성은 별개다.

잠정 판단: tft_rl은 **실행·검증된 MIT 코드 재사용 최우선 후보**. 아직 전체 테스트/실제 세트18 fixture/성능/Set19 포팅 비용은 미확인. 외부 코드나 데이터는 저장소에 복사하지 않았다. 다음은 고정 더미, 피해 귀속, 3슬롯 후보 반복 계산을 작은 adapter 실험으로 검증하는 것. 전체 양 팀 엔진을 그대로 제품에 사용하는지, 검증된 공통 모듈만 활용하는지 비교.

## 3. 공식 Data Dragon — 직접 응답 2회 재현

2026-12-16 10:46~10:48 KST. versions.json HTTP 200, 5,259 bytes, 505개 버전, 첫 값 16.24.1. CDN의 최신 값과 TFT의 19.2 라이브 빌드는 별개이며 이 데이터만으로 매핑 확정 금지. 실제 JSON version은 이번 응답에서 CDN 버전 16.24.1 또는 16.23.1이었다. 과거 조사에서 최신 문서 검색 응답의 TFT 버전 체계와 상충할 수 있음을 기록; 실제 payload 우선.

| 파일 (en_US, 별도 ko_KR 표기) | 16.23.1 레코드 | 16.24.1 레코드 | 실측 필드 |
|---|---:|---:|---|
| tft-champion | 94 | 94 | id, name, cost, tier, image |
| tft-trait | 50 | 50 | id, name, image |
| tft-item | 171 | 170 | id, name, image |
| tft-augments | 345 | 346 | id, name, image, description |
| tft-champion (ko_KR) | 94 | 94 | id, name, cost, tier, image |

전부 HTTP 200. 각 레코드에서 위 필드가 실제로 존재하는 것을 집계했다. 원시 item 수는 일반 완성 아이템 수와 다르다. 챔피언의 공격력/공속/HP/스킬/타이밍, 아이템/특성 효과 수치 자체는 해당 파일에서 확보되지 않았다. 공식 로스터/현지화/아이콘 카탈로그로 유용하나 전투 계산 근거로 부족.

### 3.1 버전 독립적인 실제 데이터 diff

#2에서 top-level version 등 래퍼를 제외한 data 객체의 canonical JSON SHA-256 및 레코드별 비교.

| 파일 | 추가 | 제거 | 변경 | 동일 |
|---|---:|---:|---:|---:|
| tft-champion en_US | 0 | 0 | 0 | 94 |
| tft-trait en_US | 0 | 0 | 0 | 50 |
| tft-item en_US | 0 | 1 | 1 | 169 |
| tft-augments en_US | 1 | 0 | 56 | 289 |
| tft-champion ko_KR | 0 | 0 | 0 | 94 |

두 버전의 챔피언 및 특성 data hash 동일. 전체 파일 해시는 version 헤더 차이로 달라도 레코드에 변화가 없는 경우를 구별했다. 변경된 아이템/증강 수는 JSON 레코드 변경이며 밸런스 수치 변경 수와 같지 않다. 두 버전 비교는 데이터 계층에 대한 초기 실증이지 Core v1의 두 게임 패치 검증 완료가 아니다.

### 3.2 16.24.1 원본 해시 (두 run 동일)

기본 URL https://ddragon.leagueoflegends.com/cdn/16.24.1/data/ ; en_US 또는 ko_KR + 파일명.json.
| 경로 | bytes | SHA-256 |
|---|---:|---|
| en_US/tft-champion.json | 14926 | 66c547d619290d5306d767fdf8c266873d1359fea9ec6c01c337aa313f29bf4f |
| en_US/tft-trait.json | 6516 | 0f8886fd2209eb1219e67df793f7fcb8fa585b41e8d85433fe2ba6d3ccf3e439 |
| en_US/tft-item.json | 25257 | d78c80e49edcd1fc5fdf63858ea0ee0fceeec7ff1d638bca7c4683b514e0f5a9 |
| en_US/tft-augments.json | 87342 | b8abe63eccececcb9160289f4e43ebf0102d75ec339917fe115e18831d9ece35 |
| ko_KR/tft-champion.json | 15195 | e92b24414c519fe5a820865dafd2c48989d33caf8318a90cdf5130af39cf46b6 |

16.23.1 및 data-only 해시는 run #2 로그 참조. 원시 자료를 공개 repo/artifact에 보관하지 않았다. ID 접두사 검사는 세트 추정 참고용일 뿐: 이번 94개 챔피언 중 기존 heuristic DA_19_/TFT19_ 일치가 1개뿐이었다. 로스터를 접두사 하나로 필터하면 심각한 누락 발생.

## 4. CommunityDragon 및 LoLChess — 기존 가정 검증

- https://raw.communitydragon.org/16.24/cdragon/tft/en_us.json
  - 두 실행 HTTP 200, 24,184,714 bytes, SHA-256 caed07e9b1602557b8bce09ed2c80a29d67a1d3fa83c676d85592a52b11c3a9e.
  - setData 전체 35개(1,3,7,13,14,15,16,17,18), number=19 또는 mutator Set19 표기 0개. 기존 탐색기의 Set18 표시와 일치. **해당 16.24 경로는 Set19 엔진 데이터로 사용 불가.** CommunityDragon의 모든 신규 별도 경로까지 부재라는 결론은 아님.
- https://lolchess.gg/champions/set19/ahri?hl=en-US
  - 두 실행 HTTP 202, 0 bytes, __NEXT_DATA__ 없음. 해당 방식의 자동 획득은 현 환경에서 실패; 정상 브라우저/공식 허용 데이터 제공 경로·운영자 문의 등 검토. 제한 우회 금지.
- TFT 공식 패치 19.2 노트는 2026-12-15 19:00 UTC 공개(https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-2/). TFT Ninja의 Ahri 상세 https://tft.ninja/sets/19/units/ahri 는 12월8일 업데이트로 표시하지만 source build는 19.1.0.6056524, 12월1일로 표시(검색 응답). 사이트 갱신일과 게임 데이터 버전을 구별. HexKey https://hexkey.app/ko/patches 및 TFT Ninja는 추가 비교 후보; 실제 19.2 필드/권리 미검증.

## 5. TFTKIT — 소스/실제 생성 결과 검증

https://github.com/nkhoit/tftkit/tree/9797d3b2a47047b6da900d13363794785dca3974
build_set19.py blob 05002b6748618fb822de8252f4efbe9b8e761bc5, 실제 코드 일부 조회.
- 26~63: 캐시 및 수집시각 기록, URL/키 기반 캐시. 같은 URL의 최신 응답 갱신 정책은 별도 검토 필요.
- 151~215: LoLChess 페이지의 __NEXT_DATA__ SSR query에서 championRefs/traitsRefs 식별, 공식 이름+가격으로 결합, 동명이인 tie-break, 1:1 대응 실패 시 명시적 오류.
- 369~458: Data Dragon 챔피언/특성 버전, 가격 검증, 양 보조 자료와 매칭. 공식 로스터가 주축, LoLChess/Blitz의 특성 불일치 기록.
- 459~538: 체력/공격력 성급별 배열, 공속/방어/MR/사거리, 스킬 설명·스킬 수치 텍스트·시작/최대 마나 파싱. 스킬 내부 이벤트 규칙 자동 추출 아님.
- 655~732: source audit, missing/disagreements, 수집시각, atomic replace 및 precomputed output.
- 직접 조회한 web/traits/sets/19/data.json blob 39016b0a46bac44807705d8c1e8be0013f219f11: gameBuild 16.23.1, builtAt 2026-12-01T23:20:18+00:00, 챔피언 94, 특성 50, LoLChess 94/94 및 Blitz 94/94 매칭, missingFields 빈 객체, 불일치 2건. 작성자 수집 결과에 대한 직접 데이터 메타 확인이며 독립적으로 그 매칭의 정확성까지 확인한 것은 아님. 해당 스냅샷을 최신값으로 쓰지 않는다.
- 결론: 소스별 계약/조인/누락/충돌 감사 방식은 적극 활용할 가치. 라이선스 미확인으로 코드/자료 복사 금지. 이름 조인 대신 공식 ID 및 검증된 alias를 우선. 현행 LoLChess 자동 접속 실패를 감안하여 대안 필요.

## 6. Fight Lab — 실행 파일과 원본 및 패치의 구별

https://github.com/vitalogism/tft-fight-lab/tree/6345e0b8dcdbd9da11128024f95e5d85ee284d0a
recursive tree 전체 688 entries 직접 조회, Rust .rs 및 Cargo.toml 없음. public/wasm/tft_fight_wasm_bg.wasm 2,750,329 bytes, JS bridge 및 공개 TS fallback 존재. Rust 소스는 이 커밋에서 확인되지 않음. 라이선스 미확인.
- wasmBridge.ts (5700cab716aef1334d764b06755d71454032b507): JSON schema init, simulate/optimize/validate, seed/trials/stage 검증.
- engineCore.ts (b8ed40f7fc8beb28731d108f3ddfd6524d58c017) 및 engine.worker.ts (979d137f5f33ff0d0418759e8d848e7d4519daa6): WASM 실패 시 fallback 전환과 상태 전달, Worker, 시뮬레이션/최적화/검증 계약 분리. types.ts (9fff015159b9d0594199ca498f4774136e49c413): unit/team/trace/time/seed/win-rate/optimizer 결과 계약.
- fallbackEngine.ts (bda699a6f4befd43702fbab5dba666b75431e150) 주석: 실제 스탯 일부를 읽지만 개별 챔피언 스킬 스크립트/증강/특성 메커니즘 생략하는 preview 근사. 우리 제품은 다른 정확도의 엔진으로 자동 전환할 경우 반드시 제한 표시/확정 순위 차단.
- public/data/set19_schema.json (3adce90e7d31ce99bf6ca87b5f48e77f786d1105): JSON 실제 조회/메타 집계. 94 champions, 50 traits, 159 items(완성 36 포함), 365 augments. 능력치, 스킬 계수 및 대상/상태 필드 등 상세 구조. **metadata.patch=pbe, source=2026-12-01T0941Z MetaTFT lookup**, set_number=19. README의 19.1c 표시와 이 JSON metadata가 다르므로 라이브 19.1c/19.2 데이터로 확정 금지. 외부 schema의 수치는 복제하지 않음. 소스가 서로 독립적이지 않을 수 있음.
- 연결된 공개 repo vitalogism/nashmax (5d5ed873f1672174bfcbed2bf57b5c25dac30543) README상 solver는 Fight Lab의 빌드 결과. 별도 독립 엔진 아님. vitalogism/setlist-tft (42865e6ffdf6b957457d0e867e411c098be4e0bb)는 19 PBE 학습 도구, 스킬 수치 누락 명시. 두 프로젝트를 독립 검증 근거로 중복 집계하지 않는다.
- noxelisdev/TFT_DDragon master 6ab7202087cae6838026b5c4e9ec4ec4826d6fd5 README 조회: 최신 listed patch 18.7. Set19 지원 증거 없음.

## 7. 개발 판단 및 다음 작업

| 영역 | 현재 상태 |
|---|---|
| 로컬 네트워크 제한 | Actions 대체 경로 실제 성공 |
| Data Dragon 공식 카탈로그 | HTTP/스키마/해시/두 CDN 버전 diff 실증. 한국어 챔피언 포함 |
| 세트19 전투 스탯/스킬/아이템 효과 | 부족; 로스터만으로 계산 엔진 개발 금지 |
| 기존 CDragon 16.24 경로 | 실제 payload에 19 없음, 제외 |
| LoLChess 접근 | 202 empty, 정상적 대안 필요 |
| tft_rl MIT | 실제 83개 합성 전투 테스트 2회 통과; 모듈 재사용 우선순위 높음 |
| Carson | 19.1c 공개 구현 연구, 라이선스 미확인, 정확도/버전 검증 필요 |
| Fight Lab | 공개 WASM/TS 계약, Rust 원본 미확인, 데이터 PBE 메타 불일치 |
| 우리 엔진 | 연구용 probe/합성 실험만, 아직 미구현 |

다음: (1) tft_rl의 독립 연구 harness로 고정 시간/더미/이벤트 피해 집계/조합 후보 반복 비용 측정 및 포팅 경계 (2) 현재 19.2 상세 스탯·스킬·아이템 효과에 대한 접근 허용 원천 확보, 실제 패치 변경 수치 대조 및 필드별 provenance (3) 외부 엔진/계산기 동일 모델 비교 (4) 연구 결과로 재사용 ADR. 데이터 버전과 계산 의미를 확정하기 전 제품 코드를 만들지 않는다. G0/G1은 공식 카탈로그 접근 범위 일부 증거만 확보; G0~G6 제품 전체 미통과.
