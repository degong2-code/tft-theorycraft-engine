# 핵심 엔진 감사 08 — 직스 역사적 타임라인 기준 모델과 기존 엔진 비교

2026-12-16 KST. 실제 직스의 과거 수치를 제한적인 연구 모델에 연결하여 공격 시작/발사/적중/후딜레이/마나/시전/스킬 착탄을 분리하였다. 전체 19.1c 또는 19.2 게임 재현은 아니다.

## 1. 새 근거 및 해석

직스 증거표 갱신 commit 2b6d1a63d968331b2de7cb003e892e83ee8f7e8c.
- Carson pinned f04d3276e695eebd4fe7f57f826f0dc1402fb978, build rls-19.1.0.6110175.Set19.Shipping.live.json (blob 013c3d134eb6b6c71a90958c893c56211c4ba634) champion.chronos 직접 조회. 공격 launch .4s/unlock .7s/length 1.001s; cast unlock .779s, bomb spawn .3183s, speed 1900(source units). timing 집계 .8s mana lock, .8333s action lock. 30Hz 올림이 .779→.8의 가능한 설명이나 원인 검증은 별도. set19champs.py Ziggs 209행부터 및 champion.py 279~333 원문을 조회: 거리 기반 bomb flight와 공속 기반 cast speed, 별도 action/mana lock, 공격 취소 정책. 코드/데이터 원본 미복제.
- TFTraits https://tftraits.com/champions/ziggs 검색 색인에서 historical 2성 AD15/AP100, AS.70, 시작/최대 마나 0/50, 공격당 10, 시작→적중 .57s, 적중→행동 가능 .43s, 첫 cast 6.71s, .8s lock 확인. 직접 open 실패. 이 정보는 외부 계산 모델이며 실제 게임 관측 아님. 이전 passive56과 active235도 표시. .57은 비행 시간만을 의미하지 않음.
- TFT Flow https://tftflow.com/champions/set19/ziggs 검색 색인에는 .78s lock 및 .8→.4s cast AS 의존. TFTraits의 고정 .8s 설명과 차이. distance/AS/lock 정의 및 원천 빌드 검증 필요.
- Riot https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-2/ 공개 2026-12-15 19 UTC 및 https://lolchess.gg/guide/patch-notes/506 의 19.2 passive 37/56/84→33/50/75 재확인. 같은 노트 계보이며 독립 실측 아님.

## 2. 독립 시간 기준 모델

research/experiments/champion_timing_reference.py (최종 commit 9525063e63ad63e69c4c518ed9b0fbf368fb85dd). Fraction 시각 사용. 정지 단일 대상, 무치명타/방어0/무장착/무특성/마나 재생 없음. 2성 historical AD15+passive56, active235. 공격 주기 10/7, windup .4/flight .17 분해는 가정, 합계 .57은 외부 설명. recovery .43, cast action/lock .8, cast hit delay .8은 별도 가정(실제 bomb spawn 및 착탄과 일치 입증 없음). 첫 공격 t=0. 마나가 찬 후 후딜레이가 끝난 시점에 시전, 남은 공격 주기 취소, overflow 보존. 초과 시간이 남은 queued cast hit은 시전 수와 별도 집계. 겹치는 공격 주기/동적 공속/타겟 죽음 등은 범위 밖. 정확한 게임 규칙이 아니라 비교 기준.

최초 시전의 독립 계산: 4*(10/7)+.57+.43=47/7=6.7142857s. 외부 TFTraits 공개 6.71과 소수 둘째 자리 일치. 모델의 공개 조건 재현이며 독립 실제 게임 검증 아님. 즉시 시전 가설 6.2842857s.

| 기간 | historical hits | cast 시작/착탄 | historical DPS | 19.2 공개 passive 변경만 적용 DPS | recovery 제거 가설 DPS |
|---:|---:|---:|---:|---:|---:|
| 10 | 7 | 1/1 | 73.2 | 69.0 | 73.2 |
| 20 | 14 | 2/2 | 73.2 | 69.0 | 73.2 |
| 30 | 20 | 4/3 | 70.833333 | 66.833333 | 81.033333 |

30초에서 단지 시전 가능 시점을 .43 앞당기는 가설이 21회 공격/4회 착탄을 발생시켜 기준 대비 +10.2 DPS(+14.4%). 실제 TFT DPS나 nerf 영향 확정 아님. 이는 정확한 타이밍이 최적화 순위에 영향을 줄 수 있다는 모델 반례. 19.2 열은 이전 기본값에 공개된 passive 변화만 적용한 counterfactual이며 패치 전체를 대표하지 않음.

