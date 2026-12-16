# 직스 최초 수직 슬라이스 — 필드별 증거 및 검증 계획

2026-12-16 KST. 표의 값은 출시용 데이터가 아니라 연구 관측값. 한국 라이브 19.2 빌드와 실제 동작을 확인하지 못했다. 범위는 일반 TFT, 1~3성, 한 공격자/고정 더미, 특성·증강·아군 버프 없는 명시적 가상 시나리오. 4성 및 광역/다중 대상은 별도. 이 범위로 전체 세트 지원 또는 실제 최적 3신기 주장 금지.

## 원천

- C1: Carson pinned https://github.com/carsonhu/tftsimulator/blob/f04d3276e695eebd4fe7f57f826f0dc1402fb978/builds/rls-19.1.0.6110175.Set19.Shipping.live.json ; blob 013c3d134eb6b6c71a90958c893c56211c4ba634. 19.1c, 직접 조회/파싱. 권리 미확인, 원본 미복제.
- R1: https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-2/ ; published 2026-12-15 19 UTC, 검색 색인 확인/직접 전체 본문 접근 실패. LoLChess 공개 패치 색인 https://lolchess.gg/guide/patch-notes/7?hl=en 및 https://tftanalytics.com/en/patch-notes/teamfight-tactics-patch-19-2 에서 직스 변경값 교차 확인. 공통 Riot 원천, 독립 관측 아님.
- N1: https://tft.ninja/sets/19/units/ziggs ; 검색 색인 19.1.0.6056524 (Dec 1), Dec 8 갱신.
- F1: https://tftflow.com/champions/set19/ziggs ; 검색 색인 19.1c, experimental timing.
- A1: https://tftanalytics.com/en/champions/ziggs ; 검색 색인 19.1 Dec 6.
- D1: https://tftcodex.com/champions/ziggs.html ; 검색 색인 활성 스킬 수치, 원천 버전 미확인.
- H1: https://hexkey.app/database ; 검색 색인 19.2 표시. 개별 직스 페이지는 별도 이전 크롤링 시점, 실제 19.2 원시 필드 미확인.
- U1: https://developer.riotgames.com/docs/tft ; 검색 색인 Unreal pipeline 개편, 직접 open은 구문서 캐시. 현행 data 접근 제약 및 등록/게임 중 동적 추천 제한을 고려. 제품 정책 승인 미완료.

- T1: https://tft.tools/info/units/da_ziggs19 ; 12월16일 검색 색인에서 MagicMarksman 10 mana/attack, 1/2/3성 AD 표시 10/15/23, 이전 passive 37/56/84 확인. 직접 open 실패. AD 23은 C1의 22.5 표시 반올림 가능성, 실제 변경이라고 단정하지 않음.
- T2: https://tftraits.com/champions/ziggs 및 https://www.tftraits.com/roles ; 12월16일 검색 색인에서 10 mana/attack, 0/50, 0.80s lock, 첫 cast 6.71s, 0.57s hit delay 및 overflow 유지라는 사이트 모델 확인. passive가 이전값이므로 현재 19.2 검증 자료 아님. C1/다른 사이트와 독립 실측 여부 미확정.
- R2: https://teamfighttactics.leagueoflegends.com/en-au/news/game-updates/roles-revamped-and-item-changes/ ; 과거 역할 개편 공식 안내. 현행 규칙의 독립 확인과 구분.
- C1 roles.MagicMarksman 실제 JSON: GE_Role_Marksman_Stats, ManaPerAttack AddBase 10, channel 1, ManaMax lower bound 10. 역할 레코드의 내용 확인이며 실제 엔진 적용/공격 시점은 별도.
- T2 첫 cast 6.71s는 모델 가설로 저장. 0.80s 고정 cast window를 표시하는 T2와 공속 의존을 설명한 F1 및 C1의 reads_attack_speed=true가 충돌할 수 있음. source time definition과 거리/틱을 일치시킨 후 비교.

## 필드 증거표

