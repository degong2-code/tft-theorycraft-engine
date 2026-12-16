# 2026-12-16 — 초기 연구 증거 (부분 조사)

범위: RES-01 및 DATA-01/02의 첫 확인. 완료 보고서 아님. 외부 코드/게임 원본은 이 저장소에 복제하지 않았다.

## RES-01 — 기존 시뮬레이터

대상: https://github.com/tacticians-academy/teamfight-simulator
GitHub 조회 최신 커밋: a3faa9ec8f278a4a3245ffb17032178f2bc66dad (2024-03-16 UTC).
읽은 파일:
- https://github.com/tacticians-academy/teamfight-simulator/blob/a3faa9ec8f278a4a3245ffb17032178f2bc66dad/README.md (blob 75341dca0492c9ddca89e10153d820c3eb339bca)
- https://github.com/tacticians-academy/teamfight-simulator/blob/a3faa9ec8f278a4a3245ffb17032178f2bc66dad/package.json (blob 9123062b0c55adc9b1da0d475ebcb5417c1a9a88)

| 항목 | 확인 | 해석 |
|---|---|---|
| 지원 범위 | README는 세트 6.5 마일스톤을 참조 | 현행 세트 19 지원 증거 없음 |
| 구조 | TypeScript, Vue 3, Vite, Vitest; academy-library 의존성 ^0.33.0 | 전투/데이터 구조 연구 가치 |
| 기능 | README상 두 팀 배치·이동·장착·성급·증강, 공격·마나·지원 유닛 시전, 틱 기반 전투 | 선언된 기능이며 실행 검증 전 |
| 정확도 | README는 미측정 타이밍·근사 처리·TODO·엔진 보완 필요성을 명시 | 참값으로 간주 금지 |
| headless API | README상 미래 과제 | 기존 엔진을 곧바로 최적화 엔진으로 사용 가능하다고 볼 수 없음 |
| 라이선스 | package.json license=ISC; LICENSE 및 LICENSE.md 경로 조회는 404 | 별도 라이선스 파일/권리 및 의존성 확인 전 재사용 승인 보류 |

잠정 판단: 현 세트의 직접 기반으로 채택하기보다는 우선 설계 참고 대상으로 조사. 실제 src/sim 트리, 이벤트 처리 코드, 테스트, 실행, 외부 의존성, 최신 대체 프로젝트 비교는 미완료. RES-01 열린 상태 유지.

## DATA-01/02 — 공식 버전 및 데이터 전환

공식 자료:
- https://teamfighttactics.leagueoflegends.com/ko-kr/news/game-updates/teamfight-tactics-patch-19-2/ — 2026-12-15 19:00 UTC 공개(16일 04:00 KST).
- https://teamfighttactics.leagueoflegends.com/ko-kr/news/game-updates/ — 최신 공개 노트 확인.
- https://developer.riotgames.com/docs/tft — 신·구 문서 응답 혼재 확인. 최신 검색 응답의 19.1 Unreal 전환 안내에서 다음 변경 사항을 파악했다.

| 변경 | 수집기 설계 요구 |
|---|---|
| TFT 패치 주기 독립, 현행 세트 중심 | LoL CDN 버전과 TFT payload 버전을 별도 기록 |
| payload의 version은 TFT 패치 숫자 | 예시 19.1.0; 실제 19.2 매핑 검증 필요 |
| ID 체계 변경(DA_ 계열) | 특정 구버전 접두사·경로 하드코딩 금지 |
| 스프라이트 제거·개별 챔피언 아이콘 제공 | 새/구 이미지 스키마 분리 |
| 스테이지 데이터에 모드 계층 추가 | 모드 키 열거, 특정 세트 키 고정 금지 |
| 텍스트 마크업 및 일부 파일 변경 | 파서 버전 분리, 누락 필드 탐지 |

문서 예시만 보면 챔피언/아이템/특성은 명칭 및 자산 중심이다. 공격력·공속·성급별 스킬 계수·효과 처리 순서를 모두 포함한다고 볼 수 없다. 실제 payload 조사 및 보조 데이터 확보가 필수다.

### 실제 접근 시도

| 대상 | 관측 |
|---|---|
| https://ddragon.leagueoflegends.com/api/versions.json | 웹 조회가 반환한 캐시의 최신 값 16.15.1, 크롤 시점 약 4개월 전. 현재 값으로 채택 금지 |
| https://ddragon.leagueoflegends.com/cdn/16.24.1/data/ko_KR/tft-champion.json | 웹 도구 접근 불가; 로컬 curl DNS 해석 실패(HTTP 000) |
| https://ddragon.leagueoflegends.com/cdn/16.24.1/data/ko_KR/tft-item.json | 웹 도구 접근 불가 |
| https://ddragon.leagueoflegends.com/cdn/16.23.1/data/ko_KR/tft-champion.json | 웹 도구 접근 불가 |
| versions.json 로컬 curl | DNS 해석 실패(HTTP 000) |

16.24.1은 최신 개발자 문서의 CDN 패키지 예시에서 도출한 후보이며 라이브 19.2 확정 매핑이 아니다. 도구 접근 오류/DNS 실패는 서버가 파일을 제공하지 않는다는 증거가 아니다. 실제 본문·HTTP 상태·크기·해시 미확보. G0/G1 미통과.

### 다음 해결책

1. GitHub Actions 등 네트워크가 허용된 환경에서 읽기 전용 데이터 probe 실행을 검토한다. 원시 게임 파일을 공개 커밋하거나 로그/공개 artifact로 노출하지 말고 HTTP 상태, 크기, 해시, 스키마 요약·버전만 남긴다.
2. 공식 자료에서 부족한 전투 필드는 현행 CommunityDragon 등 보조 공급처의 실제 응답, 공식 패치 노트 및 허용된 관측을 통해 보완한다.
3. 19.1/19.2 데이터 두 버전의 CDN 및 payload 매핑, 지역 라이브 빌드, 핫픽스 확인 후 정규화 작업 진행.
4. 자동 접근이 불가능하면 정상적인 브라우저 다운로드/사용자 제공 원본을 대체 경로로 검토. 우회 접근 금지.

현재는 규칙 연구 및 계산 구현에 필요한 근거를 확보하지 못한 상태다. 가짜 19.2 데이터로 제품을 구현하지 않는다.
