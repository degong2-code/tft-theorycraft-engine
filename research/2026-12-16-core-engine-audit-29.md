# Audit 29 — 전체 일반 완성 아이템 재매핑 및 실제 데이터 등록

2026-12-16 KST. 사용자 확정 메커니즘 우선 원칙: 더 많은 합성 기능 개발만 반복하지 않고 기존 공통 기능으로 실제 historical item 수치/효과를 일괄 등록. 실제 full-game 지원 및 live verification은 별도.

## Evidence and reuse

- Audit28 actual run28 job153264692343 success, raw log309337 chars, 95 new checks, cumulative10187 repeated executions. See audit28.
- Existing 36 normal recipe inventory, 24 historical raw records, 7 existing parity rows. Pinned Carson f04d3276e695eebd4fe7f57f826f0dc1402fb978, build blob 013c3d134eb6b6c71a90958c893c56211c4ba634 actually re-read; each new numeric row extracted from one exact numeric field of rank1, AS base factor minus1, AP normalized ×100, explicit named source fields. Preserve historical provenance. No raw build redistribution. License/derivation rights of source still need final review; facts only.
- Current public crosscheck: LoLChess https://lolchess.gg/items/set19/guide?hl=en&type=normal actual text Deathblade AD60/all-source15, Blue Buff AD15/AP15/regen6/start10, Adaptive Helm MR20/regen3/+15% mana/frontline35 vs historical30, Nashor current AS15 vs historical10 and crit mana '?' missing, IE/JG Precision and extra 10% crit damage, Kraken15 stack+AS. Source version/account scope not independently live verified.
- Riot 19.1 https://teamfighttactics.leagueoflegends.com/en-au/news/game-updates/teamfight-tactics-patch-19-1/ official patch notes and previous Audit25 actual read, item redesign and mana gain multiplicative bugfix. MetaTFT.cc https://metatft.cc/en/items currently marked19.2 yet some public numbers can be stale (e.g. Dragon's Claw 6% listed; prior official19.2 9% change). METAsrc https://www.metasrc.com/tft/items and https://www.metasrc.com/tft/items?patch=19.1 public crosscheck. OP.GG Chinese https://op.gg/zh-cn/tft/tools/team-builder version19.1c search result inventory. Japanese/Chinese/English general search and existing TFTraits/TFT Flow. Shared data lineage possible; no claim of independent observation or license grant. The raw historical normalized records and current public text kept separate.
- Existing actual MIT native combat reducer, statuses, grant_mana, event hooks and pinned tests already audited Audit22–28. No new engine feature required for 10 mapped record schemas. Existing stat_multiplier_slice oracle extended by row/role parameter (independent rational math), common compile_item static armor/MR whitelist; no per-item damage branches. No need new library.

## Mapping results (actual records committed, CI not yet confirmed)

| Scope | Count | Meaning |
|---|---:|---|
| EXISTING_HISTORICAL_PARITY | 7 | Previous restricted 19.1c oracle/engine parity |
| FIXED_PROFILE_CANDIDATE | 3 | New normalized historical data for deterministic synthetic profile execution |
| COMPILE_ONLY | 7 | Proposed records fit schema; actual numeric timeline/interaction remains blocked |
| RULE_GAP | 7 | Historical numeric source exists, complete rule representation not yet available |
| SOURCE_MISSING | 12 | This historical raw source missing record; no invented numbers |
| Total | 36 | Public 8-component recipe candidate inventory |
| Live verified | 0 | No live approval |

New normalized 10 rows:
- Fixed profile: Deathblade (+.6 AD, 1.15 additive multiplier hypothesis), Blue Buff (+.15 AD/+15 AP/+6 regen/start mana10), Adaptive Helm (MR20/regen3, 1.15 mana factor, role matching 30 armor/MR or .1 AD/10 AP). Historical only, startup order and mana source scope hypotheses retained.
- Compile-only: Giant Slayer (target amp compound assumption; additive/packet scope unresolved), Infinity Edge/Jeweled Gauntlet (Precision .1 extra per provider, actual crit overcap/correlation unverified), Nashor (historical +10% AS, +2/4 attack mana, actual stochastic dynamic cadence unverified), Last Whisper (armor shred packet probe, crit full timeline blocked), Kraken (attack capstone AS timing blocked), Striker (crit packet stacks/expiry, stochastic dynamic timing blocked).
- Rule gaps: Bloodthirster (omnivamp and timed shield/reward), Edge of Night (untargetable/cleanse/heal), Hand of Justice (HP condition and omnivamp), Gunblade (ally selector/healing/omnivamp), Quicksilver (timed immunity and crit/periodic AS), Sterak (decaying shield), Titan (midfight HP capstone/CC/incoming timeline).
- Missing source: 12 previously identified in Audit23. Need independently versioned source before registering. A publicly listed item or old set native handler isn't a historical/live numeric source.

## Implementation and validation

Commit e65e322fa4b7fa97e98a176dfbdf4ac8fad3f43a, historical_item_mapping.json and mapping_slice.py. Keep original normal_item_coverage inventory and mechanism_catalog 7 historical parity unchanged. Mapping validates ID coverage, known source/scope, and compiles all 10. Only three fixed-profile new items and two compatible existing records (Deathcap/Shojin) enter the separate evaluator. Existing stat_multiplier_slice.verify/independent oracle parameterized by records and role, compare AD/AP/armor/MR/HP/mana, damage, cast starts and actual per-target HP loss.
- 3 items ordered 0..3 slots (40 cases) ×Tank/Marksman, plus 3 mixed legacy combos×2 =86 fixed cadence synthetic cases; 10 compile and 26 explicit blocked evaluations; total 122 registered. Fixture 3.6s, noncrit, mana cost23, two stationary zero-resistance living targets. Not actual champion or global optimizer; 35.5/15/other values should not be inferred from tooltip without version evidence. 
- CI run29 https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49753166155, job153269315157, job completed/success; raw log314206 chars. 122 new checks PASS, 10187 previous regression PASS, cumulative10309 repeated executions. No live status promotion.

## Next decision

Prioritize the seven compiled records' common integration gaps rather than create seven per-item executors. Existing engine full timeline use, actual champ profiles, finite HP and packet admission, stochastic state aggregation/performance, source completeness and legal build/rights still unresolved. Full ordinary optimizer remains blocked, PR4 draft/main unmerged. This mapping is a research snapshot, not a second independent live catalogue or final DSL.

## Confirmed results

Fixed synthetic Tank/Marksman total DPS: base200/200, Adaptive Helm200/220, Blue Buff230/230, Deathblade270/270, all three329.027794/354.305572. 86 actual/native and independent comparisons, 10 compiled records, 26 blocked evaluations. Scope restricted as above; neither live verification nor admission to the original seven-item historical search pool is promoted.
