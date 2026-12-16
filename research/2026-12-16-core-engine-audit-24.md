# Audit 24 — 공통 치명타·정밀·조건부 마나의 정확 확률 검증

2026-12-16 KST. 기존 엔진의 실제 확률 효과 재사용을 우선하고 신규 아이템별 코드를 만들지 않는다. 전체 현행 TFT의 정확 모델을 주장하지 않는다.

## 외부 기능 탐색 및 채택 판단

Audit23의 선행 감사(특히 native crit/mana/Precision 및 CRN)를 출발점으로 영어/한국어/중국어의 TFT 치명타·내셔·확률 시뮬레이터, finite discrete exact inference, probability replay/state aggregation을 탐색.
- Riot 17.1 공식 패치 https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-17-1/ 검색 색인: Precision keyword 도입 근거. 19.2 공식 https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-2/ 검색 색인: Nashor 공속 버프. 19.1c historical 데이터와 혼합 금지.
- LoLChess Set19 https://lolchess.gg/items/set19/guide?hl=en 본문 직접 확인: IE/JG Precision(스킬 crit) 및 추가 Precision 10% crit damage, Nashor normal mana2 / crit 값 ? (누락), AP15 AS15 crit20 HP150 표시. 중국어 LUM.GG https://lum.gg/zh-cn/tft/items/set19/nashors-tooth 및 MetaStats https://www.metastats.gg/zh/tft/items/DA_NashorsTooth?bucket=all 검색 색인 crit4, OP.GG https://op.gg/tft/meta-trends/item/DA_NashorsTooth?detailsTab=builds&version=19.1b 과거 AS10. 근거 계보/빌드 차이 명시, 실제 확률/시전 상호작용 실측 아님.
- TFT wiki critical strike 검색 색인은 기본 110% AD 평균 및 초과 crit conversion 언급, 직접 접근 실패. Bad Luck Protection은 검색상 별도 증강체 명칭이기도 하므로 치명타 연속 실패 보정의 증거로 해석하지 않음. LoL의 치명타 보정/과거 TFT 패치 전환율을 현행 TFT에 임의 적용하지 않음. 실제 TFT RNG 독립성, packet correlation, overcap 변환율 미확정.
- calebyhan/tft_rl pinned MIT bf0ddd3bd54bac6c88439fdde0b13aa8ca189ca5: engine/combat.py 실제 _auto_attack에서 rng.random()<derived crit, crit raw multiplier를 launch snapshot하고 Projectile에 저장. _land_attack은 이미 결정된 crit를 damage 및 ON_ATTACK에 전달. _deal_damage에서 can_crit/has_precision 조건을 충족한 비공격 damage의 별도 roll, native tag 경로는 다른 resolver. grant_mana의 overflow 및 lock을 그대로 사용. engine/effects.py _grant_precision은 item index별 status 및 extra crit damage, UnitInstance._status_bonuses는 여러 provider에서 baseline 1개를 제외. 기존 fixture TFT17_Kindred crit_multiplier1.4. 기존 test_item_effects.py의 검증은 Audit23에서 읽었음(이번 전체 pytest 미실행). **직접 재사용**.
- Carson 역사적 champion.py의 expected damage 및 average crit animation, TFT_GOAT의 crit stat/ability flag는 Audit23의 실제 코드 감사 유지. 평균 피해법은 자원 임계점에 부적절할 수 있으므로 그대로 채택하지 않음. TFTClimb 계산기는 제한 반복 평균 및 추정 수치, TFT Lab handbook https://www.tft-lab.com/en/handbook/damage 검색 색인은 Set18 expected damage per hit. 실제 내부 정확 분기 기능 미확인.
- Dice (Holtzen et al., OOPSLA 2020, DOI 10.1145/342820) https://blog.sigplan.org/2020/12/28/scaling-exact-inference-for-discrete-probabilistic-programs/ 실제 본문: finite discrete flips 전수 합은 지수 증가, 조건부 독립성과 BDD weighted model counting으로 factorize. GitHub SHoltzen/dice pinned 1d8a277636a428eb46164ba4639fab12a310f30c, LICENSE Apache2.0 blob 33fb98ed862cca22a36435381066ebdca07b7b68, lib/Wmc.ml blob f13cae4bc7b8baa6e26f6af43499964f327ab53d 실제 memoized WMC, test/Test.ml blob 816e31984b248fc31a9dd1c802f6ea1aa1dcfed7 실제 확률·조건부 분기 tests. OCaml/Rust/BDD 의존 및 별도 언어 모델 변환이 필요하여 현재 native Python mutable engine의 짧은 경로 검증에는 과잉, 장기 exact inference 후보 보존. 실행/성능/통합 미검증.
- Lea https://pypi.org/project/lea/ 실제 본문: 유한 이산 분포, Markov chain, exact recursive generator 및 approximate MC. 프로젝트 actual source/라이선스/엔진 RNG 연결 미확인. 상태 집약 연구 후보; 지금 직접 도입하지 않음. Genfer https://papers.nips.cc/paper_files/paper/2023/hash/0747af6f877c0cb555fea595f01b0e83-Abstract-Conference.html 초록, generating functions; code/실행 미검증. Cathedral 및 replay algorithm 검색 색인 후보, 직접 권리/실행 미감사. 
- CRN (Audit23)과 다중 경로 simulation https://www.informs-sim.org/wsc98papers/116.PDF 검색 초록/색인만 확인, PDF 본문 분석하지 않음. 짧은 native validation은 외부 라이브러리 없이 기존 engine의 RNG seam에 분기 입력만 주입하는 최소 adapter가 합리적. 별도 combat engine/공통 수학 라이브러리 재개발 아님.

