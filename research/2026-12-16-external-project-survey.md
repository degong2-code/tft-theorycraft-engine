# 외부 프로젝트 심층 탐색 — 2026-12-16 KST

사용자 지시: 기존 성과를 충분히 발굴·감사한 뒤 개발한다. 이 기록은 1차 확장 조사이며 모든 프로젝트의 코드/실행 감사 완료가 아니다.

## 탐색 경로

- 일반 웹 검색(복수 검색 엔진), GitHub 검색 API(6개 질의), GitHub Topics(teamfight-tactics, teamfighttactics, tft, damage-calculator), 공개 웹앱 문서, Reddit r/CompetitiveTFT 개발자 글/피드백, 한국어·영어·중국어 질의.
- 키워드: TFT DPS calculator, combat simulator, item optimizer, Set 19/18/17, theorycraft, AI agent, GitHub, 云顶之弈 伤害计算器 模拟器 装备, 롤토체스 딜 계산기 3신기.
- GitHub 검색 API에서 별도로 발견된 후보: vitalogism/tft-fight-lab, hihihellohihi/TFT_DPS_Calculator, davidvidovic-web/tft-combater, juliantyl/tft-simulator, MahanTFT/tft-set17-simulator, kiselevart/tftsim, Bilibotter/teamfight, bradcantgame/tft-overtime-regression. 후속 분류 필요(관련성 미확정). hihihellohihi README 조회 404, kiselevart 최신 커밋 반환 없음.
- Reddit의 100개 이상 도구 목록(https://www.reddit.com/r/CompetitiveTFT/comments/1x1vb5m/mega_list_of_tft_websites_and_tools_over_100/)은 후속 링크 확장용. 스프레드시트 전체는 아직 읽지 않았다.
- 공개 코드/문서의 실제 검토와 검색 결과만 확인한 후보를 구분한다. 검색 누락 가능성, 사이트 캐시/버전 불일치 존재. 전체 웹을 조사했다고 주장하지 않는다.

## 최우선 발견: 현재 세트 엔진

### A. Carson Hu — TFT Simulator
https://github.com/carsonhu/tftsimulator/tree/set19 / https://tftsimulator.app/

기본 브랜치 조회 최신 커밋 18aa9accd74b8105535b9aa23fd670f74941ed29 (2026-12-02 UTC). README가 세트 19 사이트 이전을 명시하므로 기본 브랜치만 보고 구버전으로 분류하면 안 된다. set19 브랜치 README는 비공개 원본에서 생성되는 배포 파일이라고 설명한다. branch HEAD 미확정, 아래 실제 읽은 파일 blob SHA 기록.

| 파일 | blob | 직접 확인한 사항 |
|---|---|---|
| README.md | b6e4af5f58c0024b40958024d815229a0f6c0422 | 생성 배포본, private source |
| worker.js | 53783b89b66779c11e8f105c08236e6e58bf92a1 | Pyodide 0.27.6, Python stdlib 엔진, Worker JSON RPC, 빌드별 스냅샷 |
| app.js | 6a7a9480118d21aea6b849e85a3a42e77187f82d | UI와 엔진 분리 |
| sim_core.py | 7bed497174237093d189eb3be169a2f0ce7490fa | 한 유닛/다수 더미 복제, 추가 아이템/버프 개별 실험, 기본 30Hz |
| timing.py | 080a9dd2b887cb9adeaa6f87d1d95c4dfb7a97e6 | 공격 방출, 애니메이션 길이, 투사체 시간, 공속 스케일, 시전/마나 잠금의 데이터 기반 구성 및 출처 |
| single_hit.py | a7e41f53435327afd10d34320ad306636df9bf34 | 단일 타격 실험과 스택/디버프 가정 |
| sim_entry.py | 3fbbe2f555571b51d9b88adb6f87eb60a3771bcc | 구간별 DPS(10~20/20~30초), 시전 보고, 팀 레벨 영향 탐색, 아이템 분류 |
| builds/index.json | c0dfe1510acb52d280a202af68b931990696c54e | 19.1~19.1c 4개 라이브 빌드 인덱스 |

인덱스의 최신 표기는 19.1c / rls-19.1.0.6110175.Set19.Shipping.live / 2026-12-08T18:07:18(시간대 미표기). 19.2 데이터 존재를 증명하지 않는다. 공개 빌드 인덱스 자체는 유력한 버전 연구 근거이며 한국 라이브와 동등성 미검증.

중요한 결론: 이전에 연구 필요로 분류한 공격 방출·시전/마나 잠금·투사체·공속 적용 등 상당수의 **구체적인 구현 선례**가 있다. 단, 내부 빌드에서의 파생 방법, 정확성, 추출/재배포 권리 미검증. 읽은 30Hz와 hex 215 등은 이 시뮬레이터의 설정이지 Riot 실제 틱 증명이 아니다. 전체 3조합 전수 탐색 확인 안 됨. LICENSE 조회 404; 재사용 권리 미확정, 비공개 원본 접근이나 복제 시도 금지. 우선 비교·설계·검증 가설 연구. 공개된 코드라도 허가 없는 복제 금지.

### B. TFT Set 19 Fight Lab
https://github.com/vitalogism/tft-fight-lab
6345e0b8dcdbd9da11128024f95e5d85ee284d0a (2026-12-11 UTC). README와 package.json 직접 읽음. 19.1c, Rust WASM 전투 엔진을 사용한다고 설명. 96회 대칭 실험, 틱 리플레이, 배치/아이템 이전 등 반사실적 탐색, 35개 프로 VOD 사례 주장. React/TypeScript/Vite 확인. package.json private=true, LICENSE 404; Rust 원본·데이터 provenance·정확도·실행 미확인. 현재 세트 전투 엔진/브라우저 성능/검증 사례 연구 우선순위 높음. README의 exact 표현은 실제 게임과 정확히 같다는 독립 증거가 아니다.

## 유력한 범용 엔진 및 연구 자산

### C. calebyhan/tft_rl
https://github.com/calebyhan/tft_rl/tree/bf0ddd3bd54bac6c88439fdde0b13aa8ca189ca5
최신 조회 커밋 2026-11-27 UTC. LICENSE 직접 확인 MIT(Caleb Han). README, docs/01_game_mechanics_reference.md, 02_data_schema_and_sourcing.md, 03_engine_and_rl_architecture.md 일부, engine/combat.py 앞부분(blob 109ba9b78b97e73fe7cbb8d307aee69e32e10925), scripts/fetch_cdragon.py 앞부분(blob f66c2f811a49672fd26154e899d97b9c26d94261) 직접 조회.

- 세트17 완성 주장, 세트18 이전 진행. 19 지원 확인 안 됨. 이전 세트 측정값을 다음 세트에 적용하지 않는 정책.
- seed를 소유하는 난수 엔진, 고정 틱/안정적 처리 순서, 타겟·이동·발사·피해·마나·시전·사망 이벤트 로그, 효과 레지스트리 및 공통 피해 처리 개념.
- CDragon 원시 데이터에서 세트/모드/실제 상점 유닛 분리, 별도 teamplanner 데이터로 소환물 제거, 성급 파생값, 효과 파라미터와 스탯 보너스 분리, 버전 기록, 순수 정규화 함수, 엄격 스키마 검증.
- README에는 아이템별 mutation check, 테스트 입력 동결·검증 인증, 미해결 근거 관리 및 자체 실측 한계가 상세히 기록. 이전 공개 설명상 실제 최종 전투 승자 적중률 58.5%로 보고(자체 측정; 독립 재현 전).
- 규칙 문서 내 과거 타겟팅 해석을 구현 검토 후 정정한 이력. 문서 자체도 참값 아님. 과거 문서의 unknown effect no-op 방식은 우리 최적화 모드에는 부적합(경고/차단 필요).
- 재사용 후보 최우선: MIT 범위 내 실제 코드·테스트·정규화 방법을 모듈별로 검토. Python 스택 또는 TypeScript 독자 구현 결정은 비교 벤치마크 후. 의존성과 게임 자산 별도 권리. 직접 실행/테스트는 아직 안 함.

### D. nkhoit/tftkit — 데이터 전환의 핵심 근거
https://github.com/nkhoit/tftkit/tree/9797d3b2a47047b6da900d13363794785dca3974
2026-12-02 UTC. README 전체 및 sets/set19.py(blob fcedf9d14a9a9cca84d01337243662fcaa19c3dd) 직접 확인. 실제 세트19용 builder 설정 존재.
- Data Dragon 16.23.1을 당시 공식 이름·비용·아이콘·로스터 소스로 사용.
- LoLChess로 능력치·마나·역할·스킬 설명·특성 단계 보완, Blitz로 교차 확인. README상 새 팀 플래너 ID 부재.
- 코드에 명시된 후보 경로: https://ddragon.leagueoflegends.com/cdn/{version}/data/en_US/tft-champion.json 및 tft-trait.json; https://lolchess.gg/champions/set19/ahri?hl=en-US ; https://utils.iesdev.com/static/json/tftTest/set19/en_us/units 및 /traits.
- 이전 세트18 CDragon 수집 경로와 세트19 adapter를 분리. 로스터 join 검증, patch-note diff 검사. 특성 카운트가 유닛 수가 아니라 성급 합인 경우를 별도 처리하는 예시.
- 라이선스 파일 조회 404. 출처에 대한 직접 접근/약관 및 19.2 업데이트 여부 미검증. 타 프로젝트 데이터 복사 금지. 이 경로는 데이터 수집기 설계에 매우 유용하지만 실제 응답 확보가 다음 단계.

### E. hugolacaci/tft-lab
https://github.com/hugolacaci/tft-lab/tree/8705731277f8ed241bbf091edff296b80fd17dbd
2026-12-15 UTC. README 직접 확인: 정적 학습 사이트, 보드/다중 전투 Monte Carlo, 피해/생존/회복/전투 길이, 게임 데이터 동기화 및 연습 도구. 스킬 수치를 비용·성급·설명 기반으로 근사한다고 명시. 특성/증강도 일반화된 근사. LICENSE 404. 제품 확장/UX 및 근사 모델 비교용; 정밀 DPS 기준으로 사용 불가. 실제 lib/sim 미감사.

## 추가 후보 목록 (검색 문서/README 수준)

| 후보 | 링크 | 활용 영역 및 한계 |
|---|---|---|
| TFTraits | https://tftraits.com/ | Set19 DPS/최적 3아이템/탱킹/순위/타겟팅/배치. 직접 DPS URL 접근 실패; 실제 계산/전수 범위 미검증. 제품 벤치마크 최우선 |
| TFTClimb | https://www.tftclimb.com/en/tools/tft-dps-calculator | 4개 조합 비교와 전투 시뮬레이션; 스킬 수치 누락 시 추정 공개. 직접 페이지 접근 실패 |
| TFT AlphaSim | https://tftalphasim.com/en | 팀 전투·유물·특성·리롤·파워 분석. 검색은 세트19, 직접 본문은 세트17 캐시. 버전 검증 필요 |
| Tactician's Calculator | https://www.tacticianscalculator.com/ | 유닛 DPS와 아이템별 차이, Reddit 출시 글. 현행 버전 불명 |
| TFT Combat Simulator (Ori) | https://www.reddit.com/r/CompetitiveTFT/comments/1bmq52l/ | 세트11 Google Sheets/Apps Script, 30초 로그·초/후반 가중 DPS. 공개 글 직접 읽음, 실제 시트 및 라이선스 미확인 |
| konSempai optimal simulator | https://www.reddit.com/r/CompetitiveTFT/comments/1jyafaj/ | 최대6 대상/재료 제약/그래프 구상. 출시·현재 지원 미확인 |
| shuhang-f/TFT_Damage_Lab | https://github.com/shuhang-f/TFT_Damage_Lab | Set17, MIT 표시, TS 단일 스킬 피해/수식/테스트. 반복 시전·proc·실행·타겟팅 제외 |
| SuriZhang/tft-dps-simulator | https://github.com/SuriZhang/tft-dps-simulator | Go ECS, README 직접 읽음(2025-06-08, bb91cc5b62561cf24d9f3424527337b775d6c331). 코드/실행 미검증 |
| tacticians-academy/teamfight-simulator | https://github.com/tacticians-academy/teamfight-simulator | 이전 연구 기록. Set6.5 중심, 2024년 최신 조회 커밋; 구조/과거 규칙 선례 |
| Chencc7002/simulator | https://github.com/Chencc7002/simulator | 중국어 Set17 25초 시계열, 로그, 아이템 비교 MVP; 자체 README 예시 데이터 명시 |
| iknalos/TFT-Analysis | https://github.com/iknalos/TFT-Analysis | role/스탯 기반 아이템 점수; AD/AP 필터로 후보 제거, 실제 전수 DPS 아님 |
| MielPopsssssss/TFT_GOAT | https://github.com/MielPopsssssss/TFT_GOAT | RL+신경망 전투 근사+틱 모델; Set17, 데이터/효과 구조 참고 |
| silverlight6/TFTMuZeroAgent | https://github.com/silverlight6/TFTMuZeroAgent | Set4 RL, item assignment 환경 |
| utilForever/AlphaTFT | https://github.com/utilForever/AlphaTFT | C++ RL 시뮬레이터 |
| Avadaa/Teamfight-Tactics-simulator | https://github.com/Avadaa/Teamfight-Tactics-simulator | 10.24b, 패치 유지보수 부담 및 미검증 |
| TikaWorld/TFT-simulator | https://github.com/TikaWorld/TFT-simulator | SimPy 이산 이벤트 방식 후보 |
| gregario/tft-oracle | https://github.com/gregario/tft-oracle | AI 데이터 MCP/현행 세트 질의, CDragon 기반; 19 대응 미확인 |
| ZhongliangGuo/TFT-Copilot | https://github.com/ZhongliangGuo/TFT-Copilot | AI 개발/세트18 데이터팩·패치 갱신 스킬·정규화. 데이터 레이어만 연구, 실시간 조언 기능은 범위 밖 |
| basta/tft-clique | https://github.com/basta/tft-clique | Set18 adapter·DOM 없는 엔진·테스트·갱신 방법 |
| DwainYu/tft-log | https://github.com/DwainYu/tft-log | Set18 스냅샷 생성·SHA-256 manifest |
| noxelisdev/TFT_DDragon | https://github.com/noxelisdev/TFT_DDragon | 공식 자산 과거 기록; 라이선스/19 데이터 확인 필요 |
| Jack0Chan/TFT_Spider | https://github.com/Jack0Chan/TFT_Spider | 중국 Tencent 출처 데이터 정규화; 지역 및 패치 차이 주의 |
| gaki2/tft-utils | https://github.com/gaki2/tft-utils | 한국어 보드/아이콘 UI 라이브러리, 세트10 |
| ThiTobal/tft-smeech-unlocker | https://github.com/ThiTobal/tft-smeech-unlocker | 세트19 MetaTFT lookup 스냅샷 후보; 실제 제공/권리 확인 필요 |
| tacticians-academy/academy-library | https://github.com/tacticians-academy/academy-library | 과거 CDragon 파서/TypeScript 데이터 |
| justsamyyyy/predictft-model | https://github.com/justsamyyyy/predictft-model | Set18 학습형 전투 예측 후보; DPS 인과 모델 대체 불가 |

개발자 커뮤니티 피드백에서 반복되는 문제: 생존·흡혈·CC·아이템 재료 경제, 대상의 체력·배치·스킬 타겟, 증강과 특성, 초반 피해와 장기 누적의 가치. '최대 DPS'와 '실전 BIS' 구분을 유지하고 대상 프리셋·시간별 결과·조건부/제한 최적화를 우선 검토한다.

## 후속 연구 게이트 (개발 시작 전)

1. Carson set19 공개 배포본의 정확한 브랜치 SHA/라이선스/빌드 provenance, 효과 모듈, 공격/시전 스케줄러, 데이터와 규칙 경계, 탐색 범위 검사. 불명확 권리는 재사용 차단.
2. tft_rl MIT 코어 및 테스트 깊이 감사: config, stats, effects, attack_sessions, items/abilities, mutation checks, provenance. 실제 실행 환경에서 독립 테스트 가능한 범위 확인.
3. Fight Lab의 Rust 소스 공개 범위, WASM 입출력, 데이터 검증 및 VOD 검증 방법 확인.
4. tftkit Set19 builder 및 독립 출처들의 실제 응답/버전/권리 확인. 과거 CDragon 가정 폐기 여부 조사. 입력 데이터로서 승인된 것만 사용.
5. TFTraits/Carson/TFTClimb/AlphaSim 등 공개 사이트의 동일 조건 비교(버전·대상·시간·아이템·특성 일치). JS 상호작용 필요 시 허용 브라우저 접근. 결과 차이의 원인 파악, 출처 간 동일 데이터 계보 확인.
6. 나머지 검색 후보 분류, GitHub fork/issue/코드 검색 및 비영어/커뮤니티 링크 확장. 미확인 후보는 후보로 유지. 무관한 TFT 디스플레이·통계·리롤 앱은 제외.
7. 재사용/독자 구현 ADR: 데이터·규칙·엔진·테스트·UI 별 후보, 라이선스, 정확도, 현행 패치, 유지보수, 실행·성능·전수 탐색 가능성. 한 프로젝트 전체를 고를 필요 없음.

연구 완료는 검색 목록의 길이가 아니라 핵심 선택을 근거로 할 수 있는 상태로 정의. Phase 1 집중 기간 중 별도 근거 없이 엔진 스택/아키텍처 확정 및 게임 로직 구현 금지. 데이터 확보/규칙 검증은 연구와 병행 가능. 이번 작업은 기존 프로젝트의 구체적인 현행 세트 구현을 발견하고 소스 일부를 읽었으며, 실제 실행·성능 측정·게임 일치 검증·19.2 원본 확보는 미완료.
