# 고공속·투사체·공격 진행 외부 구현 탐색 — Audit 20

2026-12-16 KST. 사용자 확정: 외부에서 찾을 수 있는 기능이 있는지를 필수적으로 폭넓게 탐색한 후 구현. 검색어 및 결과는 외부 구현 존재와 채택 판단을 위한 근거이며 현행 게임 규칙을 확정하지 않는다.

## 탐색 범위

기존 external-project-survey를 출발점으로, 영어/한국어/중국어 일반 검색에서 TFT simulator, projectile/windup/attack speed timer/Guinsoo, 롤토체스 공격속도 투사체 구인수, 云顶之弈 攻速 攻击前摇 弹道 羊刀, 범용 discrete event combat/swing timer progress를 탐색. GitHub에서 관련 저장소의 실제 pinned tree 및 파일을 조회. 타 게임 구현도 시간 처리 방법 비교에 한정해서 검토. 신규 발견 후보를 기존 선택에 종속시키지 않음.

| 후보 및 실제 접근 | 확인된 기능과 한계 | 결정 |
|---|---|---|
| calebyhan/tft_rl MIT, bf0ddd3bd54bac6c88439fdde0b13aa8ca189ca5, engine/combat.py 350~363,1070~1173,1490~1570; engine/effects.py guinsoos_stacking_attack_speed 및 _stack_per_interval_value; engine/stats.py; tests/test_combat.py, tests/test_item_effects.py | Native Projectile, 실제 _auto_attack launch/AD snapshot, _advance_projectiles→_land_attack/mana 및 사망 fizzle, 기본 tick attack timer, 5 AS cap, 1초당 copy별 periodic Guinsoo 및 first tick option. 기존 tick timer는 별도 windup/action recovery의 정확 시간 모델과 동일하지 않음. 실제 native functions 재사용 가능 | 직접 재사용; 시간 경계 어댑터만 추가 |
| carsonhu/tftsimulator set19 f04d3276e695eebd4fe7f57f826f0dc1402fb978, timing.py blob 080a9dd2b887cb9adeaa6f87d1d95c4dfb7a97e6, champion.py blob c5f4bf65a10c1839f64c698a2b40a389cfe15303 195~333 | 별도 공격 start/release/flight, launch/hit 자원 정책, cast action/mana lock 및 cast 중 committed launch 처리, 30Hz 시각 및 rhythm. 실제 소스 확인. LICENSE 미확정, 19.1c historical, 자체 게임 가설 | 사실값/설계/후속 비교만; 코드 복제하지 않음 |
| SuriZhang/tft-dps-simulator bb91cc5b62561cf24d9f3424527337b775d6c331, internal/core/systems/autoattack.go blob 992fb0da3237853ff89abede28bf8371d9473e19; autoattack_test.go blob 40fdff216ce51c16a23cc378e5b830515fb01107; items/handlers/guinsoosragebladehandler.go blob 42bf2f0976ab769b57f6ec2c302475138e640123; LICENSE GPLv3 blob f288702d2fa16d3cdf0035b15a9fcbc552cd88e7 | 시작/발사/회복/쿨다운 분리, startup/recovery 공속 비율 스케일, Guinsoo interval event; 발사 즉시 착탄 가정, 해당 test 파일은 주석 처리, 오래된 Set. GPLv3는 실제 라이선스 있으나 프로젝트 라이선스 미결정 | 직접 결합 보류, 비교만 |
| vitalogism/tft-fight-lab 6345e0b8dcdbd9da11128024f95e5d85ee284d0a tree | 관련 Guinsoo 아이콘은 확인, Rust 전투 원본/관련 함수 확인 못함, 라이선스 미확정 | 실행/검증 비교 후보, 직접 재사용 보류 |
| TikaWorld/TFT-simulator 86a867668928cb1d69433d39cefacc1d15bc2a48 src/battle/action/champion.py 78~ | SimPy 공격당 1/AS sleep 후 피해/마나; 별도 flight/recovery 미확인, 버전/권리 미확정 | 직접 재사용 가치 낮음 |
| Avadaa/Teamfight-Tactics-simulator 811b41316cb1886f46d256402f990b2da5436554 champion.py attack() | 과거 세트 타겟/사망/공격 처리, 19.2 timing 및 권리/실행 미검증 | 비교 후보 |
| tacticians-academy/teamfight-simulator a3faa9ec8f278a4a3245ffb17032178f2bc66dad tree | 해당 이름의 attack/projectile 파일 미확인, 이전 버전 연구 기록 유지 | 새 직접 재사용 근거 없음 |
| wowsims/tbc 3301fca59306a747e521274c36e073e69acc7b77 sim/core/attack.go ModifySwingTime | 진행 중 남은 swing 시간을 속도 변화 비율로 조정하는 선례, TFT 규칙 아님 | 향후 진행률 대안 비교; 코드 복제 없음 |
| shuhang-f/TFT_Damage_Lab 1103cfa6a706d22d8eea1a22363c9222c224b62e tree | LICENSE 확인, 관련 timing/attack/projectile 파일명 미확인; 기존 단일 스킬 연구 범위 | 이번 직접 재사용 없음 |