| 필드 / 단위 | 관측 또는 변경 목표 | 원천 | 상태 |
|---|---|---|---|
| 챔피언 ID | DA_Ziggs19 | C1 | 역사적 ID, 공식 카탈로그 매핑 미완 |
| HP 1/2/3성 | 500/900/1620 | C1; N1 1성 500 | 역사적 |
| AD 1/2/3성 | 10/15/22.5 | C1; N1 1성 10 | 역사적 |
| AS 공격/초 | 0.7 | C1/N1/A1 | 역사적 |
| Armor/MR | 25/25 | C1/N1 | 역사적 |
| range hex | 4 | C1 | 역사적 |
| Mana start/max | max 50, start 0 (A1) | C1/A1 | 역사적, C1 start 필드 미존재를 0으로 추론하지 않음 |
| role | MagicMarksman | C1/N1 | 역사적; 정확한 자원 규칙 UNKNOWN |
| traits | Hyperpop, Arcanist, Swiftstriker | C1 | 역사적; 비활성 가상 모델에 한정 |
| passive bonus magic at 100 AP | 37/56/84 -> 33/50/75 | C1/R1 | 공개 변경 목표, live 미검증 |
| active primary magic at 100 AP | 155/235/355 | C1/A1/D1 | 역사적/버전 미확인 |
| active adjacent magic at 100 AP | 70/105/160 | C1/A1/D1 | 역사적/버전 미확인, 초기 제외 |
| attack launch / animation seconds | 0.4 / 1.001 | C1 | 역사적 메타, 공속 적용/발사 경계 미검증 |
| projectile speed | 1500 in source units | C1 | 역사적, 거리 환산/실제 hit 미검증 |
| cast base duration | 0.8s | C1/F1 | 역사적; F1 0.8→0.4 AS 의존 보고 |
| mana lock duration | 0.8 C1 / 0.78 F1 | C1/F1 | CONFLICT 또는 측정 정의 차이, 자동 평균 금지 |
| cast lockout | 0.8333s | C1 | 역사적, 실제 상태 전이 미검증 |
| role mana gain per attack | 10 | C1 roles.MagicMarksman (direct), T1/T2 (search excerpts) | 역사적 명시 근거 확보, 19.2 및 지급 시점 검증 필요 |
| role passive mana regen | 명시적 기본 regen 없음(역할 설명 범위) | C1/T2 | 실제 전역/시작/기타 공급원 미확정 |
| base AP / crit / mitigation / caps | UNKNOWN in verified 19.2 scope | — | blocker |
| passive damage crit eligibility / on-hit coefficient | UNKNOWN | — | blocker |
| cast hit timing / projectile travel | UNKNOWN in target mode | — | blocker |
| full item catalog and legality | UNKNOWN | — | blocker |

위 자료는 서로 같은 게임 파일 계보일 수 있음. 일치 건수를 독립 관측 수로 세지 않는다. 구버전의 스탯에 패치 변경 목표만 덮어쓴 값을 19.2 확인값이라고 표시하지 않는다.

## 추가 타이밍 근거 — 원시 애니메이션과 시뮬레이터 시각의 구별

2026-12-16 추가 조회: C1 champion.chronos 실제 JSON에서 기본 공격 LaunchAttackVariant 0.4s, Unlock 0.7s, 애니메이션 길이 1.001s; cast chrono Unlock 0.779s, MainBomb spawn 0.3183s, projectile speed 1900 (source units) 확인. 같은 C1의 timing 집계는 mana lock 0.8s, cast lockout 0.8333s. 0.779와 0.8의 차이는 30Hz 정수화(ceil(0.779*30)/30=0.8)로 설명 가능한 가설이다. 실제 게임 측정값이나 확정 원인이 아님. 스킬 발사 시각, 착탄 시각, 행동 재개, 마나 잠금 해제를 별도 필드로 관리한다.

Carson pinned set19champs.py Ziggs class 209행부터: cast speed clamp (1,2), bomb spawn을 공속에 따른 cast rate로 조정, flight를 대상 거리 및 projectile metadata로 별도 계산. champion.py 279~333에서 cast/action lock 및 mana lock 분리와 공격 취소 정책 확인. 외부 코드/구현 자체를 복사하지 않음. 실제 게임 규칙 검증은 별도.