## 이번 구현

fb551854af32cc6eecc7b611c79caacb3866f2b6: mechanism_slice.py에 crit_chance와 Precision data rule, 기존 native _grant_precision 재사용. Unified의 stochastic_mode opt-in에서 native projectile raw snapshot을 기존 actor stat crit multiplier와 대조하며 native ticker/landing을 그대로 실행. DeterministicClock은 stochastic data admission reject. ProbabilityClock에 해당 모드를 명시. 합성 fixed-cadence profile, 두 stationary living targets, no dynamic crit/no traits/no RNG other than crit, base fixture crit 0 및 아이템 데이터로 0/.25/.5/1 probability 공급, crit damage1.4 + extra Precision .1 per second provider. 기본 평타·패시브·스킬·스플래시를 native damage code로 처리. 실제 19.2 item stats, champ profile이나 crit damage를 확정하지 않음.

`probability_slice.py`:
1. 실제 native RNG call의 binary outcomes를 bounded prefix replay, 각 run 재생성 및 cleanup, 모든 terminal 경로의 Fraction mass 합 1; 4096 attempt budget 초과 차단. 기존 clock의 능력치·피해·자원·상태 변경 그대로 수행. 모르는 다른 RNG 소비의 일반적인 자동 인식/분류 기능은 아님; 이 범위의 독립 recurrence 비교로 roll count/순서 mismatch를 탐지.
2. 독립 fixed-action recurrence에서 같은 확률 분기 입력을 사용하여 ordered per-target damage 로그, cast starts, 최종 mana 및 피해 합 비교. 동일한 확률 입력 도우미는 공유하지만 실제 combat scheduler/damage API를 사용하지 않는 별도 oracle.
3. 0%/100%/50%/25% 및 Precision 0/1/2, 다중 대상 spell packet 별 roll(기존 core 모델 가설) 비교.
4. threshold 반례: mana cost13, 기본10 + 일반2/crit4, p=.5. 1.6초 horizon에서 첫 attack crit이면 t=1 cast/t=1.5 impact, 아니면 다음 공격. 따라서 기대 cast start .5, 매 공격 평균 추가 mana3으로 대체하면 1.0. 합성 규칙에 대한 수학적 기대치이며 live TFT 수치 아님.
5. exact branch budget 초과 및 deterministic 경로의 stochastic admission reject.
CI run #24 https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49748151651, job 153252703227 completed/success. 실제 원본 로그 263061자 확인.

