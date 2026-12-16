# Audit 22 — 메커니즘 중심 전환 및 외부 구현 커버리지 감사

2026-12-16 KST. 사용자 방향: 공통 DPS 원리 구현 후 아이템은 데이터로, 같은 스탯이어도 챔피언 전투 특성 차이 보존. 기존 연구·실제 native core와 검증을 버리지 않음.

## 외부 탐색 및 채택 판단

Audit20/21 survey 기반 신규 공백에 집중. 영어/한국어/중국어 일반 웹 검색: TFT simulator data-driven effects/champion timing, Unreal GAS, generic event-condition-action, 롤토체스 전투 시뮬레이터 챔피언 공격 타이밍 데이터, 云顶之弈 战斗 模拟器 开源 技能 装备 属性 事件. GitHub tree/실제 파일/권리 검토. 모든 외부 결과 탐색 완료 주장은 하지 않음.

| 후보 | 실제 확인 | 채택/경계 |
|---|---|---|
| calebyhan/tft_rl MIT bf0ddd3bd54bac6c88439fdde0b13aa8ca189ca5 | engine/schema.py c29d9d3c3c1630ec00d10bbcea9d4b74507b9828 ItemDef/AbilityDef/TraitDef/NativeCombatRules; engine/native_stats.py 1dc2076f3813114f618e4a4228150bd1d834be61 reducer; engine/effects.py 08332090943b050368bd958a59c00b7df4952cd6 registry, single/multi-hit, periodic helper, mana, burn/shred, conditional amp; engine/native_events.py aa66b5d883ee3ae9ce2e52d09baced11f459dfc6 | 직접 재사용 유지; 기존 구현은 일부 effect_id별 handler이며 완전 선언형 DSL 아님. exact clock 연결 범위 별도 |
| Carson set19 f04d3276e695eebd4fe7f57f826f0dc1402fb978 timing.py 및 raw build blob 013c3d134eb6b6c71a90958c893c56211c4ba634 | 실제 attack variant/release/flight/AS scaling/cast action/mana/role data; 역사적 raw 카탈로그 재파싱 | 사실값/프로필 설계 비교; 권리 미확정/실측 아님, 코드·원본 복제 금지 |
| MielPopsssssss/TFT_GOAT d5358e9402569f745bea81b61c5aed0500c57d66 MIT LICENSE 6f8cc24e42284af83baabae2c1c2a860c74355bc | abilities.py bca00e312430bebfa640c5833fd1b3b7772d67d6, ability_helpers.py 6fa82d5f0d3dbd2640c3d61dd5bddda6544c78c4, items_set17/batch_hooks.py d229b8fc01dad29a734fbc97c781ba419de8561a. common context operations + individual Set17 handlers, unknown ability generic single-target/AP or AD*2 fallback, bramble approximate ICD omitted | 새 permissive candidate; 유용한 타겟/ability patterns 향후 비교, 미지원 fallback 금지. 실제 실행/accuracy/데이터 권리 미검증, 즉시 통합하지 않음 |
| jbltx/ugas b6795769fe57912ad13bed6ff744c77ef459e6c4 MIT LICENSE dc1192330843a3f2c127ccde1b7e8a597f875287 | schema conformance valid effect_instant_damage.yaml 0d386224427d31ca24cc082dbb7220ec2cda8129, invalid effect_unknown_property.yaml 6b1573f6e312db9bf6deaa72bc956c8bad44ab6f | schema/strict validation 설계 선례, 일반 규격 전체 도입 불필요, runtime 미검증 |
| aaronlilla/deterministic-combat-sim 18bb77d7300307dc39be4ee392d6959645d0e30c | everyNSeconds.ts 48a6010757e9fa339cea93b38159cccc32521b6a, onCrit.ts 155a3827e33fb1ef066481593a88288e5645b64c. 이벤트 패턴 일부는 counter만 증가; LICENSE 99912c1c7145138cdd23c3c547fd3d5e247305ca 열람만 허용 | 비교만, 코드 재사용/복제 금지 |
| iknalos/TFT-Analysis ee8da52143261c273964f41f03fde81889885e3d recommend.js bb2bf056a244dc0bb20ed22926c4735eb20538e4 | ability scaling marker/문장 패턴 분석, 고정 공속/평타/캐스터 분류 및 heuristic 추천 | 유형 분류 참고, 실제 기대 DPS/전수 모델 대체 불가, 권리 미확정 |
| CGCombatFramework 8e6966aa6be1b964f2fa754ff4e244c1b35c92d1 | Unity 기반 data-driven composable effects, scheduler 및 test 파일 tree 확인 | engine dependency/라이선스/실행 미감사, 직접 결합 보류 |
| Epic Unreal GAS 공식 문서 https://dev.epicgames.com/documentation/unreal-engine/gameplay-ability-system-for-unreal-engine 및 https://dev.epicgames.com/documentation/en-us/unreal-engine/gameplay-attributes-and-gameplay-effects-for-the-gameplay-ability-system?application_version=5.2 | attribute/effect/ability separation, modifier/execution, event conditions | 설계 근거; Unreal 자체 도입 불필요 |
| SIMTFT https://simtft.com/simulator.html 검색 결과, TFT_Spider, TFT oracle 등 | 데이터/전투 비교 후보; SIMTFT 자체 스킬 값 보정 중/증강 미포함 표시 | 실제 실행/권리/버전 검증 전 직접 채택 금지 |