공개 사이트 추가: TFTClimb battle simulator https://www.tftclimb.com/en/tools/tft-battle-simulator 본문 직접 조회(19.1 표기와 Set18 selector 혼재, 스킬 수치 추정 및 특성 단순화 공개). 실제 코드/19.2 정확도 미확인, 비교용. 중국어 TFTips https://tftips.app/zh/specs/battle 및 SIMTFT https://simtft.com/simulator.html 검색 결과 신규 후보(소스/정확도 미확인). TFTraits, 기존 Wiki/공식 패치 안내도 검색되었으나 구버전 정보와 실제 Set19 동작을 혼합하지 않음.

## 데이터 및 결정

Carson 역사적 build blob 013c3d134eb6b6c71a90958c893c56211c4ba634 DA_GuinsoosRageblade 직접 재파싱: BaseAS 1.1(표시10%), AP0.1(표시10%), ASCounter7, 초당 7% 누적. Raw data와 Audit17 Little Buddy Bot 19.2 보조 표 일치; 19.2 live/build/hotfix/실측은 미확정. 주기 및 최초 1초 적용은 툴팁과 기존 MIT 옵션을 연결한 연구 가설. 공격 진행률 재평가, 정확 AS cap, actor recovery의 실제 스케일, 시전 중 launch 취소/유지 및 mana launch/hit 차이는 실게임 검증 필요.

채택: 기존 MIT의 실제 launch/projectile queue/landing 및 Guinsoo hook을 유지. 별도의 공격 행동 수명과 비행 완료 시각을 기존 Fraction clock에서 독립 처리하는 작은 선택적 연구 경로. 기준 AS에서 기존 .17+.43=.60초 actor phase, attack-start AS 비율로 스케일, 비행은 독립. 이것은 근거에서 착안한 명시적 대안으로 현행 TFT 확정값이 아님. 기존 기준 모델을 폐기하지 않음. 공격 진행 중 AS 변화는 다음 공격 시작에 반영하는 snapshot 가설만 이번 범위. 고공속에서 .2초로 recovery를 임의 변경한 이전 우회와 구분. 실제 projectile fizzle primitive를 재사용하되 유한 HP retarget는 아직 별도. 테스트 증거는 Audit 20 보고서 및 실제 CI 참조.

한계: 모든 공개 프로젝트 및 상용 비공개 구현의 완전 탐색은 아님. 일부 신규 후보는 검색/트리 수준이며 실제 실행하지 않음. 이번 선정은 기존 Python MIT core와 즉시 통합 가능성 및 라이선스 측면에서 근거가 강한 후보에 대한 제한 연구 결정이며 최종 제품 기술 스택 확정 아님.

## Audit 21 후속 탐색 — 진행 중 AS 및 전수 탐색

