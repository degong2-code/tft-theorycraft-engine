# 핵심 엔진 감사 05 — 전수 탐색 확장 및 효과 누락 차단

2026-12-16 KST. 앞선 미확인 CI와 현재 실행을 실제 로그로 검증. 역사적 starter fixture를 대상으로 한 기술 실증이며 현행 게임의 DPS 또는 아이템 순위가 아니다.

## 1. 실제 검증 결과

- [Research probes #4](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49700178593), HEAD b10aeaca806c38cc07af3e1bce0a629577f62cf8: completed/success. job 153095294914: 자체 loadout 단위 테스트 5 PASS. job 153095295563: upstream 83 PASS, 확장 adapter 1750회 PASS.
- 이번 [Research probes #6](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49716627861), HEAD 4fcd5e5f033681a03bd7bac630d7054c98ba8d49: 두 job completed/success, 실제 로그 조회. data-probe 153149859848: loadout 5 + coverage guard 5 PASS; upstream-combat 153149859416: 동일 upstream 83 PASS 및 adapter 1750회 PASS. 전체 run 상태는 별도 최종 조회.
- 자체 모듈: research/experiments/loadout_search.py (commit 63263a5940128f255211d3ac9bcbb7e266a53dbb), upstream_dps_harness_v2.py (최종 blob ed1cb8b2802408700d3e1b1463428a62dad09027), coverage_guard.py (commit 20d1a909e89f8a66679b0cead272a8535fda9f2f). 외부 엔진 pinned MIT bf0ddd3bd54bac6c88439fdde0b13aa8ca189ca5, 동일 격리 컨테이너. 외부 원본 복제 없음.
- 8종 historical item, 2명 attacker, 10초, 0.05초 틱, 3개 공통 시드. 모든 slot count에서 독립 ordered oracle로 multiset 탐색 검증. 가능한 고정 multiset 제약 210건 비교. 1/2/3슬롯 별 결과 및 signed DPS 손실/효율 산식 대조. 모든 합법 장착 순열을 각 공격자의 1개 seed에서 비교(812건, 차이 0). 일반화된 장착 순서 불변성의 증명은 아님.

| 슬롯 | 합법 무순서 | 합법 순서 포함 | missing handler 포함 무순서 |
|---:|---:|---:|---:|
| 0 | 1 | 1 | 0 |
| 1 | 8 | 8 | 3 |
| 2 | 35 | 63 | 20 |
| 3 | 112 | 490 | 77 |

두 실험 각각 1750회. #4 중앙값 3.465ms, p95 7.243ms, 합 7.910초. #6 중앙값 6.291ms, p95 12.656ms, 합 13.706초. 같은 방식도 환경에 따라 성능 변화가 있어 단일 측정을 제품 속도로 보장하지 않는다. 최대 log 반올림 오차 0.0077931, HP loss 대조 및 seed replay 모두 PASS. 실제 게임 효과 검증은 아니다.

## 2. 중대한 발견: 효과가 누락된 후보도 실행 성공할 수 있다

실제 registry 확인 결과 8개 historical fixture의 item 중 3개 declared ID 미등록, 3개 handler present, 2개 null(동작 없음이라는 검증 근거 아님). 112개 합법 3슬롯 중 77개(68.75%)가 미등록 ID를 하나 이상 포함했다. 기존 실험의 실행 PASS는 유효한 게임 순위의 증명이 아님을 실제 수치로 확인했다.

engine/effects.py pinned source 269~307, 1028~1063, 1630~1710에서 기존 구현 확인:
| fixture ID | upstream 현존 구현 | 판단 |
|---|---|---|
| dragons_claw_magic_damage_reduction | item_TFT_Item_DragonsClaw | 등록명 및 효과 자체 다름(체력/주기 회복), 단순 alias 금지 |
| infinity_edge_crit_amp | item_TFT_Item_InfinityEdge | Precision 처리 구현, 데이터/현행 규칙 대조 필요 |
| rabadons_ability_damage_amp | item_TFT_Item_RabadonsDeathcap | 이전 세트 damage amp stat-only/no-op 등록, 현행 AP 증폭과 다름 |
| null 효과(Deathblade/Warmog fixture) | 일부 실제 엔진은 다른 ID/스탯 계약 | null을 의도적 no-op 검증으로 간주 금지 |

이는 engine에 해당 아이템 구현이 전혀 없다는 뜻이 아니다. starter fixture가 과거 식별자를 유지하고 있으며 실제 registry 계약과 다르다는 발견이다. 경고 once + no-op 동작은 전투 실행에는 편리하지만 전역 최적화 순위에서는 허용할 수 없다.

coverage_guard.py: MISSING_HANDLER / HANDLER_PRESENT / NO_DECLARED_HOOK 상태 분리. 별도 VERIFIED 상태, scenario VERIFIED, verified build, 모든 탐색 후보 coverage가 동시에 충족할 때만 global optimum 허용하는 연구 계약. 미등록 후보 제거 후 남은 최고를 전체 최고라고 표시하지 않음. #6의 0~3슬롯 전부 global_optimum_allowed=false. 현재 diagnostic harness는 비교 성능 측정용으로 미등록 후보도 실행하지만 사용자 순위는 출력하지 않으며 gate는 출시 금지. 5개 독립 단위 테스트(미등록/중복/NULL/등록만 존재/시나리오·빌드/긍정 합성)를 확인. 이후 실제 제품에서 gate를 필수 경로로 통합하고 evidence registry를 별도 구현할 것.

## 3. 세트19 효과 변경 및 상세 데이터 추가 조사

공식 19.1 노트 https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-1/ 검색 결과에서 Deathblade/Rabadon의 모든 출처 AD/AP 증폭 변경 확인. 직접 본문 접근 실패. Carson 19.1c 실제 JSON(013c3d134eb6b6c71a90958c893c56211c4ba634)의 Deathblade/Rabadon rows에서 주 스탯 0.6 및 1.15 배율, Nashor에서 공격/치명타 조건 마나 파라미터 확인. 이는 과거 빌드 값이며 19.2 전수 검증 아님. 과거 damage amp를 AP/AD 배율로 단순 alias 금지. 스탯 계층/중복 장착/다른 효과의 상호작용 검증 필요. 19.2 패치 노트에 Nashor/Ionic Spark 변경이 있으므로 19.1c 항목 그대로 사용 금지. 전체 효과 분류 미완료.

Carson item export kind 집계: Craftable 27(이 중 tactician 3), Component 2, Radiant 24, Artifact 20, Emblem 18. 일반 장착 36종이라는 가정에 대해 24개 craftable 비-tactician 행만 존재. 실제 전체 일반 아이템 카탈로그가 아님. Thief's Gloves처럼 3슬롯 소비 및 랜덤 지급을 별도 모델로 처리해야 한다. LoLChess 일반 아이템 페이지 https://lolchess.gg/items/set19/guide?hl=en&type=normal, TFTraits https://www.tftraits.com/items/, TFT Desk https://tftdesk.com/en/items/?item=DA_RabadonsDeathcap 에서 검색 색인상 목록/36 recipe table 표시를 확인했으나 직접 본문 열기 실패. 최신 값·규칙·완전성 검증 전 채택 금지.

재확인: Carson set19 HEAD 동일 f04d3276e695eebd4fe7f57f826f0dc1402fb978. Prismatic Playbook 최신 main 8bc2f5b04033b4bd3024a4ced2a6147567dfd385(2026-12-16 03:59 UTC). dist/patch-data.js 201bd837a0b6fdba19d7e6d7436e2007f6e7ac9e: livePatch.version=19.1c. champion-data.js 0aa59ac07df61dc6cd9dfbc490665b5c3564bf19 동일. item-details-data.js cd18302ff3ea7adfef3f8aef45ae9d77aff6e45c: source MetaTFT latest_vi_vn 이지만 build rls-19.1.0.6056524.Set19.Shipping.pbe. latest 이름만으로 live 증명 불가. HexKey 검색 색인 19.2, direct open Set17 cache; 현재 브라우저/원문 검증 필요. TFT Ninja Ziggs source build 19.1.0.6056524, HP/AD/AS 등 역사값. 공식 노트 19.2 공개 유지, KR 실제 build 미확인. 현행 세트 데이터 권리 미확인; 공급처 제한 우회/연락 없음.

## 4. 다음 작업

1. 현행 데이터 확보를 단순 반복 검색에서 구체적인 대표 챔피언/아이템 필드 증거표로 전환. 정상 브라우저 원문, 공식 패치, 직접 허용 출처로 데이터/타이밍/효과 및 검증 범위 확정.
2. 기존 registry의 세트 전용 ID/효과와 현재 item primitive를 분리하는 작은 migration 실험. AD/AP multiplier, mana on hit/crit, spell precision 및 스탯 중첩 순서의 독립 합성 반례로 검증, 실제 game 규칙은 별도 표시.
3. coverage gate 및 loadout search를 함께 쓰는 연구 API/대표 챔피언 vertical slice. 완전한 후보 범위 및 game evidence 부족시 결과는 연구용/제한 범위만. 기존 엔진이 실행된다는 이유로 실제 TFT 모델 승인 금지.
4. #1/#2/#3 유지. 제품 G0~G6 미통과, ADR 미결정. 범용성 및 기존 성과 활용 우선.