TFTraits https://tftraits.com/champions/ziggs 의 검색 색인(2026-12-16): 공격 시작→적중 약 0.57s, 적중→행동 가능 약 0.43s, 0.7 AS, 첫 시전 6.71s. 첫 공격을 t=0에 시작하고 공격 주기 1/0.7, 5번째 적중 뒤 recovery까지 기다린다는 가설에서 4/0.7+0.57+0.43=6.7142857s. 적중 즉시 시전 가설이면 6.2842857s. 0.57은 전체 공격 시작부터 적중까지의 지연이며 **투사체 비행 시간 그 자체가 아니다**. 첫 시전의 수치 재현은 외부 모델의 공개 설명과 일관성 검증일 뿐, 게임 정확도/전체 타임라인 동등성을 뜻하지 않음. 공격 windup .4와 flight .17 분해, 스킬 착탄 .8은 제한 연구 시나리오의 가정. 실제 거리/발사/비행/공속 의존 규칙은 미검증.

## 최초 실험 순서

1. 정상 접근 가능 원문에서 최신 빌드/앵커 및 역할 마나 규칙 확보. 필요한 경우 정상 브라우저에서 저장한 자료를 사용자에게 요청. 원본 이용 허용 범위 확인.
2. 고정 단일 대상의 무장착 타임라인: 공격 시작/발사/적중/마나 변동/시전/시전 적중의 시간 및 누적 피해를 같은 거리, 성급, 전투 시간에서 대조. AS를 바꾼 두 조건 및 전투 종료 직전 적중 경계.
3. 실제 단일 아이템의 AD/AP/공속/마나 등 검증된 효과를 연결. 중복 아이템 연산 채널·치명타·마나 잠금은 별도 검증. 정규화 단위 및 필드별 provenance 유지.
4. 조건 및 효과 증거가 불완전하면 연구용 synthetic 또는 명시적 historical 모드만. 제품 순위 차단. 모든 일반 완성 아이템을 확보하지 않은 제한 범위는 전체 3신기가 아니다.

현재 prototype에서 사용한 synthetic AD modifier 값은 실제 아이템 수치가 아니다. 이 문서는 데이터 요구사항 및 관측값만 기록한다.

## Audit 17 추가 공개 근거 (2026-12-16 KST)

- R1 공식 19.2 패치 노트 본문 직접 접근 성공: https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-2/ . 게시 2026-12-15 19:00 UTC. 직스 기본 공격 추가 피해 37/56/84→33/50/75 AP 확인. 실제 한국 live build/hotfix 인증은 별도.
- LBB: https://www.littlebuddybot.com/ko/set/ 및 https://www.littlebuddybot.com/en/set/ 직접 공개 본문 조회 성공. 페이지는 19.2/12월16일 갱신 표기. 한국어 직스 2성 passive50, active235, 인접105, mana0/50, AS0.7, armor/MR25, range4 확인. 라바돈/쇼진/대천사/공허의 툴팁 사실값도 역사적 연구 정의와 일치. 이 페이지는 103개 챔피언 항목(영웅 증강 변형 포함), 174개 아이템 항목(모든 분류 포함), 특성47 및 증강359를 표기한다. 공식 94개 로스터와 동일 카탈로그로 취급 금지. 표의 AD 열은 도구 텍스트에서 값 미확인. 버전 고정 후보 URL /ko/19.2/set/ 접근 실패. 직접 원시 응답/해시/출처 빌드/라이선스 및 재배포 권리 미확인.
- TFTraits https://tftraits.com/champions/ziggs/ 실제 본문: 이전 passive37/56/84, active155/235/355, splash70/105/160. 타이밍 설명 0.80초 마나 잠금, 초과 마나 보존, 0.57초 공격→적중 및 0.43초 회복이 확인됨. 자체 모델 설명이며 현행 19.2나 게임 관측 증명 아님. TFT Flow의 0.78초와 별도 가설.
- LBB 후속 아이템 근거: 모렐로 HP150/AP20/regen1 및 10초 burn1%·wound33%; 붉은 버프 AS45/DA3% 및 5초 burn1%·wound33%; 구인수 AP10/AS10/초당 AS7%; 내셔 HP150/AP15/AS15/crit20, 일반 공격 +2 mana 및 치명타 공격 +4 mana. 효과 시점/중첩/갱신/수치 출처 빌드 검증은 계속 필요.
- 민감도 계산은 기존 19.1c baseline을 유지. LBB 공개 19.2 표시값을 조용히 덮어쓰지 않았으며 19.2 전체 게임 정확도 승인하지 않음.
