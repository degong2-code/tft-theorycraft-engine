# Audit 25 — 공통 공격력·주문력·최대 체력·마나 배율

2026-12-16 KST. Audit24 이후 신규 개별 아이템 구현을 피하고 stat/resource modifier 공통 기능을 구현한다. 기존 native reducer를 유지한다.

## 외부 탐색 및 원문 확인

영어/한국어/중국어 Set19 deathblade/AD/AP/mana multiplier 및 generic stat modifier pipeline 검색. Riot 공식 19.1 https://teamfighttactics.leagueoflegends.com/en-gb/news/game-updates/teamfight-tactics-patch-19-1/ 실제 본문: Deathblade 기본 AD 60%, all-source AD 15%, Deathcap AP 60%/all-source AP 15%, Blue Buff combat-start 10 mana/regen6, Titan max HP capstone. Bugfix Adaptive Helm 및 Promised Protection의 mana generation은 additive가 아니라 multiplicative임을 명시. 공식 19.2 https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-2/ 실제 본문과 LoLChess Set19 normal https://lolchess.gg/items/set19/guide?hl=en&type=normal 에서 Adaptive Helm 15% mana / 35 armor+MR frontline / 10% AD+AP other roles 확인. TFTnumbers https://www.tftnumbers.com/wiki/set-19 19.1 변경/bugfix 요약 교차 확인. LUM.GG 중국어/한국어 Deathblade 검색 색인 및 OP.GG 버전 자료, TFTable 검색 후보. TFTips stats 중국어 직접 접근 실패. 공식 bugfix는 mana 곱연산 근거이지만 모든 source의 초기 grant/lock/overflow 정책이나 AD/AP 중복 copy stacking 실측 근거는 아님.

Carson pinned f04d3276e695eebd4fe7f57f826f0dc1402fb978 historical raw blob 013c3d134eb6b6c71a90958c893c56211c4ba634 실제 재파싱:
- Deathblade AD0.6 / multiplier1.15, Deathcap AP0.6 / multiplier1.15. both channel1 MultiplyAdditive 및 별도 AddFinal 보정값. 이 raw internal representation을 legacy normalized total AD/AP와 그대로 섞으면 안 됨. 이번 계산은 기존 Audit22 AP hypothesis와 일관된 normalized all-source additive multiplier 모델이다.
- Adaptive Helm historical row mana bonus .15, regen3, MR20, role branches30 resists/10% ADAP. Raw IncomingManaMultiplier op AddBase처럼 보이더라도 공식 bugfix 및 실제 stacking rule을 별도 확인해야 한다.
- Blue Buff historical raw stats AD/AP.15, regen6, scripted start mana10 with AlwaysBank and Item source. 실제 initial mana multiplier interaction은 미확정. 원문 원본 데이터 재배포하지 않음, 19.2와 혼용 금지.

calebyhan/tft_rl MIT bf0ddd3bd54bac6c88439fdde0b13aa8ca189ca5 실제 코드:
- engine/native_stats.py 1dc2076f3813114f618e4a4228150bd1d834be61 NativeStatModifier/reduce_modifiers, float32 arithmetic, channel grouping, MultiplyAdditive increments sum, MultiplyCompound factors product. **직접 재사용**, 새 reducer 작성하지 않음.
- engine/native_artifact_stats.py 948d20d7af8bbc69695da0a9ebf432159bda725c _normalizer/attribute projection, AD normalized to ordinary base AD (must positive), AP normalized /100, HealthMax original baseline, two-pass max HP check. 직접 재사용.
- engine/unit.py a4ddc630ca59f41f481dcf9c4f84e388efdbf2ce mana_gain_bonus uses product of NativeItemStats.ManaMultiplier, then status additive bonus. DerivedStats includes legacy static and native modifiers. reset_for_combat baseline HP/mana; CombatSimulator dispatches combat start.
- engine/effects.py 08332090943b050368bd958a59c00b7df4952cd6 legacy _grant_percent_max_health (shared health basis), adaptive_helm role-dependent status + mana_gain_bonus additive legacy, protectors_vow start grant, old blue buff unrelated AD/AP share. Cannot just copy earlier item hooks. Use common native stat projection and multiplicative item parameter port. Full upstream pytest not run here.
- UGAS specification https://ugas.jbltx.com/v1.0.0-draft.6/index.html section5.3 actual pipeline same channel additive vs distinct channels compound, already audited MIT source in Audit22. Different operation semantics than TFT native, compare only.
- perturbator_stat_engine Rust https://docs.rs/perturbator_stat_engine/latest/perturbator_stat_engine/ actual API docs flat/additive percentage/compound percentage/override/clamp, engine agnostic. No need second Rust reducer; source/license/runtime not independently audited; compare only.

## 구현 범위

3f313f80b7c0d5b5a2d2705a7c1fcf1758a283a6: existing mechanism_slice common dispatch에 start_stat_multiplier(stat AD/AP/max health, factor, stacking additive/compound), mana_gain_multiplier(factor), initial_mana(amount). Existing start_ap_multiplier alias kept. stat modifier uses native operation same channel1, existing native projection. At combat start max HP status application adds only max HP delta to current HP to preserve full-health assumption; not mid-combat healing/HP adjustment policy. NativeItemStats.ManaMultiplier compiled as product of item rules; actual grant_mana used for attack/passive regen/bonus/start grant; base starting resource remains preexisting resource, explicit t=0 item grant uses multiplier after all items initialized. No role/health conditional rules, no mid-combat stat transform, no new individual item handler. Strict unknown stat/stacking/factor/negative validation; finite numeric factors limited 1..4 for new rules.

stat_multiplier_slice.py: fixed-cadence noncrit two stationary surviving targets, synthetic items only. Independent rational oracle computes AD/AP/maxHP using flat stats and additive+compound factors, all-source mana multiplier, attack/bonus/regen/initial mana, lock/overflow, cast starts and ordered damage. Native path comparison uses existing exact clock, checks stats/current HP/final mana, cast log, per-target damage and actual loss. 24 cases (includes 6 orders each of two 3-item multisets), 5 rejection checks. Hand anchors: (100*(1+.6+.2))*1.30*1.20=280.8 AD, same AP; (900+100+50)*1.20*1.20=1512 maxHP. Two identical 1.15 additive AD copies with +60% each => 286 AD. Two 1.15 mana factors => 1.3225. These are declared synthetic rules, not actual live stacking data.

CI [run #25](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49749118628), final result not yet confirmed. Actual output required before PASS report.

## 한계/후속

native float32 tolerance vs rational oracle, positive base AD requirement, fixed cadence and constant multipliers only; exact health fraction behavior midfight, item acquisition/removal, role conditional and damage-source-specific mana, dynamic caps/stack rules and stat transforms remain. Startup ordering assumption (all multiplier setup before item grants) requires live evidence. Historical catalog unchanged, no live verified promotion. Actual deathblade, adaptive helm and blue buff data records not enrolled in historical parity yet. No global optimum/release claim. PR#4 draft/main unmerged.
