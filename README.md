# TFT Theorycraft Engine

**전략적 팀 전투의 전투 규칙을 재현하여 조건별 최적 아이템 조합과 대체 조합의 DPS 차이를 계산하는 도구.**

초기 조사 기준: 2026-12-16 KST / 세트 19 / 공식 패치 노트 19.2. 실제 한국 라이브 빌드 및 정적 데이터 버전 매핑은 미확정.

## 목표
- 챔피언, 성급, 전투 시간, 팀 규모, 특성, 공격 대상 및 장착 가능 아이템을 입력한다.
- 합법적인 3아이템 조합을 비교하고 최적 조합 및 사용자 조합의 절대·상대 DPS 차이를 출력한다.
- 계산 근거, 조건, 미구현 효과 및 불확실성을 명확하게 제시한다.
- 공통 엔진으로 탱킹, 아이템 분배, 특성·증강 비교, 패치 비교 등으로 확장한다.

## 문서 읽는 순서
1. [PROJECT_CANON](docs/PROJECT_CANON.md) — 제품 정의, 목표, 범위, 원칙
2. [QUALITY_POLICY](docs/QUALITY_POLICY.md) — 근거, 구현, 검증, 출시 기준
3. [CURRENT_STATE](docs/CURRENT_STATE.md) — 유일한 최신 작업 상태
4. [ROADMAP](docs/ROADMAP.md) — 개발 순서와 완료 조건
5. [ENGINE_DESIGN](docs/ENGINE_DESIGN.md) — 계산 의미·기술 설계 후보
6. [RESEARCH_PLAN](docs/RESEARCH_PLAN.md) — 데이터, 외부 프로젝트, 전투 검증 연구
7. [HANDOFF_PROTOCOL](docs/HANDOFF_PROTOCOL.md) — 작업 기록 및 새 채팅 인계

현재는 제한된 연구용 전투 엔진 및 아이템 탐색을 실증하는 단계다. 현행 TFT 게임 정확도와 전체 효과 커버리지, 제품용 웹앱은 미완료다. 최신 구현은 작업 브랜치/PR 및 CURRENT_STATE를 확인하고, main만으로 개발 상태를 판단하지 않는다. 공개 저장소는 개발 기록의 공개이며 서비스 출시·라이선스 부여를 의미하지 않는다.

비공식 팬 프로젝트. Riot Games와 제휴 또는 후원 관계가 없다. 플레이어 대상 제품 등록 및 공개 배포·연동 전에 관련 정책, 자산 이용 권한, 외부 코드 라이선스를 확인한다.
