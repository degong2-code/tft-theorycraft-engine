# 핵심 엔진 감사 03 — 기존 MIT 엔진을 이용한 DPS/조합 탐색 실증

2026-12-16 KST. 연구용 실험이며 실제 Set19 아이템 추천 또는 제품 엔진 완성이 아니다.

## 실행 증거

- 원본: calebyhan/tft_rl, MIT, pinned bf0ddd3bd54bac6c88439fdde0b13aa8ca189ca5.
- 자체 adapter: research/experiments/upstream_dps_harness.py, commit 120aff7a0c2dcbd120050c19dbd12ea7f68e5e16, blob 134a718405b0945c6acb8d65e8af3431ec6a5657.
- workflow commit 62976b53027391c6c5da38331cd6c14d13cd5e45; [run #3](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49697726254) completed/success, upstream-combat job 153087064720, data-probe job 153087064276 모두 success. 실제 job 로그 재조회.
- 기존 upstream 83개 전투 테스트 재통과(동일 테스트 3번째 실행). 신규 독립 adapter 실험 PASS. Python 3.12 컨테이너, 네트워크 없음, non-root, read-only, 2 CPU/2GB 제한. 외부 코드/fixture 복사 또는 공개 원본 업로드 없음.

## 실제 구현 및 검증

1. upstream ItemRegistry.validate_loadout을 이용하여 historical starter fixture의 advanced 아이템 8종에서 3슬롯 중복 허용 조합 전수 생성. 고유 장착 제한으로 8개 제외. C(10,3)=120, 합법 112. 중복 결과 없음.
2. 서로 다른 2개 기존 샘플 챔피언을 대상으로, 인위적으로 체력 100만, 공격력 0, 낮은 공속, 능력 없음, 특성 없음인 더미를 생성. 대상의 행동이 아예 실행되지 않는 엔진은 아니므로 완전한 수동 더미라고 일반화하지 않는다. 대상 피해 및 시전 없음, 양쪽 생존, 지정 시간 검증.
3. 10초/0.05초 틱, 정확한 200틱 조건. upstream run은 int(max_duration / dt)+1틱이므로 midpoint cap을 적용하고 결과 ticks와 duration을 매번 검증. 실제 게임 틱으로 해석 금지.
4. 공격자 UID 및 상대 UID로 DAMAGE 이벤트 필터링, HP loss를 집계하고 upstream의 비반올림 damage_dealt 및 대상 체력 감소와 대조. 이 실험은 보호막 없음/과잉 피해 없음/소환물 없음인 제한된 경우. DAMAGE 이벤트에 amount, hp_lost, absorbed 필드가 있으므로 실제 제품에서는 방어 이후 피해·보호막·과잉 피해·소환물 귀속을 별도로 정의해야 한다. 로그의 0.001 단위 반올림을 계산 원본으로 쓰지 않는다.
5. 112개 조합 x 3개 시드 x 2개 샘플 유닛, 무장착 기준 6회, 최고 표본 seed replay 2회, 역순 장착 210회. 총 890회. 3개의 동일 시드를 각 조합에 적용했지만 표본 순위가 참 기대값 순위임을 입증하지 않는다.
6. 현재 사용한 1개 seed의 역순 검사는 210/210 동일. 모든 순열/seed/효과에서 순서 무관하다는 증명 아님. 실제 장착 순서 영향 검증 후 탐색 공간 결정.

## 로그 실측

| 지표 | 결과 |
|---|---:|
| 후보 아이템 | 8 |
| 합법 조합 | 112 |
| 제외 | 8 |
| 샘플 공격자 | 2 |
| 시드/조합 | 3 |
| 총 실행 | 890 |
| 중앙값/회 | 2.719 ms |
| p95/회 | 5.937 ms |
| 개별 실행 시간 합 | 3.176 s |
| 최대 log 반올림 오차 | 0.0077931 |
| 역순 검사/차이 | 210 / 0 |
| 표본 최고 조합 seed replay | 2/2 PASS |

샘플 1/2의 무장착 대비 최고 표본 비율 3.513058/3.762447, 1~2위 표본 차이 1.630695%/6.695077%. historical fixture 결과이며 실제 TFT 아이템/순위/추천으로 사용 금지. 3개 seed로 확률적 순위 안정성 미검증.

성능 해석: 이번 평균 약 3.57ms/회. 36종이라는 가상 후보 규모에서 최대 8436개 무순서 조합, 3회씩 25308회일 때 단순 선형 외삽 약 90초(단일 프로세스, 10초 싸움, 이 샘플 기준). 실제 현행 36종 여부, 제약, 복잡한 효과, 30초, 브라우저 속도, 다중 대상에 대한 예측/실측 아님. 최적화 필요성의 초기 지표. 정확도 훼손 없이 로그 생성 비용, 캐시/병렬화, 선형 기대값과 확률적 반복의 구분, 안전한 통계적 후보 관리 검토. 단일 아이템 순위로 조합 탈락 금지.

## 코드 재사용 경계

- MIT 코어의 조합 유효성, 시드 기반 전투, 로그, 데이터 로딩은 실제 연동 가능. 초기 평가상 신규 엔진 전체 작성보다 이 경로의 작은 adapter를 우선한다. 최종 제품 채택 ADR 미작성.
- engine/combat.py 462~570에서 set18_coven, wisp, native levels 등 결합; 747~883에서 run/step, overtime, 효과 및 특수 모듈 호출; 2250~2365에서 방어/보호막/HP loss 및 귀속. engine/schema.py 85~180,497~548에 챔피언/스탯/스킬/전투 설정. engine/items.py 83~160,290~310에 검증. generic interface와 set-specific imports 분리를 연구할 근거. 기존 fixture용 0.05초 틱 및 stats는 현행 규칙이 아니다.
- 이번 테스트에서 0/3슬롯만 실행, 1/2슬롯 및 고정 아이템 제약/모든 장착 순열/분포 추정은 미완료.

## 신규 데이터 탐색 결과

GitHub 검색 3개 질의: set19 data, TFT Ninja, MetaTFT lookup. 직접 README 조회로 ThiTobal/tft-smeech-unlocker pinned b2799e4ae93ee50adf9c5e0480686a63500942c7 확인:
- https://github.com/ThiTobal/tft-smeech-unlocker/tree/b2799e4ae93ee50adf9c5e0480686a63500942c7
- README가 https://data.metatft.com/lookups/TFTSet19_latest_en_us.json 및 pt_br의 접근 경로를 기록. 해당 프로젝트에서 19.1 build rls-19.1.0.6056524 및 12월5일 확인이라고 명시. 정적 JSON의 출처/현재 19.2 여부/권리는 별도 확인 필요. 원본 웹 직접 조회는 접근 불가. 사용 허용 조건을 확인하지 못해 반복 자동 요청을 추가하지 않았다.
- 해당 README에는 DA_Lucian19 등 접미사 형태 ID가 존재: 기존 probe에서 DA_19_/TFT19_만 검사해 94개 중 1개만 검출했던 이유의 유력한 가설. 실제 공급처별 ID 매핑 계약이 필요하며 문자열 접두사/접미사로만 로스터 결정 금지.
- ryn5/tft-trait-atlas pinned 321414804f5c4758061ee7d85bb53ff0720837ed: 세트1~19 특성 관계 그래프/조합 탐색, 보드/특성 연구 후보. Vhallian/tft-atlas bbe47676ff701f6f171352aef5dc57ca86380d45: Set19 보드/특성/아이템 계획 UI 후보. 전투 데이터 및 권리 미검증. 두 후보는 README만 확인. KenshoWh0o/spatgg 및 wowowmbm-crypto/tft-set19-site README 조회 404. flamevellguard/tft.ninja README에 실질 자료 없음, 현행 tft.ninja 서비스와 동일 프로젝트로 간주하지 않음.
- Riot 19.2 공식 노트 검색 응답(2026-12-15 19:00 UTC) 재확인. TFT Ninja 데이터베이스 검색 표시 94 챔피언/137 아이템/47 특성/324 증강과 공식 카탈로그 수가 다름. 분류 범위와 빌드 차이 가능, 직접 상세 페이지 조회 불가. TFTSet.com의 출처 설명은 CDragon이라고 주장하나 앞선 실제 CDragon 16.24 legacy JSON에 19 없음. 새 경로/계보 미확인. 검색 응답만으로 최신 전투 수치 인정 금지.

## 다음 우선순위

1. 상세 데이터 접근 및 사용 권한, 한국 라이브 빌드, patch delta를 확보한다. 공개 lookup의 직접 접근/버전/스키마/권한 조사(정상 허용 경로만); 19.2 미검증 데이터로 제품 로직을 구현하지 않는다.
2. adapter의 시간/귀속/슬롯 검증을 확장하고, set-specific dependency를 줄일 수 있는지 작은 코드 실험. headless Python 기반은 실증된 유력 후보, 브라우저 스택/전체 재사용 확정 아님.
3. 실제 current patch 효과를 기존 문서/Carson 구현 가설과 독립 검증으로 연결. 같은 빌드의 비교가 가능한 조건을 확보한다.
4. 후보 수 및 반복 횟수에 따른 성능 검증/순위 불확실성 계획 후 ADR-01. G0~G6 제품 전체 미통과.