## 경계

이번 bounded replay는 일반 전투 확률 계산의 완성 아님. 경로 재실행 지수 비용, 동일 상태 merge/weighted aggregation 미구현, 장기 전투 성능 및 paired seed policy 미검증. Fraction probability mass는 합성 독립 Bernoulli 가설 하의 exact 값이며 엔진 HP loss는 native float 계산(실험에서는 단순 수치). 실제 게임의 crit independence/overcap/packet correlation/발사와 적중 사이 stat 변경, mana state, multi-proc interactions, 19.2 현행 데이터를 확정하지 않음. 실제 기본 crit 및 Precision 허용 spell/추가 공격 rule은 챔피언 프로필별 검증. 기존 catalog 36종을 전부 stochastic 지원한다고 표기하지 않음. 전역 최적/출시 차단.

## 실제 실행 결과

8개 합성 조건에서 terminal prefix 180개(동일 확률 질량과 ordered damage/cast/mana/loss 결과로 actual native 경로와 독립 recurrence 대조), 각각 352번 prefix 실행 시도(중간 분기 발견 후 재실행 포함), 신규 합계 706 = 352 native + 352 oracle + 2 guards. 기존 9208 회귀 PASS, 전체 9914 실행 PASS. 실행 횟수는 고유 게임 규칙 수가 아니며 branch 발견용 중간 시도도 포함. 모든 조건 확률 질량 1.

| 3.6초 합성 조건 | p | 정밀 개수 | 기대 시전 시작 | 기대 주 대상 DPS | 기대 전체 DPS | terminal paths |
|---|---:|---:|---:|---:|---:|---:|
| no crit | 0 | 0 | 1 | 172.222 | 200.000 | 1 |
| guaranteed crit | 1 | 0 | 2 | 211.111 | 266.667 | 1 |
| conditional mana | 0.5 | 0 | 1.75 | 197.222 | 245.833 | 5 |
| precision one | 0.5 | 1 | 1.75 | 216.667 | 275.000 | 56 |
| precision two | 0.5 | 2 | 1.75 | 224.653 | 285.417 | 56 |
| quarter chance | 0.25 | 1 | 1.4375 | 194.618 | 238.542 | 56 |

1.6초 반례: 조건부 mana exact는 0회 시전 확률 1/2, 1회 1/2, 기대 총피해390/주 대상340, DPS243.75/212.5. 평균 추가마나3으로 변경한 모델은 1회 시전 확률1, 총피해460/주 대상360, DPS287.5/225. 전체 DPS 과대 17.9487179%. 손계산: first crit auto180+skill300=480, first noncrit auto140+next expected auto160=300, 평균390. 단일 치명타 기대값 공식을 시전 상태 전이에 그대로 대입하면 안 되는 구체적 반례. 실제 TFT 추천/오차 추정 아님.

추가 upstream 확인: engine/stats.py의 legacy stat reducer는 crit_chance를 1로 제한하고 crit_damage는 base+bonus이며 초과분 전환 미모델링 주석 확인. engine/native_artifact_stats.py의 native projection은 별도 excess_crit_chance 필드를 기록하나 그 자체는 현행 전환율/전체 경로 지원 증거가 아님. p<=1 제한을 유지. 이 경로에서 정밀 자체는 synthetic tested, actual item profiles 및 전체 catalogue coverage는 승격하지 않는다.

다음: 공통 메커니즘 개발의 범위 확대와 확률 상태 집약/통계적 계산 방법 비교를 진행하되, branch proof를 제품용 장기 전투 계산기로 확대하는 것은 별도 결정. 사용자 지시의 신규 기능별 외부 탐색 필수 유지. PR#4 draft/main 미병합.