2026-12-16 KST. Audit20에서 검토한 후보를 바탕으로 신규 공백(진행 중 공속 변화, 후보 전수 탐색)에 집중. 한국어/영어/중국어 일반 검색, 공개 서비스 본문, GitHub 실제 구현 재확인, 다른 게임의 가속 스케줄러 선례를 조사했다.

- TFTraits https://tftraits.com/ 실제 홈페이지 DPS Calculator 설명 확인: 아이템 단독 성능 상위 12종으로 조합 탐색을 제한한다고 명시한다. 대상/시간/특성/피해 그래프 등 UX 벤치마크로 유용하나, 우리 전수 탐색 요건에는 그 후보 필터를 도입하지 않는다. 단독 아이템 순위로 시너지 후보를 제거하지 않는 기존 loadout_search 재사용. 실제 내부 코드/실행/권리 미확인.
- TFTClimb https://www.tftclimb.com/en/tools/tft-dps-calculator?c=xayah 실제 본문 확인: 최대 네 빌드, 각 24회 평균, 누락 능력치 추정 및 19.1 표시. 붉은 버프 amp6% 표기(기존 19.1c 원시 근거/19.2 보조 표의 3%와 불일치). 기능 비교에 사용하되 직접 수치/최적화/정확도 기준으로 채택하지 않음.
- Cookpit https://cookpit.app/mechanic/attack-speed/ 실제 본문 Set18: bonus AS 합산, 기본 AS 곱, 5.00 상한 및 준비/쿨다운 단계 스케일 설명. 원문이 일반 LoL wiki에도 의존하고 있어 실제 Set19 진행 중 변경 동작 증명이 아님.
- TopMeta https://topmeta.gg/en/tables/combat/ 실제 본문: 5.0 cap, 합산 AS, 마나/치명타 개요. 제목 Set19지만 본문에 Set18 언급 혼재; 최신 규칙 정본으로 사용하지 않음.
- TFTraits https://tftraits.com/champions/jinx 실제 본문: 챔피언별 준비/회복 구간을 모델링한 사례. AS가 시전 간격/효과에 미치는 설명이 있으나 직스 진행 중 AS 규칙 증거 아님.
- TFTips 중국어 페이지 https://tftips.app/zh/specs/battle 검색 색인 확인, 직접 접근 실패. LoL TFT wiki attack speed 검색 결과 직접 접근 실패. 한국어 구인수 변경 분석은 과거 Set14 사례, 19.2 규칙으로 채택하지 않음.
- SimulationCraft https://github.com/simulationcraft/simc/blob/HEAD/engine/action/attack.cpp 실제 GitHub 파일 조회, blob 05052a98f1062ee42ff52c1bc9d77f81721c4282, attack_t::reschedule_auto_attack에서 이미 진행 중인 공격의 잔여 시간을 속도 변화 비율에 따라 갱신하고 이벤트를 재예약하는 구현 확인. COPYING blob 94a9ed024d3859793618152ea559a168bbcbb5e2 GPLv3. 이전 WoWSims 사례와 함께 기술 선례, TFT 실제 규칙이나 직접 재사용 근거가 아님. 외부 코드를 복사하지 않음.
- Riot 공식 19.2 https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-2/ 본문 재확인: 내셔 AS10→15% 명시. 후속 치명타 연구의 변경 근거이며 현 audit의 역사적 아이템 풀에는 미적용.

판단: 일곱 아이템 전수는 신규 엔진 구현이 아니라 기존 검증된 ordered loadouts/ProjectileClock/finite-HP reference의 범위 확장. 새로운 공속 진행 처리에는 현행 TFT 확정 근거가 부족해 기존 시작 시 snapshot 가설을 유지. 진행률 보존 대안은 이전에 검토한 다른 게임의 기술 원리와 일반 구간 적분에 기초한 독립 유리수 oracle로만 비교, 실제 engine port 및 채택은 보류한다. 실제 game 규칙을 새로 확정할 수 있는 자료는 확보하지 못했다. 외부 도구의 정확도·라이선스·실행을 이번 조사에서 전체 인증한 것은 아니다.
