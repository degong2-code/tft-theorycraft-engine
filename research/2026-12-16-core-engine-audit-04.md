# 핵심 엔진 감사 04 — 패치 최신성의 필드별 검증 및 신규 데이터 출처

2026-12-16 KST. 목적: Set19.2 상세 전투 데이터 병목 해소. 공식 노트 공개와 데이터/게임의 실제 반영을 분리한다. 이번에는 최신 전체 데이터 확보 대신 과거 상세 스냅샷의 범위·버전 검증과 패치별 수치 감시를 실증했다.

## 1. 직접 조사한 Carson 빌드 4개

https://github.com/carsonhu/tftsimulator/tree/f04d3276e695eebd4fe7f57f826f0dc1402fb978
set19 HEAD 재조회: 동일 SHA, 2026-12-10 UTC. builds/index.json 및 실제 JSON 4개 모두 파싱. 데이터는 공개 원본을 읽기 전용으로 조사했으며 본 저장소에 복제하지 않았다.

| 빌드 (rls-19.1.0.*.Set19.Shipping.live) | Blob SHA | read_problems |
|---|---|---:|
| 6064718 | f094e01471e45f1aad5dba546e7515cc14386aec | 177 |
| 6072346 | 93e5b97ba2f5c4211b90eab4340c60d7a43c1558 | 177 |
| 6086653 | d7c7ea2e95e6750c43c9f8ba4fb6a491700c6a80 | 16 |
| 6110175 | 013c3d134eb6b6c71a90958c893c56211c4ba634 | 16 |

| 엔티티 | 메타 count | 실제 export key count (4개 동일) |
|---|---:|---:|
| champions | 144 | 88 |
| traits | 50 | 45 |
| items | 172 | 91 |
| augments | 357 | 31 |
| roles | — | 29 |
| globals | — | 11 |

최신 파일의 in_shop=true는 79. 메타 count와 export 범위 차이는 원천/필터/분류 차이일 수 있으며 곧바로 누락된 실제 플레이 가능 유닛 수로 환산 불가. 기존 공식 Data Dragon의 94/50/170/346도 같은 범주로 간주하면 안 된다. 최신 JSON에는 champion.stats, hp/ad 성급 배열, ability.rows/calcs, timing, trait rows/tiers, item effects 및 script_effects 등 상세 데이터 구조 존재. 공격 방출/애니메이션/투사체 타이밍까지 연구 가치는 높으나 라이선스 및 실제 라이브 일치 미확인.

연속 스냅샷 top-level key별 JSON 레코드 비교(추가/삭제 모두 0, 값 변경 레코드 수):

| 빌드 이동 | champions | traits | items | roles | augments | globals |
|---|---:|---:|---:|---:|---:|---:|
| 6064718→6072346 | 12 | 4 | 0 | 0 | 0 | 0 |
| 6072346→6086653 | 1 | 0 | 0 | 0 | 0 | 0 |
| 6086653→6110175 | 14 | 10 | 3 | 0 | 0 | 0 |

JSON.stringify 비교이므로 키 순서/텍스트 변경도 포함 가능. 패치 변경 효과 수가 아니다. read_problems 177→16은 추출기 보고 수치이며 실제 게임 오류 수나 해소된 고유 엔티티 수가 아니다.

## 2. 공식 19.2 패치 앵커 검증

Riot: https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-2/
KR: https://teamfighttactics.leagueoflegends.com/ko-kr/news/game-updates/teamfight-tactics-patch-19-2/
검색 색인에서 공개 시각 2026-12-15 19:00 UTC 및 아래 변경사항을 확인. 직접 전체 본문 open은 실패. 교차 자료 https://tftanalytics.com/en/patch-notes/teamfight-tactics-patch-19-2 및 https://mobalytics.gg/tft/guides/patch-notes-rundown ; 같은 Riot 노트에 의존하는 자료로 독립 실측이 아님. 한국 라이브 빌드 미확인.