7개 독립 unit tests: 첫 5타/시전 손계산, 공개 변경만 반영, horizon 바로 이전/동일 착탄, unlock 이후 착탄, overflow/lock, timing alternative 및 범위 차단, 종료 이후 피해 제외. 첫 CI #9 run 49719013241에서 테스트가 정수 duration=9를 넘겨 명시적 Fraction 계약 위반으로 실패. F(9) 수정 후 #10 전부 PASS.

## 3. 기존 MIT 엔진 실측 대조

research/experiments/upstream_timing_audit.py (fc504621da9ff760098523f0ef2a1fb443dd3e6b). pinned tft_rl bf0ddd3bd54bac6c88439fdde0b13aa8ca189ca5, 실제 upstream combat/registry/hook/UnitInstance/schedule_effect 재사용. 이전 historical fixture를 인위적으로 변형한 고정 모델, 거리 1칸, 10/30초, tick .05/.01, no crit/resist. legacy 발사기: projectile flight .17 가정(거리/설정속도), 별도 시작 windup 없음. 일반 cast 즉시 피해 vs schedule_effect(.8) + StatusEffect(disarm=.8) 대조. 실제 공격 및 캐스팅 시작 시각, 패시브/스킬 피해 수, HP 감소와 독립 산식 71*hits+235*cast_hits 검증. 단일 대상 살아 있는 제한 시나리오에서 지연 callback 사용, general lifetime/cancellation 구현 아님.

| 기간 | tick | legacy 첫 cast | legacy 즉시 DPS | 지연+disarm DPS | 독립 기준 DPS |
|---:|---:|---:|---:|---:|---:|
| 10 | .05 | 7.45 | 66.1 | 66.1 | 73.2 |
| 10 | .01 | 7.32 | 66.1 | 66.1 | 73.2 |
| 30 | .05 | 7.45 | 78.666667 | 66.1 | 70.833333 |
| 30 | .01 | 7.32 | 78.666667 | 68.466667 | 70.833333 |

실행 8회 모두 independent damage assertions PASS. 첫 cast 시점은 지연/즉시 양쪽 동일. .01초로 tick을 줄여도 +.605714s 차이 유지. 30초 legacy 20타/4착탄, delayed .05 18타/3착탄, delayed .01 19타/3착탄, reference 20타/3착탄. 기존 엔진의 능력치/효과/피해처리 재사용 가능성과 타이밍 적합성을 분리한다. 단순히 tick을 줄이거나 스킬 피해를 지연하는 것만으로 독립 기준 타임라인에 일치하지 않음을 관측. 기준 자체도 가설이므로 어느 값이 게임 정답인지 확정 불가.

[Research probes #10](https://github.com/degong2-code/tft-theorycraft-engine/actions/runs/49719079345), HEAD 9525063e63ad63e69c4c518ed9b0fbf368fb85dd, completed/success. data-probe 153157983016 로그에 7개 test 및 3조건 결과, upstream-combat 153157983509 로그에 83 upstream PASS 및 TIMING_AUDIT 8회 PASS. 동일 upstream test 반복을 새로운 고유 테스트로 집계하지 않는다.

## 4. 개발 결정

- 현재 legacy combat loop를 그대로 대표 챔피언의 정확한 clock으로 채택하지 않는다. engine/combat.py의 _progress_attack/ _auto_attack/ _act 및 schedule_effect를 실제 읽고 시간 모델 차이를 확인. 능력치/피해/효과는 기존 재사용, 시간 계약(attack start/launch/hit/recovery, cast start/spawn/impact, action/mana locks, cancellation, distance, tick boundary)을 별도 명시적으로 연결하는 작은 adapter 또는 upstream 확장 실험 우선. 기존 전체 엔진 폐기나 새 제품 스택 확정 아님.
- 다음: 실제 정상 원천 또는 수동 관측 확보, 공격 주기와 공속별 release/lock scaling/거리별 projectile flight, raw vs rounded time 교차 검증. 동일 기준으로 검증된 adapter의 실제 timeline 일치 테스트. 무장착 모델 정확성 및 실제 아이템 근거 확보 후 제한 최적화. 데이터/권리/현행 게임 관측 미해결. 연구 결과로 실제 추천 또는 출시 금지.