## 실제 historical 데이터 범위

Carson pinned build 실제 파싱: items91 (Craftable27, Component2, Radiant24, Artifact20, Emblem18); champions88 (in_shop true79, false9). Craftable27 중 Tactician 3종 분리하면 24 일반형 후보, 하지만 전체 실제 일반 완성 item 분모 아님(방어형 완성 아이템 등 누락 가능성, 별도 소스 확인 필수). 판매 챔피언79 중 attack_launch/attack_len 존재77, projectile speed39, attack_variants29, nonempty spells75. null/빈 배열은 근접/자원/원본 누락 등 구분 필요. 일반/현행 roster로 승인 아님. 직스 launch .4 / len1.001 / projectile1500 / cast lock .8333 AS scale true, 진 .534/1.6506/2600 및 spell timing empty, 징크스 .2402/1.5333/2750/variant2/cast lock2.2667 scale false (원시 기록). 이 수치 자체가 실측은 아님.

## 공통 메커니즘 커버리지 (실험 경계)

| mechanism | 기존 upstream | 현재 exact research | 신규 데이터 경로/다음 |
|---|---|---|---|
| 기본 stat modifier/reducer/AS cap | 있음 | 역사적 AD/AP/AS/MR/regen/amp | 제한 whitelist, 다른 stat·연산/상한 조건 추가 |
| 전투 시작 multiplier | 있음 | AP additive multiplier | start_ap_multiplier proof, AD/자원 포함으로 확장 필요 |
| 주기 stat 증가 | generic helper 있음 | 구인수/대천사 | periodic_stat AP/AS 공통 rule, 다양한 stat/기간/상한 필요 |
| 공격당 자원/치명타 조건 | 기존 Shojin/Nashor | 비치명타 mana | attack_mana normal/critical 선언형, 실제 crit/RNG/Precision 미검증 |
| 저항 감소 | 있음 | MR30%5s/strongest | mr_shred 공통 값/기간; armor 별도 |
| 지속 피해/치유 감소 | 있음 | 최대 HP 1%/sec fixed-survival 및 expiry | burn_wound 공통 값/기간/출처, multi source/동일 강도 정책 미확정 |
| 피해 타입/대상별 hit/HP | 있음 | 주/인접, 실제 HP loss | profile splash coefficient, 기타 스킬/geometry/retarget 필요 |
| 시간/투사체/발사/시전 | 있음 | 선택적 snapshot/별도 phase | profile 데이터화; actual attack variant/AS 진행/시전 취소 미완 |
| 확률·Precision·crit damage·stack proc | 있음/개별 hook | 미지원 | 공통 RNG/trigger, expected state & confidence |
| conditional role/HP/target/team | 있음/개별 hook | 일부 미지원 | 공통 condition, damage amp/transform/mana source |
| attack/damage stack cap + threshold | 있음/개별 hook | 미지원 | 공통 stack/cap/threshold/status grant |
| healing/shield/incoming damage/kill | 있음 | lethal guard/probe만 | full finite HP, team/retarget 및 effect source |
| attack variants/fixed AS/ammo/manaless/multi-hit/DoT/channel | 후보 있음 | 미지원 또는 일부 연구 | champ profile 유형별 검증 및 진짜 예외 제한 handler |