| 챔피언 | 필드 | 4개 역사적 스냅샷의 실제 값 | 19.2 공개 변경 목표 | 단위 |
|---|---|---|---|---|
| Ziggs | ability.rows.AADamageAP | 37/56/84 | 33/50/75 | 100 AP 기준 피해, 1/2/3성 |
| Ashe | ability.rows.OnHitEffectivenessPerFlurryArrow | 0.60 | 0.45 | 화살별 비율 |
| Graves | ability.rows.OnHitEffectivenessPerBullet | 0.60 | 0.40 | 탄환별 비율 |
| Aphelios | ad[0] | 60 | 65 | 1성 기본 AD |

Ashe/Graves의 이전 배열은 3개 성급에서 동일함을 확인 후 scalar로 기록. 신규 데이터 값은 노트에 제시된 변경 의도이며 실제 서버 읽기값이 아님. 전체 패치 4개 필드로 대체할 수 없다. Kayle duration 이전 4초도 확인했으나 새 지속시간은 추가 원문 확인 후 앵커 추가. Lulu 상호작용과 Kayle 타이밍 버그 수정은 값 변경 외 로직 검증 과제(R07/R11). 이전 on-hit 효과가 감소해도 버그 수정으로 특정 조합이 강화될 수 있다. 모든 효과에 단일 배율 적용 금지.

자체 코드:
- research/experiments/patch_anchor_audit.py (최종 blob b30b2ae9b3fd50b5059244229f94669c72dd7480).
- research/experiments/patch_anchor_observations.json: 실제 조회 4개 파일에서 추출한 4개 사실값 및 각 출처/commit/blob, mode는 연구 가정. 원본 데이터 전체/코드/텍스트/이미지 없음.
- .github/workflows/patch-anchor-audit.yml: read-only permissions, 별도 작은 CI.
- [실제 실행](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49698730823), workflow commit 97a45ba0d4dd0e370e5443358fd7c7e163a16722, job 153090439357. completed/success, 로그 조회.

5개 unit test PASS: 이전값, 목표값 전체가 맞아도 출시 차단, 누락/충돌/단위/boolean, 잘못된 배열/문자열/NaN, 세트 및 모드 차이. 실제 역사적 관측 4개 x 4필드 모두 MATCHES_PREVIOUS_FIELD(16/16), MATCHES_TARGET_FIELD 0/16. 실제 라이브 19.2 수치 검증은 0건. Python의 audit 함수는 임의 정규화 관측 비교 가능하나 CLI는 현재 역사적 회귀 전용. 4개 앵커만 일치해도 전체 최신성/출시 보증하지 않음. mode/build 입력 메타만으로 독립 검증하지 않는다. 다음은 실제 최신 스냅샷 또는 수동 검증값과 동일 검사 연결, 필드별 provenance 확장.

## 3. 새 외부 프로젝트와 접근 가능성

GitHub 검색 4개 질의: "19.2" + set19, TFTSet19, Prismatic Tour 및 lookup + 최근 수정. 직접 조회한 핵심 신규 프로젝트:
https://github.com/CaoNhatLinh/tft-prismatic-guide/tree/9d008493889941f871c2144fc655f8dc7e360fba (2026-12-16 02:00:32 UTC).

- 베트남어 Prismatic Playbook. README, AGENTS.md, 실제 dist/patch-data.js(abbeb335d073d62dd6a6eb98d7fecf7faa3e516d), champion-data.js(0aa59ac07df61dc6cd9dfbc490665b5c3564bf19), datatft-tips-data.js(16529bbe59c228016dd0d2b9b187046effa380ff), tools/refresh_datatft_snapshot.py(5c8995afb3fad8bbdbb47d0965221fb73e22ff10) 조회.
- 패치 노트는 19.2 published, 실제 조합/추정 데이터는 19.1c로 구분. 일부 19.2 변경을 구조화하여 표시. 12월16일 업데이트라고 전체 데이터를 19.2로 부르지 않는 좋은 사례.
- champion-data.js는 Tactics.tools 19.1 원천 + Riot 19.1b/c 보정, asOf=12월9일. 1성 기본 스탯 및 스킬 설명, 누락 HP null 정책. 직접 복사하지 않으며 자동 포팅/수치 정확도/권리 미검증.
- DataTFT의 45개 팁(12월14일까지)과 수정/상호작용/플랫폼 구분을 자체 정리. 원문 출처 https://www.datatft.com/tip?lang=vn&season=19&platform=1 . 피해 상호작용·버그 검증 가설 발굴용. DataTFT의 simulator https://www.datatft.com/simulator 도 존재(검색 응답에 Set19 옵션). 직접 open은 읽을 수 없는 응답. 원본 팁/엔진/테스트 감사 미완료.
- 사용자 정의 repo skill 및 AGENTS.md의 업데이트 방식은 출처/패치/날짜/Live-PBE 구분 및 관련 UI 검사. 연구·갱신 절차 참고, 외부 지시문을 우리 실행 지시로 취급하지 않는다.

