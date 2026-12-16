# Core Engine Audit 23 — 일반 아이템 전체 후보 매핑 및 공통 슬롯 계약

2026-12-16 KST. Audit22에서 확정한 메커니즘 우선 개발. 개별 아이템 전용 실행 코드를 추가하지 않음.

## 1. 폭넓은 외부 탐색 및 실제 증거

한국어·영어·중국어 검색: Set19 19.2 일반 완성 아이템 조합표/개별 효과/crit-mana 확률, open-source combat simulator probability/Precision, common random numbers. 직접 본문:
- Little Buddy Bot EN https://www.littlebuddybot.com/en/set/ 19.2, 2026-12-16 update, Completed item 36행 및 Thief's Gloves 3슬롯 표기 확인. 中文 https://www.littlebuddybot.com/zh/set/ 19.2 교차 확인. 표는 공개 설명이며 raw build/권리/서버 실제 규칙 미확인.
- https://metatft.cc/en/items 19.2 recipe list 일반 36 + 전략가 3. https://tftflow.com/items/set19 19.1c Craftable section 36종, 전략가 3종은 별도 분류. https://tftdesk.com/items/ 한국어 설명도 36종 표기. TFTDesk는 UI 로딩 중이라 실제 행 전체 미확인. LoLChess guide 검색/직접 조회에서 분류는 확인하였으나 이번에는 36행 독립 대조 완료하지 못함. 상기 출처들은 Riot 데이터 계보일 수 있어 독립 게임 측정으로 세지 않음.
- Riot 공식 https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-2/ 실제 ITEMS 본문: Adaptive Helm resists 30→35, Dragon's Claw HP ratio6→9%, Nashor AS10→15%, Steadfast Heart HP250→300. 현재 19.2 공개표와 일치. 변경 수치 historical source에 덮어쓰지 않음.
- Carson historical source pinned f04d3276e695eebd4fe7f57f826f0dc1402fb978 blob 013c3d134eb6b6c71a90958c893c56211c4ba634 실제 재파싱: 일반 후보 36 중 24 존재. 누락 12: Bramble Vest, Crownguard, Dragon's Claw, Evenshroud, Gargoyle Stoneplate, Ionic Spark, Protector's Vow, Spirit Visage, Steadfast Heart, Sunfire Cape, Thief's Gloves, Warmog's Armor. 이전 27 Craftable에서 전략가3 제외한 24가 전체 일반 아이템은 아님이 입증.
- calebyhan/tft_rl pinned MIT bf0ddd3bd54bac6c88439fdde0b13aa8ca189ca5 실제 data/set18/items.json blob 899c8fc39704826c7f43a671ded8d969cf147403 파싱, 36 대응 ID 및 effect_id 선언. 기존 set18 코드/데이터는 버전별 의미가 다르므로 이름만으로 가져오지 않음. 예: blue_buff hook은 bonus AD/AP share를 설정하는데 Set19 공개표는 초기 마나, crownguard hook은 shield 종료 후 AP를 지급하는데 Set19 공개표는 healing/shield amp. 따라서 old hook presence != current rule. engine/effects.py 실제 last_whisper/precision/nashor/giant_slayer/titan/kraken/blue/adaptive/striker/QSS/ionic/sunfire 등 읽기. tests/test_item_effects.py blob 8911ce8a728b9c73bb2ca07e1000137c716d9525에서 crit/mana/shred/stack/HP/thief 관련 실제 테스트 코드 확인. 신규로 이 pytest suite를 실행한 것은 아님.
- 기존 research_optimizer.py / coverage_guard.py / loadout_search.py 실제 코드 재사용. 별도 optimizer 작성 불필요.

## 2. 데이터-메커니즘 매핑 및 공통 슬롯 규칙

normal_item_coverage.json: 36개 일반 기본재료 조합쌍(8개 일반 재료, 중복 허용 C(9,2)=36), 각 이름, repo 연구 ID, recipe, requirement labels, historical record presence, Set18 hook ref, historical parity/미통합, occupied slot cost. 전략가 3종은 팀 크기/경제가 결합된 별도 scope 결정으로 분리. 36종은 공개 교차 확인 후보이며 실제 한국 live/build 및 기타 일반 모드 장착 가능 특수 아이템 완전성 인증 아님. 42개 세부 requirement label은 개발 모듈 42개를 만들라는 뜻이 아님. 공통 engine 기능군으로 묶는다. 7종 역사적 parity와 29종 미통합, live verified0. 새 29종에 대한 전용 구현 없음.

주요 미통합 연결: crit random9종(기본 스탯/스킬에도 공통), max health multiplier5종, HP threshold4종, shield4종, event stat stack3종, omnivamp3종, incoming damage modifier3종. 이 수치는 데이터 분해 결과이며 비용/정확도/우선순위 점수 자체가 아님.

