# 핵심 엔진 감사 11 — 단일 clock에서 복합 효과 및 최적화 연결

2026-12-16 KST. 역사적 직스 모델 및 합성 아이템 한정. 실제 TFT 현행 추천 아님.

## 1. 변경 및 CI 증거

- Draft PR #4, work/timing-adapter-20261216. 구현 f601eceffbd30769fae4c7dcd130e8c06a82019c, exact/at-most 정책 추가 489bea1c6c06331bcb8bbc97a94770a9add86ba5, CI 파서 수정 6c102ee8a375b85a013a309867ff95906d0e9bc4.
- research/experiments/unified_clock_slice.py blob 753bf1b2525ba918a65aa0ddf5a735f4f2df840f. 이전 고정/동적 실험은 회귀 기준으로 유지. 신규 단일 clock은 동적 공격 시작 시 AS 기반 주기·windup, 발사 AD, 적중/착탄 AP, 마나·overflow·잠금, cast spawn/impact, 기간별 상태 및 주기 발동을 결합. 실제 MIT tft_rl pinned bf0ddd3bd54bac6c88439fdde0b13aa8ca189ca5의 stat/registry/land_attack/try_cast/deal_damage/expiry hooks 재사용. 이벤트 큐와 별개의 interval-count oracle로 전체 trace, 실제 damage log, cast log, mana ledger, HP, status count 대조.
- [run #3](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49723175002) success: 통합 32회 PASS. [run #4](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49723299501) failure: 계산 프로세스는 exit 0이었으나 정렬 JSON에 새로운 at_most_comparison 키가 앞에 추가되어 cases 접두사 기반 CI 결과 파서가 실패. 실패를 은폐하지 않고 키 순서 무관 JSON 검증으로 수정.
- [run #5](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49723370418), job 153172011146 completed/success 및 실제 로그 확인: 기준 7 unit tests, optimizer 8 unit tests(2 신규), 이전 adapter 14 + dynamic 8 재통과, 통합 clock 39회(이 중 fixed 14 + dynamic 8 동일 회귀 시나리오, mixed 7, exact search 3, at-most search 7; 전부 새 고유 테스트는 아님). 실제 upstream 83개 전체 suite는 이번 workflow에서 재실행하지 않음.

## 2. 동일 조건 0~3슬롯 전수 비교

10초, 역사적 2성 직스 모델 AD15, AS0.7, AP100, passive56, active235, 마나 0/50 및 적중당 10. 이전 시간 가정 유지. 합성 pulse(고유 장착, 매 1초의 1~9초 시점에 0.5초간 AS+0.5, AD/AP+50% 기본값) 및 mana(적중마다 +5 마나, 복수 장착 가능). 실제 아이템 수치·이름·규칙 아님. 무치명타, 방어0, 고정 단일 대상. 법적 후보 범위는 이 가상 카탈로그만. 각 후보 동일 조건.

| 장착 | 적중 | 시전 | 착탄 | 총 피해 | DPS |
|---|---:|---:|---:|---:|---:|
| 없음 | 7 | 1 | 1 | 732 | 73.2 |
| mana | 7 | 2 | 1 | 732 | 73.2 |
| pulse | 9 | 1 | 1 | 1003 | 100.3 |
| mana×2 | 7 | 2 | 2 | 967 | 96.7 |
| mana+pulse | 8 | 2 | 2 | 1167 | 116.7 |
| mana×3 | 6 | 3 | 3 | 1131 | 113.1 |
| mana×2+pulse | 8 | 2 | 2 | 1096 | 109.6 |

정확히 3슬롯 최고는 mana×3 (113.1). 최대 3슬롯 최고는 mana+pulse (116.7). 2슬롯이 3슬롯보다 3.6 DPS 높다는 반례는 추가 아이템이 반드시 고정 시간 DPS를 높이지 않는다는 모델 내 실증이다. 실제 게임의 최적 장착 결과로 일반화하지 않는다. mana 단독은 시전이 늘어도 전투 내 착탄이 늘지 않아 동일 DPS. 효과가 비단조이므로 3슬롯 완성 탐색과 최대 3슬롯 탐색을 분리하고, 하위 슬롯의 유효 후보를 임의로 제거하지 않는다.

비교 대상 mana 1개(73.2). 정확히 3개 기준 손실 39.9 DPS / 35.2785% / 효율 64.7215%. 최대 3개 기준 손실 43.5 DPS / 37.2751% / 효율 62.7249%. research_optimizer.py에 at_most(기본 False) 및 slot_policy 추가, 0..slots 또는 고정 multiset 길이..slots 탐색. 기존 모듈의 legality/coverage gate/rank/compare 유지. 완전 카탈로그 플래그가 false면 evaluate 호출 전 차단. 검증 플래그는 합성 연구에서 명시한 입력 계약이지 라이브 provenance 인증 아님. RNG 비활성; seed는 실제 builder에 전달하도록 수정했으나 여러 seed의 확률 검증은 이번 범위 밖.

## 3. 한계 및 다음 결정

- 공속/AD/AP 동시 효과와 cast/mana를 하나의 clock에서 연결했으므로 다음은 대표 모델의 실제 데이터와 아이템 효과에 집중. 아직 private MIT seam, 한 대상, 비중첩 auto, 고정 거리, 무치명타, 상태 소유 제한. 공격 도중 공속 변화의 진행률 재평가 미지원; cast action/impact timing은 고정 가설. float→rational projection은 모델 수치 표현을 위한 제한적 선택이며 실제 게임의 tick 규칙이 아님.
- 2026-12-16 재검색: 공식 19.2 공개(12-15 19 UTC); TFT Ninja 직스 실제 원천 표시 19.1.0.6056524, TFT Codex 19.1b, LUM.GG 19.1c, SeeMeta 19.2 표시는 있으나 개별 페이지 직접 조회 실패. 신규 확인된 최신 전체 전투 데이터 없음. Riot 및 공개 패치 요약의 직스 passive 변경은 기존 근거 유지. 자료 검색 반복만으로 라이브 데이터 승인하지 않는다.
- 다음은 직스의 현행 자료 및 실제 시간/피해 관측 확보, 최소 실제 아이템 효과(AS/AP/마나 계열)별 출처/단위/발동 조건/중첩 검증 후 제한된 계산 연결. 가능한 정상 접근 원문·허용 자료 또는 사용자 제공 캡처/영상: 게임 빌드/모드, 성급, 보드 배치/특성/증강, 스탯과 아이템 툴팁, 첫 공격/적중/시전/착탄 프레임 및 대상 방어/HP, 전투 종료 시각. 직접 관측 없이 현재 수치의 정확성이나 전체 3신기 확정 금지. G0~G6 제품 미통과. main 미병합.
