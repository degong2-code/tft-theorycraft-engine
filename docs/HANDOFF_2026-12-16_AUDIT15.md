# TFT Theorycraft Engine — 개발 인계 체크포인트 (audit 15)

기준 2026-12-16 14:55 KST. 이 파일은 세션 간 독립 복원용 고정 체크포인트이며 최신 상태의 정본을 대체하지 않는다. 이후 상태는 Git HEAD, 실제 코드/테스트, [CURRENT_STATE](CURRENT_STATE.md)로 확인한다. 원문 증거는 research/audit 01~15에 있으며 이 파일에 반복 누적하지 않는다.

## 1. 목적 및 방향 불변 조건

사용자가 한국어 웹앱에서 현행 일반 TFT 챔피언·성급·전투 시간·팀 규모·활성 특성·대상 종류/수/방어 능력·아이템 제약을 선택하면 실제 규칙과 데이터 기반으로 합법적인 일반 완성 아이템 3개 조합을 전수 평가하여 기대 DPS 또는 총 피해 최대 조합과 사용자 조합의 절대 차이·손실률·상대 효율을 제시한다. 인기/승률 통계 추천도, AI가 런타임에 계산값을 추측하는 서비스도 아니다. 단일 공격자 조건부 모델을 우선하되 실제 팀 관련 효과를 지원 범위에 포함해야 한다. 초기 전체 전투/경제 시뮬레이터 개발은 목표가 아니다. 메인 기능 완성 뒤 탱킹/팀 배분/비교 분석 및 허용된 애드온 기능을 연구한다.

사용자 확정: 주 대상, 범위 추가, 전체, 개별 대상 피해 및 DPS. PRIMARY/TOTAL 목적을 분리, 고정 T>0에서 DPS=누적 피해/T. 간편 명시적 적중 시나리오와 정밀 보드 모드를 구분. 전체 적 수를 무조건 적중 수로 쓰지 않는다. EXACT 3개가 기본, AT_MOST 및 고정 아이템은 별도. 합법 후보 누락 금지, 단일 아이템 점수나 슬롯 수 단조성으로 가지치기 금지. 사용자가 정한 목표는 변경하지 말고 근거로 구현 방법만 개선한다.

## 2. 인계 시작점