기존 loadout_search/research_optimizer에 optional slot_cost를 도입하여 물리 점유 슬롯과 item 레코드 수를 구분. 공개 설명상 도적의 장갑 3슬롯을 표현. 일반 35종 무제한 중복+도적의 장갑 단독을 가정: EXACT3 C(37,3)+1=7771, AT_MOST0..3=8437. 실제 게임 고유 제한 및 생성된 아이템 롤 분포를 확정하지 않았으므로 실제 합법 조합 수라고 주장하지 않는다. 현재 7종 subset만 기존 research 경로로 계산 가능. 전체 candidate 구조에서 기존 gate를 실행하여 미검증 build/데이터/효과가 있는 상태에서 계산 0 및 no rank를 확인하도록 테스트 작성. 특수 슬롯을 1슬롯으로 간주하거나 EXACT3 후보에서 누락하지 않도록 공통 cost 계약. 기존 1-slot behavior 유지. 
- 구현 f46fea5c35fcb5e650df7ffe8193be3986111265, slot-cost follow-up 63d5610b75d6221a0548cb4df2cce1f1196711f2.
- CI #22 https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49747232767 및 #23 https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49747431798, #23 job 153250346440 completed/success 원본 로그 257908자 확인. 등록 hook 36/36, historical parity7/live verified0, 42 requirement 중 6개 제한 경로 실증(5 rule+static stats). 기존 9199 회귀, 신규 optimizer unit1 및 coverage harness8: 총9208 PASS(반복 실행 포함). EXACT 7771/AT_MOST8437 구조 및 평가 호출 0, BLOCKED_EVIDENCE 확인. 별도 loadout_search unit 파일 자체 실행은 이번 CI에 포함하지 않았으며 slot-cost 기능은 optimizer/coverage 통합에서 검증. #22 최종 결과는 이 보고서에서 주장하지 않음.

## 3. 다음 확률 메커니즘 선행 감사

- tft_rl native _auto_attack RNG launch roll, _land_attack는 crit multiplier가 이미 적용된 raw를 받고 ON_ATTACK context로 is_crit 전달, grant_mana는 overflow/lock 처리. nashors_tooth hook은 normal/critical mana parameter 선택. _grant_precision 실제 copy identity 및 precision_extra를 status에 기록, IE/JG가 같은 함수 공유. test_nashors_tooth_grants_more_mana_on_a_crit 및 test_precision_lets_ability_damage_crit 실제 읽기: 상대 증가만 검증하고 exact chance/cast count/기대값을 입증하지 않음. 위 primitive 재사용 우선.
- Carson champion.py c5f4bf65a10c1839f64c698a2b40a389cfe15303, premitigation은 crit/normal weighted damage, critDamage는 excess crit conversion 포함. 공격 애니메이션에서도 crit 확률 평균 사용. 비교 모델로 유용, 비선형 마나 임계점/재시전까지 exact expectation을 증명하지 않음. 권리 미확정 코드 복사 금지.
- TFT_GOAT MIT d5358e9402569f745bea81b61c5aed0500c57d66, engine/unit.py 75f10e4fc16ed1194747c83ef713a7895c718d3e 실제 crit_chance/crit_mult/can_ability_crit fields와 item stat mapping 확인; env/combat.py 81295869365b3b54a0ff342174c4c51dfe99ae8b 는 learned surrogate RNG 승패 처리 포함, exact expected DPS substitute 아님. 추가 actual engine test/권리/호환성 검토 전 통합 보류.
- CRN 방법론: Glasserman & Yao (1992), https://business.columbia.edu/faculty/research/some-guidelines-and-guarantees-common-random-numbers 검색 초록에서 event timing 조건의 중요성 확인. https://arxiv.org/abs/2603.11084 event-keyed hashing abstract 후보, 실제 원문/코드 미검증. https://pmc.ncbi.nlm.nih.gov/articles/PMC2761656/ 검색 초록 공통 난수 동기화 방법론 후보. 단순 same seed는 event 수/순서가 다른 후보의 동일 random stream 대응을 보장하지 않는다. 이 자료는 구현 검증 전 통계적 설계 참고이며 TFT 규칙 근거 아님.
- 우선 검증: 작은 합성 exact finite state distribution (mana, lock, decision, attack/cast outcome, remaining horizon) 및 actual core path comparison. 평균 마나를 매 공격 넣으면 임계점 넘는 시점이 달라질 수 있으므로 기대 DPS/기대 시전 횟수를 그 방식으로 보증하지 않는다. 실제 19.2 crit probability/Precision/overflow/상관 규칙 검증 별도.

## 4. 남은 한계

카탈로그 requirement mapping은 실행 가능한 새 효과 29종을 만든 것이 아니다. 데이터 ID/실제 라이브 버전·권리 및 동적 상태, 챔피언 profile/타이밍, 피해 원천/패킷 scope, 확률적 state/retarget, 팀/피격 효과 미검증. 스키마는 세부 requirement taxonomy이며 완전 범용 DSL 아님. 최종 코어 스택, 전역 최적/출시 승인 보류. PR#4 draft, main 미병합.