### 신규 출처 우선순위

| 출처 | 가치 및 확인 수준 | 한계 |
|---|---|---|
| Tactics.tools https://beta.tft.tools/info/units, /info/items, /info/traits | 검색 색인에 상세 스탯/스킬/아이템/특성 수치 | 직접 open 실패, 일부 Ziggs 스킬은 구버전 값, 공개 재배포 권리 미확인 |
| HexKey https://hexkey.app/database | 검색 결과 19.2 표시 및 94 champions/150 items/358 augments/50 traits 주장 | 실제 필드/빌드 및 원천 미검증, 최신 배지만으로 채택 금지 |
| TFT Ninja https://tft.ninja/sets/19/units/aphelios 및 /ziggs | 색인에 build 19.1.0.6056524, 과거 값 명시 | 사이트 갱신일과 원천 빌드가 다름, 최신 아님 |
| DataTFT | 최신 상호작용/버그·시뮬레이터 연구 후보 | 직접 실행/자료 확인 실패 |
| MetaTFT https://www.metatft.com/new-set | 공개 정보 페이지에 수치 검색 응답, 메인 페이지 검색상 19.1c | 직접 본문은 과거 캐시. lookup 접근/이용 허가 미확정 |
| TFT Flex https://tftflex.com/en/info/set-19/champions | 챔피언 스탯/능력 후보 | 필드/버전/권리 미검증 |
| NoxuTFT https://noxutft.com/tft-champions | 94 유닛 정보 검색 결과 | 직접 열기 실패. 관련 앱/API는 대상 아님 |

Tactics.tools terms https://tactics.tools/terms 에 일반 이용약관과 연락 경로 존재, 본 조사에서 bulk data 재사용 허가 확인되지 않음. MetaTFT privacy https://www.metatft.com/privacy 는 개인정보 정책이지 데이터 API 재배포 라이선스가 아니다. 공급처 운영자에 정식 데이터 제공·사용 권한을 문의하는 경로 검토. 자동 대량 조회/접근제한 우회 없음. 누구에게도 아직 연락하지 않았다. Riot KR 공식 일정 https://support.riotgames.com/ko-kr/tft/events/patch-schedule-teamfight-tactics/ 는 PT 12월15일 예정일, 실제 KR 실행 빌드를 증명하지 않는다.

## 4. 다음 결정

- 상세 스냅샷이 존재한다는 것과 최신/완전/허용/정확하다는 것을 별도로 판단. 현재 확보한 네 필드는 공개 19.2 노트 기반의 검증 앵커, 제품용 전체 데이터 아님.
- 19.2 표기와 별개로 build 및 필드 비교 → 과거 핫픽스 계보 → 실제 수치/효과 범위 → 사용 권리 확인. 전체 소스가 막혀도 대표 챔피언(예: Ziggs와 일반 공격형) 소수의 필요한 필드만 공식/허용 출처에서 독립적으로 확보하여 제한 연구 모델을 개발 가능. 부족한 필드를 임의 채우거나 전체 세트 지원이라 주장하지 않음.
- 사용자 제공 정상 브라우저 저장 자료 또는 허용된 정적 데이터 경로를 대체 경로로 유지. 기존 Carson/Prismatic Playbook/MetaTFT 결과는 출처/규칙 가설 연구로 활용, 허가 없는 전체 복제 금지.
- 현행 상세 데이터와 게임 검증 미완료, G0~G6 제품 미통과. 엔진 채택 ADR 미확정. 이번 작업의 실증은 필드별 과거 버전 검출과 보수적 검증 규격이다.
