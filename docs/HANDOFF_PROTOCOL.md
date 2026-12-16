# HANDOFF_PROTOCOL — 개발 연속성 및 GitHub 운영

## 1. 문서 역할

PROJECT_CANON은 목표·원칙, QUALITY_POLICY는 검증·출시, ROADMAP은 단계·수락 조건, ENGINE_DESIGN은 계약 후보, RESEARCH_PLAN은 연구 방향, CURRENT_STATE는 실제 최신 상태. 동일 상태 중복 복사 금지. 연구 증거·ADR은 필요 시 추가.

## 2. Git 운영

- main은 검증된 기준. 의미 있는 변경은 별도 브랜치와 작은 논리적 커밋 또는 PR. 초기 문서만 있을 때 초기 커밋으로 확립 가능.
- 시작 전 최신 브랜치/HEAD, 요청 범위 확인. 큰 설계 변경은 근거·대안·영향을 ADR/PR에 기록.
- 커밋 전 파일과 테스트 결과 확인. 미실행은 미실행으로 표시. CI 성공은 게임 정확도의 증거가 아니다.
- 종료 시 CURRENT_STATE에 구현·검증·미완료·차단·다음 작업·관련 커밋/PR 기록. 자기 커밋 SHA를 문서에 넣는 무한 재커밋 금지.
- 공개 저장소이므로 비밀·개인정보·권리 미확정 원시 파일 금지. 라이선스 확정, 서비스 배포는 별도 사용자 결정·권리 검토 후.

## 3. 결과 보고

작업 범위, 실제 수행, 파일/커밋, 테스트/근거, 정확도·범위 한계, 실패·차단, 다음 작업을 구분. 문서 수정은 엔진 개발 완료가 아니다. 오류 원인과 영향 파악 후 공통 규칙·회귀 테스트 보강.

## 4. 새 채팅용 시작 프롬프트

> TFT Theorycraft Engine 프로젝트를 GitHub 정본 기준으로 읽기 전용 독립 복원하라. 저장소: degong2-code/tft-theorycraft-engine. 현 작업 브랜치와 PR을 먼저 확인하고 main만 읽어 최신 구현으로 오인하지 말라. README 및 docs/PROJECT_CANON.md, QUALITY_POLICY.md, CURRENT_STATE.md, ROADMAP.md, ENGINE_DESIGN.md, RESEARCH_PLAN.md, HANDOFF_PROTOCOL.md를 읽고 최신 인계 체크포인트 및 관련 코드/테스트/CI 로그를 실제 확인하라.
>
> 목적은 현행 일반 TFT 전투 규칙 기반 한국어 조건별 최적 3신기 및 임의 조합 비교 웹앱이다. 주 대상/범위 추가/전체 총 피해와 DPS 및 별도 최적화 목적은 필수. 기존 연구와 엔진의 검증된 재사용을 유지하고 실제 현행 게임 검증과 역사적/합성 연구를 분리하라. 복원 보고 후 '진행' 지시를 기다려라. 임의 병합·배포 금지.

현재 고정 체크포인트: [HANDOFF_2026-12-16_AUDIT15.md](HANDOFF_2026-12-16_AUDIT15.md). 최신 상태는 CURRENT_STATE 및 실제 HEAD/PR/CI를 우선하며 체크포인트는 과거 상태의 증거이다. 이후 새 인계 시 이 링크를 갱신하고 상세 이력을 중복하지 않는다.