- 저장소 degong2-code/tft-theorycraft-engine (Public).
- 실제 개발 브랜치: work/timing-adapter-20261216; 이 체크포인트의 개발 HEAD 9821707afd483bb1900bc776e979c7ab519680d6.
- main HEAD 24284be2a8a8b4ff1fb03dc3b4363569d8e3cab7. PR #4 open/draft/merged=false. main은 audit 08까지의 기준이며 최신 구현은 작업 브랜치에 있다.
- 최근 코드 변경 8054813a7809400542421e60a8d0fa6cc5f75393; [Actions #12](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49729901725), job 153193274990 completed/success, 인계 작성 시 로그 직접 재조회. 23 unit tests (7+8+8), 이전 통합 140회 (14+8+39+41+29+9), 신규 공허 지팡이 11회 통과 기록. 151회는 실행 합계(회귀 포함), 서로 다른 게임 검증 사례 수가 아니다. upstream 83 starter tests는 앞선 별도 workflow에서 반복 통과했지만 #12에서 미실행.
- 이 체크포인트 이후 문서 커밋이 생길 수 있다. 새로운 세션에서는 실제 최신 HEAD/PR/CI부터 재확인. 과거 SHA로 강제 롤백 금지.

읽기 순서: 작업 브랜치의 README, PROJECT_CANON, QUALITY_POLICY, CURRENT_STATE, ROADMAP, ENGINE_DESIGN, RESEARCH_PLAN, HANDOFF_PROTOCOL, 이 파일. 이어서 research/2026-12-16-ziggs-evidence-matrix.md, external-project-survey.md(날짜 접두어 포함), core-engine-audit-15 및 11~14, 필요한 01~10, 실제 코드 및 CI 로그. 전체 연구를 처음부터 반복하지 않는다. 오래된 요약/README와 현재 코드·테스트가 충돌하면 실제 증거로 정정하되 목표/사용자 결정은 PROJECT_CANON 기준으로 보존. 소스 접근 실패를 숨기지 않는다.

## 3. 핵심 마일스톤과 재사용 결정

| 감사 | 이미 확보한 결과 | 반드시 유지할 교훈 |
|---|---|---|
| 01~05 | 광범위 외부 연구, MIT 엔진 83개 starter 테스트, 역사적 fixture 조합 1750회, 탐색/coverage guard | 실행 성공≠정확성; 3종 미등록 효과가 112 합법 3슬롯 중 77개에 포함. 조용한 누락 금지 |
| 06~07 | native stat reducer와 실제 MIT 전투/효과/동적 스탯/마나 연동 | 정적 stat 투영에서 실제 장착 hook으로 전환; 합연산/곱연산·마나 overflow/lock 별도 검증 |
| 08~11 | 독립 rational 기준, legacy 시간 차이, explicit/dynamic clock, unified clock+optimizer | 기존 stat/effect/damage/core 재사용, 자체 시간 어댑터로 검증. 틱 축소만으로 타이밍 차이 해결 불가. 2슬롯이 3슬롯보다 강한 합성 반례 |
| 12 | 19.1c 라바돈/쇼진/대천사 실제 역사적 값, 각 20조합×10/30초+delta 1회 | combat-start hook 생성자에서 호출됨: 중복 금지. 배율/regen/착탄 AP 가설. 30초 근소 순위(0.1727 DPS)는 불확실 |
| 13 | 고정 다중 대상/인접 hex 및 명시 대상 스플래시, 대상별 저항, 양 목적 | 같은 조건에서 PRIMARY/TOTAL 최적 조합 다름. DPS와 총 피해 함께 |
| 14 | 시전 ID, packet ID, owner, instance, scope (action/target/packet) | 최초 적격 적중은 ON_CAST와 다름. 동일 대상 복수 피해 및 효과 copy/공격자 분리 |
| 15 | 실제 공허의 지팡이 기존 MIT hook 재사용, MR30% 5초 비중첩·갱신/만료 및 착탄 중복 선차단 | 0~3개 공허 단독만. 기존 3종 혼합 미실시. 한 시전 한 batch에 한정 |

아키텍처: calebyhan/tft_rl MIT 고정 bf0ddd3bd54bac6c88439fdde0b13aa8ca189ca5 의 native_stats/native_artifact_stats, UnitInstance/StatusEffect, ItemRegistry, hooks, damage, mana, cast, hex를 직접 재사용한다. 자체 연구 clock은 Fraction 기반 queue와 명시적 event ordering/deadline. 기존 일반 tick loop는 전체 교체하지 않았고 private seam을 사용한다. 최종 제품 스택/엔진 채택 ADR 미결정. Python headless 연구를 성과 없이 TS로 다시 쓰거나, 반대로 Python을 영구 스택으로 선결정하지 말라. 실제 비교·정확도·성능·라이선스 검토 후 결정.

코드 위치: research/experiments/{loadout_search,coverage_guard,research_optimizer,champion_timing_reference,explicit_clock_adapter,dynamic_clock_slice,unified_clock_slice,historical_item_slice,multi_target_slice,proc_contract,scoped_proc_slice,void_staff_slice}.py. 실험/기준 모듈을 제품 엔진으로 오인하지 말고 역할을 유지. .github/workflows/clock-adapter.yml은 작업 브랜치에서 pinned MIT sparse checkout 및 네트워크 차단 container 실행. 전체 upstream suite는 research-probes.yml의 별도 검증. JSON 출력의 필드 순서 의존 금지. 로컬 실행 환경 제약 시 실제 CI를 활용하고 완료/실패/대기를 구분한다.

## 4. 데이터 및 정확도 경계

기준 목표는 Set 19 일반 TFT, 공식 19.2 패치 노트(2026-12-15 19 UTC 공개). 한국 라이브 build/핫픽스/전투 원시 상세 데이터 미확인. 인계 시점 이후 패치는 재확인. Data Dragon 16.23.1/16.24.1 공식 카탈로그 확보; 상세 전투 수치 부족. CDragon 검사 경로는 Set19 없음. LoLChess 접근 실패, 여러 사이트 버전/캐시 혼재. Carson set19 고정 f04d3276e695eebd4fe7f57f826f0dc1402fb978, build rls-19.1.0.6110175.Set19.Shipping.live.json, blob 013c3d134eb6b6c71a90958c893c56211c4ba634. 19.1c 역사적 데이터이며 전체 일반 아이템 카탈로그도 불완전. 공개된 passive delta(37/56/84→33/50/75)만 적용한 별도 가설을 19.2로 승인하지 말 것.

직스 2성 연구 기준: AD15, AP100, AS0.7, mana0/50, 공격당 10, passive56, active235, 인접105. 외부 모델의 0.57초 시작→적중, 0.43초 후딜에서 first cast 6.7143초. 실제 게임 관측 아님. 발사/착탄/행동/마나 잠금, 거리·공속 scaling, crit·regen/overflow, 동일 시각 순서, 효과별 snapshot 모두 별도 근거 필요. 현재 고정 고체력 대상/무치명타/무특성/무증강, 제한 AS와 비중첩 기본 공격 조건. 유한 HP/사망/이동/보호막/팀 상호작용/광역 복합 proc 미완료.

역사적 구현 사실값: 라바돈 AP60% 및 모든 출처 AP15%, 쇼진 AD/AP18%·regen1·공격당 mana5, 대천사 AP30%·regen1·5초당 AP20%, 공허 AP35%·AS15%·regen1·MR30% 감소 5초 비중첩. 공식 한국어 ID/수치/실제 효과 검증 별도. 공허 raw100 vs MR100: 최초50, 적용 후58.823529, 만료50; 후적용 및 패시브 eligibility는 가설. 공격/스킬별 scope와 처리 순서, 외부 소유자 효과 중첩 미검증. 모든 일반 피해 전 packet-level preflight/partial failure 미완료.

G0~G6 제품 전체 미통과. coverage_guard/research_search는 호출자의 검증 주장에 의존하는 연구 계약이며 provenance 자동 인증 아님. 현재 제품 출시 경로는 항상 false, 전역 기대 최적 증명 false. 역사적/합성/공개 delta-only/현행 검증 데이터를 구분. 일부 후보를 생략한 최고값을 전체 3신기라고 표시 금지. 내부 비반올림 값으로 순위, 동일 T 및 목적 기준 비교, 최적 0이면 비율 N/A. 유한 표본 평균 1위≠기대값 최적; 시드/표본/쌍별 불확실성과 모델 가정 민감도 분리.

## 5. 작업 재개 순서 (CURRENT_STATE와 일치; 구현 증거에 따라 갱신)

1. **즉시: 기존 3종+공허의 지팡이 혼합 조합 전수 탐색.** VoidClock은 현재 단일 아이템 copy 전용. 기존 HistoricalClock/Unified/SplashClock과 catalog/hook/expiry/regen을 최대한 재사용해 공통 경로 연결. 합법 제약 확인 후 순서 무관 중복 허용 상한 exact3=20, 0~3=35 조합. 기존 3종/공허 단독 회귀, 10/30초, 고정 단일 및 다중 대상, 대상 저항 0/이질 값, PRIMARY/TOTAL, 사용자 비교, independent oracle. 공속 증가로 비중첩 조건을 위반하는 후보가 있는지 선검증. 모든 합법 후보 평가 불가 시 지원 범위를 명시하고 최적 확정 차단, 조용한 누락 금지. MR 최초 피해 전후/패시브 eligibility, 라바돈 중복 증폭 및 regen/lock/타이밍 등 중요한 대안 가설의 순위 민감도 확인. #12 숫자를 새 혼합 결과로 복사하지 않음.
2. **실제 데이터·관측 확보를 병행.** 같은 검색 색인 반복 금지. 정상 접근 가능한 공식/보조 원문, 빌드/핫픽스 매핑, 실제 응답/해시/단위/권리 및 field provenance. 외부 프로젝트/공개 코드 심층 검색은 실제 미해결 문제에 집중하고 기존 조사 자산 활용. 필요하면 사용자 제공 자료를 선택지로 제시(필수 전제 아님). 동일 조건 외부 모델/허용된 게임 관측 대조. 19.2 목표와 historical 연구 분리. 독립적으로 해결 가능한 구현은 병목에 막혀 중단하지 않는다.
3. **지속 피해 및 동적 시간/확률.** 대상의 실제 최대 HP와 평가용 고체력/무한 HP를 분리, 유한 HP/과잉 피해/사망·타겟 전환 계약 먼저. 모렐로/붉은 버프의 tick/refresh/귀속/비중첩. 구인수 고공속 및 중첩 투사체, 공격 진행 중 공속 변화, 내셔 치명타 연계 마나의 확률 상태 전이. 기존 공통 구현부터 조회하고 실제 효과를 연결한다. 필요에 따라 순서 조정하되 합성 검증만 계속 늘리지 말 것. 팀 규모/특성·성급/다른 챔피언 및 범위 형태는 대표 수직 슬라이스 이후 계획적으로 확대.
4. **연구용 웹앱 MVP와 성능/ADR.** 실제 입력→계산→최적 후보와 비교, 주/추가/전체 및 대상별 피해, 조건/불확실성/경고. 검증되지 않은 모델은 제한된 연구 UI로만 표시. 계산 엔진과 UI 로직 중복 금지. 대표 PC/브라우저 성능 실측, 캐시/병렬화는 필요 입증 후. 최종 엔진/스택/권리 ADR, PR #4 리뷰. main 병합/라이선스 확정/배포는 임의 결정 금지. Core v1 이후 확장.

## 6. 작업 방식 및 종료

사용자가 '진행'하면 앞선 우선순위의 작고 실질적인 작업을 실제 구현/검증/기록까지 수행한다. 계획만 반복하거나 대화 요약을 개발로 간주하지 않는다. 외부 코드 및 원시 자료는 공개 Git에 무단 복제하지 않는다. 커밋 전 실제 최신 HEAD 확인, 작은 논리적 커밋/PR, force 금지. 실제 단위/독립 oracle/통합/회귀/CI 로그를 확인하고 누적 회귀와 신규 테스트를 구별. 실패 원인과 공통 개선/재발 방지 기록. CURRENT_STATE에는 현 상태와 다음 작업을 최신화하고, 상세 실험은 audit에 기록. 문서 성장 억제를 위해 동일 역사 복제 금지, 향후 CURRENT_STATE의 오래된 상세는 audit 링크로 압축 가능하되 원인/증거/사용자 결정은 보존한다.

새 채팅의 첫 응답은 위 기준으로 읽기 전용 독립 복원 보고만 한다. 이후 사용자의 '진행'에서 실제 작업을 재개한다. 직접 재조회가 불가능하면 무엇을 확인하지 못했는지 명시하고 추정으로 성공/최신 상태를 만들지 않는다.