Historical 24 후보의 다음 표현군: Deathblade/Blue Buff/Adaptive Helm(all-source stat/resource factor, initial mana, role condition), Last Whisper(armor shred), IE/JG(Precision/extra crit damage), Nashor(conditional attack mana), Kraken/Titan(attack or damage stack/cap/threshold), QSS(periodic AS + timed immunity), Giant Slayer(target-role amp), Striker(crit timed stack amp), HoJ(HP conditional stats), Bloodthirster/Sterak/Edge of Night(HP threshold shield/heal/cleanse), Gunblade(ally heal fraction). 현재 7종 외 데이터-only 지원 완료 아님; 모든 아이템 툴팁 숫자를 코드로 하나씩 베끼지 않는다.

## 구현 및 검증

402831b4acf1057e14b6ca340e46f51750d7e55d: mechanism_catalog.json + mechanism_slice.py. 7종 기존 item 효과 data rules로 재표현. 기존 native stat/stack/shred/burn/wound/mana/damage/clock primitives 재사용, 공통 dispatch 하나, strict invalid field/rule reject. champion profile JSON으로 historical 직스 및 같은 스탯/다른 cast timing, same stats/no splash 합성 반례. 신규 합성 item에 2s AP/3s AS/attack mana를 데이터로 조합. 실제 RNG 및 현행 게임은 차단. 기존 oracle의 item별 수식은 독립 회귀 비교 목적으로 남김. CI [run #21](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49746005565), job 153245689620 completed/success, 원본 로그 253719자 확인. 기존 엔진과 추가 adapter의 기능 전체에 대해 외부 구현 정확성이나 전체 테스트 통과를 주장하지 않음.

## 실행 결과 및 해석

| 검증 | 횟수/결과 |
|---|---:|
| 기존 7종 JSON rule migration: 120 multiset + 8 양 화상 아이템 역순, 10/30초 | 256 PASS |
| 동일 능력치, 다른 챔피언 전투 프로필 | 3 PASS |
| 신규 합성 item, 데이터만 등록하여 복수 rule 동작 | 1 PASS |
| 미지원/잘못된 rule·field·interval·stat 차단 | 4 PASS |
| 신규 합계 | 264 PASS |
| 이전 회귀 | 8935 PASS |
| 전체 실행 합계(중복 회귀 포함, 고유 테스트 수 아님) | 9199 PASS |

256 migration cases: actual native engine 피해 로그(시각/target/source/type/HP loss), HP loss·damage_dealt·마나·AP·target burn/wound/shred 상태를 기존 rational oracle과 비교. 7종 catalog에 120 multiset 및 8 burn-order 역순 추가. 400 ordered 전수는 Audit21에서 기존 경로로 수행, 이번 migration에서 전체 400 순열을 각각 실행한 것은 아님.

프로필 실험: 10초, 동일 AD15/기본 AS.7/AP100/마나0/50, 동일 장착(쇼진+대천사+구인수), 동일 피해 계수·저항/HP. slow cast만 cast_action/impact .8→1.6s 변경, no splash는 splash coefficient105→0 변경. 실재 챔피언의 동등 스탯 실측 아님.

| profile | attacks landed | cast impacts | primary DPS | total DPS |
|---|---:|---:|---:|---:|
| historical Ziggs hypothesis | 9 | 2 | 90.061 | 131.221 |
| same stats slow cast synthetic | 7 | 2 | 78.883 | 120.043 |
| same stats no splash synthetic | 9 | 2 | 90.061 | 90.061 |

신규 합성 item: 2초마다 AP10, 3초마다 AS10%, 기본공격 mana3(crit6 정의, 실제 crit 비활성). item별 코드 없이 동일 dispatch, 10초 AP150/AS.91, 공격 적중7/스킬 착탄1, 전체 DPS57.29. 데이터 선언만으로 기존 primitive 조합이 가능함을 실증.

한계: 새 adapter는 좁은 증명 범위(5 rule kinds/6 static stat fields, AP multiplier/periodic AP·AS 등), 허용 규칙의 모든 가능한 수치·복합 순서·기간이 검증된 것은 아니다. 특히 임의 소수 interval의 native float dedup 경계, rule schema type/범위 엄격성 및 immutable nested config, actual crit/Precision, generic AD/mana multiplier, stack cap/HP conditional/유일 제약, 신체 피해 유형/스킬 계수·대상 모델 확장 필요. profile schema는 Scenario의 제한 모델로서 전체 챔피언 행동 프로필 아님. existing oracle은 여전히 historical item-specific 수식으로 독립 회귀에만 사용. 실제 게임 근거/권리/현재 데이터 완성 없이 전역 최적 및 출시 금지. 별도 full upstream suite는 이번 실행하지 않음. main 미병합.
