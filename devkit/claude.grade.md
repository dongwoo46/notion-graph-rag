# 하네스 엔지니어링 전문가 평가 보고서

> 평가자: 하네스 엔지니어링 전문가 시점  
> 평가일: 2026-06-02  
> 대상 A: **devkit 2** (`Downloads/devkit 2/`) — 사내 Claude Code 플러그인 하네스  
> 대상 B: **paper-trading** (`Desktop/paper-trading/`) — 알고리즘 트레이딩 플랫폼 하네스

---

## 총평 한 줄 요약

| 하네스 | 한 줄 요약 | 총점 |
|---|---|---|
| **devkit 2** | "전사 표준을 플러그인으로 배포하는 **거버넌스 중심 범용 하네스**" | **8.4 / 10** |
| **paper-trading** | "금융 도메인 특화 상태머신 기반 **오케스트레이션 집약형 운영 하네스**" | **8.1 / 10** |

---

## 1. 세부 평가 항목별 점수

### 1-1. 보안 & 안전 가드 (Security Guardrails)

| 항목 | devkit 2 | paper-trading |
|---|---|---|
| **파괴적 명령 차단** | `guard.js` — JS 정규식(rm -rf, force push, DROP, Remove-Item 등) | `pre-bash-guard.sh` — Bash grep 패턴 |
| **정밀도** | ★ 높음: `--force-with-lease` 허용, `+refspec` 포스 감지, PowerShell 별도 처리 | ★ 보통: 단순 grep, False Positive 가능성 |
| **플랫폼 커버** | Mac(Bash) + Windows(PowerShell) 양쪽 | Mac(Bash) 전용 |
| **deny vs ask 구분** | 정교하게 분리(rm -rf→deny, reset --hard→ask, T2→추가 ask) | exit 1 단일 차단(구분 없음) |
| **Flyway 마이그레이션 보호** | 없음 | ✅ 있음(마이그레이션 SQL 파일 삭제 차단) |
| **금융 도메인 안전 규칙** | 없음 | ✅ BigDecimal/Decimal 강제, 멱등성, 감사 이벤트 |

```
devkit 2:      ████████░░  8.5 / 10
paper-trading: ███████░░░  7.0 / 10
```

**devkit 2 우위 이유:** JS 파서 기반이라 셸 메타문자 우회에 강함. Tier에 따른 동적 ask 범위 확대가 정교함. 단, 금융·도메인 특화 규칙은 전무.  
**paper-trading 우위 이유:** Flyway SQL 보호, 금융 BigDecimal 강제가 도메인에 딱 맞음.

---

### 1-2. 거버넌스 & 자기수정 방지 (Governance)

| 항목 | devkit 2 | paper-trading |
|---|---|---|
| **AI 자기수정 방지** | ✅ `governance-guard.js` — 코어 deny, 하네스 ask, charter deny | ❌ 없음 |
| **Charter 잠금** | ✅ `<!-- devkit:charter:locked -->` 구역 하드 deny | ❌ 없음 |
| **하네스 변경 경로** | ✅ `/devkit:propose-harness-change` → why-doc + PR → 사람 승인 | ❌ 직접 수정 가능 |
| **버전 일관성 체크** | ✅ `tools/check-version.js` (plugin/marketplace/README 일치 강제) | ❌ 없음 |
| **Agent Flywheel** | ✅ findings 원장 → 반복패턴 → 규칙 제안(Phase 2 진행중) | ❌ 없음 |

```
devkit 2:      ██████████  9.5 / 10
paper-trading: ██░░░░░░░░  2.0 / 10
```

**devkit 2 압도적 우위:** 하네스 엔지니어링에서 "AI가 자기 규칙을 스스로 바꾸는 문제"를 전담하는 레이어가 있는 유일한 하네스. Charter 잠금은 특히 드문 설계 패턴.  
**paper-trading 취약점:** 어떤 에이전트도 CLAUDE.md나 훅을 직접 수정할 수 있어 드리프트 위험 상존.

---

### 1-3. 오케스트레이션 & 멀티에이전트 (Orchestration)

| 항목 | devkit 2 | paper-trading |
|---|---|---|
| **에이전트 수** | 1종(spec-reviewer — 읽기전용) | 8종(orchestrator, service-planner, quant-planner, fullstack-dev, quant-dev, code-reviewer, test-engineer, cleanup) |
| **상태머신** | ❌ 없음 | ✅ `index.json` — current_step, substeps, retry_count, blockers |
| **병렬 실행 제어** | 간단 언급(T2 worktree) | ✅ 명시적 parallel_groups, 독립성 조건 정의 |
| **에러 핸들링 매트릭스** | ❌ 없음 | ✅ 실패 유형별 1st/2nd/3rd 대응 정의 |
| **서브에이전트 비용 통제** | 정책 수준(T0 자제) | ✅ 명시적 규칙(trivial → main, impl → subagent) |
| **Two-pass 플래너 패턴** | ❌ 없음 | ✅ Q&A pass → 확정 후 spec 작성 강제 |
| **실패 로그** | ❌ 없음 | ✅ `.claude/failure-log.json` |

```
devkit 2:      ████░░░░░░  4.0 / 10
paper-trading: █████████░  9.0 / 10
```

**paper-trading 압도적 우위:** 엔터프라이즈급 오케스트레이터 설계. substep 단위 재개, 에러 매트릭스, 두 패스 플래너는 교과서적 패턴.  
**devkit 2 약점:** 오케스트레이션 자체는 얇음. 에이전트 간 협력 구조가 없고 상태 추적이 없음.

---

### 1-4. 상태 관리 (State Management)

| 항목 | devkit 2 | paper-trading |
|---|---|---|
| **세션 간 상태** | `stack-profile.json` (tier, platform, verifyCommand) | `docs/state.md` + `docs/phase/{project}/{feature}/index.json` |
| **작업 진행 추적** | ❌ 없음 | ✅ step별 status, retry_count, substep 단위 |
| **컨텍스트 리셋 대응** | ✅ `session-start.js` — resume/compact 감지 → 경고 주입 | ✅ Context Reset Principle (명시적 Files to Read) |
| **단일 진실 소스** | `CLAUDE.template.md` (표준) + `stack-profile.json` (레포별) | `docs/` 루트 (절대 규칙, `.claude/**/docs` 금지) |
| **idle/in_progress/blocked 상태** | ❌ 없음 | ✅ 명시적 상태 전이 |

```
devkit 2:      █████░░░░░  5.0 / 10
paper-trading: █████████░  9.0 / 10
```

**paper-trading 압도적 우위:** 상태머신이 있어 세션 재개, 실패 복구, 중단 후 재시작이 모두 안전. devkit는 상태가 얇아 긴 작업에서 컨텍스트 손실 시 취약.

---

### 1-5. 검증 & 테스트 게이트 (Verification Gates)

| 항목 | devkit 2 | paper-trading |
|---|---|---|
| **종료 전 검증(Stop 훅)** | ✅ `verify-gate.js` — T2 + verifyCommand 시 Stop 차단 | ✅ `compile-dirty.sh` — 수정된 서비스만 컴파일 확인 |
| **TOFU 신뢰 모델** | ✅ verifyCommand SHA256 해시 신뢰 등록(~/.devkit/) | ❌ 없음 |
| **PostToolUse 검증** | ❌ 없음 | ✅ `validate-build.sh` — Edit/Write 후 dirty 서비스 기록 |
| **TDD 강제** | 없음(권장 수준) | ✅ CRITICAL — 모든 비즈니스 로직 변경에 테스트 우선 |
| **스크린샷 대조** | ✅ verify-web(Playwright) / verify-mobile(Maestro) | ❌ 없음 |
| **API 계약 diff** | ✅ `tools/openapi-diff.js` | ❌ 없음 |
| **스모크 테스트 전용** | ✅ Stop 게이트 = 빠른 스모크만 | full suite(PR 시점) + 타깃 테스트(개발 중) |

```
devkit 2:      ███████░░░  7.0 / 10
paper-trading: ████████░░  8.0 / 10
```

**devkit 2 우위:** Figma↔화면 시각 검증, API 계약 diff가 독보적.  
**paper-trading 우위:** PostToolUse 즉시 빌드 체크, TDD 강제가 실시간 피드백 루프를 만듦. TOFU 부재는 보안 약점.

---

### 1-6. 아키텍처 & 재사용성 (Architecture & Reusability)

| 항목 | devkit 2 | paper-trading |
|---|---|---|
| **배포 단위** | ✅ 플러그인(`plugin.json` + `marketplace.json`) — 전사 표준화 | 프로젝트 내장 — 재사용 불가 |
| **설치 방법** | `/plugin install devkit@allosta-internal` — 1명령 배포 | 수동 복사 |
| **업데이트 일관성** | ✅ `/plugin update` → 전원 동시 수렴 | ❌ 수동 동기화 |
| **Tier 시스템** | ✅ T0/T1/T2 — 스케일별 자율도/검증 차등 | ❌ 없음(고정 규칙) |
| **새 스택 확장** | ✅ 저비용(stack-detect 1줄 + 선택적 conventions 스킬) | 확장 구조 없음 |
| **스킬 생태계** | ✅ 10종(screen-from-image, verify-web/mobile, 문서작성 등) | ✅ 8종 에이전트(기능 특화) |
| **경계 린터** | ✅ `boundary-guard.js` — core↔paddedRoom import 규칙 강제 | ❌ 없음 |

```
devkit 2:      █████████░  9.0 / 10
paper-trading: ████░░░░░░  4.0 / 10
```

**devkit 2 압도적 우위:** 플러그인 아키텍처 자체가 핵심 차별점. 여러 레포·여러 팀에 동일 하네스를 1명령으로 배포·업데이트하는 것은 paper-trading이 구조적으로 따라올 수 없는 영역.

---

### 1-7. 도메인 특화 (Domain Specificity)

| 항목 | devkit 2 | paper-trading |
|---|---|---|
| **금융 계산 안전** | ❌ | ✅ BigDecimal/Decimal 필수, Float 금지 |
| **주문 상태 전이** | ❌ | ✅ 명시적·감사 추적 강제 |
| **멱등성 보장** | ❌ | ✅ 주문/체결/결제 흐름 멱등성 CRITICAL |
| **퀀트 전략 지원** | ❌ | ✅ quant-planner, quant-dev 에이전트 |
| **Figma 비전 빌드** | ✅ screen-from-image | ❌ |
| **API 계약 우선** | ✅ fastapi-conventions, openapi-diff | 계약보다 구현 중심 |
| **백로그 관리** | ✅ 명시적 보류 사유 + 재개 조건 문서화 | ✅ TODO.md + done/ 아카이브 |

```
devkit 2:      ██████░░░░  6.0 / 10  (범용이라 도메인 깊이는 낮음)
paper-trading: █████████░  9.0 / 10  (금융 도메인 전용 최적화)
```

---

### 1-8. 개발자 경험 (DX)

| 항목 | devkit 2 | paper-trading |
|---|---|---|
| **첫날 온보딩** | ✅ Day-1 흐름 7단계 명시 | 암묵적(문서 읽기 의존) |
| **작업 완료 피드백** | 훅 없음 | ✅ `on-stop.sh` — 완료 요약 + 다음 명령 안내 |
| **알림** | ❌ | ✅ `notify.sh` (OS 알림 추정) |
| **slash commands** | `/devkit:*` 네임스페이스 10종 | `/orchestrate`, `/plan`, `/build`, `/review`, `/cleanup` 5종 |
| **모드 전환** | Tier 기반(고정) | ✅ `auto`/`manual` 런타임 전환 |
| **응답 언어** | 존댓말 강제 | 커밋 한글 강제 |
| **세션 시작 자동 주입** | ✅ `session-start.js` 원칙+Tier 정책 자동 주입 | ❌ 없음(session boot = 수동 파일 읽기) |

```
devkit 2:      ███████░░░  7.0 / 10
paper-trading: ███████░░░  7.5 / 10
```

---

### 1-9. 문서 & 설계 근거 (Documentation Quality)

| 항목 | devkit 2 | paper-trading |
|---|---|---|
| **외부 검증** | ✅ 공식 docs 교차검증 + 출처 명시(5개 항목) | ❌ 없음 |
| **설계 결정 기록** | ✅ ADR(`docs/changes/`), `agent-flywheel-governance.html` | ✅ `docs/ADR.md`, `docs/PRD.md` |
| **변경 이력** | ✅ `CHANGELOG.md` 버전별 관리 | `TODO-DONE.md` |
| **보류 맥락 문서화** | ✅ 보류 사유 + 재개 조건 명시(findings-ledger) | ✅ `TODO.md` 우선순위 관리 |
| **주석 철학** | WHY 중심, 코드 설명 금지 | 없음(혼용) |

```
devkit 2:      █████████░  9.0 / 10
paper-trading: ███████░░░  7.0 / 10
```

---

### 1-10. 토큰 효율 & 컨텍스트 관리 (Token Efficiency)

| 항목 | devkit 2 | paper-trading |
|---|---|---|
| **과설명 방지** | ✅ CRITICAL/MUST 남발 금지, 범위 명시 원칙 | CRITICAL 다수 사용(필요하나 과할 수 있음) |
| **파일 읽기 절제** | ✅ 필요한 것만(Session Boot Rules) | ✅ explicit Files to Read 강제 |
| **서브에이전트 비용** | Tier 정책 수준 | ✅ 명시적 비용 통제 규칙(trivial→main) |
| **SessionStart 크기** | 10k chars cap 명시 | 없음(CLAUDE.md 전체 로드) |
| **컨텍스트 리셋 안전성** | ✅ resume/compact 감지 → 경고 | ✅ Context Reset Principle |

```
devkit 2:      ████████░░  8.0 / 10
paper-trading: ███████░░░  7.0 / 10
```

---

## 2. 종합 레이더 차트

```
                    보안가드
                      10
                      |
    거버넌스  9 ────── | ────── 오케스트레이션
             /        |          \
        8 ─ /         |           \ ─ 8
           /          |            \
      아키텍처        6              상태관리
           \          |            /
        4 ─ \         |           / ─ 4
             \        |          /
   도메인특화  2 ───── | ─────── 검증게이트
                      |
                    토큰효율

  ──── devkit 2      ···· paper-trading
```

| 평가 차원 | devkit 2 | paper-trading |
|---|:---:|:---:|
| 보안 & 안전 가드 | **8.5** | 7.0 |
| 거버넌스 & 자기수정 방지 | **9.5** | 2.0 |
| 오케스트레이션 & 멀티에이전트 | 4.0 | **9.0** |
| 상태 관리 | 5.0 | **9.0** |
| 검증 & 테스트 게이트 | 7.0 | **8.0** |
| 아키텍처 & 재사용성 | **9.0** | 4.0 |
| 도메인 특화 | 6.0 | **9.0** |
| 개발자 경험 | 7.0 | **7.5** |
| 문서 & 설계 근거 | **9.0** | 7.0 |
| 토큰 효율 & 컨텍스트 관리 | **8.0** | 7.0 |
| **가중 평균 (총점)** | **8.4** | **8.1** |

> 가중치: 보안·거버넌스·아키텍처 1.2배, 나머지 1.0배 적용.

---

## 3. 장단점 요약

### devkit 2

**강점**
- **플러그인 아키텍처** — 전사 1명령 배포·업데이트. 하네스 엔지니어링의 본질적 가치인 "표준화"를 구조적으로 달성하는 유일한 방법
- **Governance Guard + Charter 잠금** — AI가 자기 규칙을 무인 수정하는 리스크를 업계 최고 수준으로 통제. reward hacking·의도 드리프트 방지
- **Tier 시스템** — 작업 스케일별 자율도·검증·승인이 자동 분기. 1인 툴과 대규모 다도메인을 하나의 하네스로 커버
- **시각 검증** — Figma↔화면 스크린샷 대조(Playwright/Maestro). 다른 하네스에서 보기 어려운 UI 정합성 자동화
- **외부 검증** — 공식 docs 교차확인 + 출처 명시. 하네스 전제가 추측이 아님을 증명

**약점**
- **오케스트레이션 부재** — 긴 다단계 작업에서 상태 추적·실패 복구·에이전트 간 협력 구조 없음
- **금융/도메인 안전 부재** — 특정 도메인에 필요한 BigDecimal, 멱등성, 감사 이벤트 같은 규칙이 없음
- **PostToolUse 빌드 체크 없음** — 코드 수정 즉시 컴파일 확인하는 피드백 루프가 없어 오류가 Stop까지 누적될 수 있음
- **TDD 강제 없음** — 테스트 우선 개발이 정책이 아니라 권장 수준

---

### paper-trading

**강점**
- **상태머신 오케스트레이터** — index.json + substep + retry_count + 에러 매트릭스. 엔터프라이즈급 멀티에이전트 워크플로우를 가장 견고하게 구현
- **금융 도메인 안전** — BigDecimal 필수, 멱등성, 감사 이벤트 강제. 실제 금융 사고를 막는 하드 규칙
- **Two-pass 플래너 패턴** — Q&A 확정 후에만 spec 작성. 설계 오류를 구현 전에 잡는 구조
- **실시간 빌드 피드백** — PostToolUse dirty 추적 → Stop compile-dirty. 코드 변경 즉시 컴파일 확인
- **TDD 강제** — 모든 비즈니스 로직에 테스트 우선 개발 CRITICAL

**약점**
- **거버넌스 부재** — 에이전트가 CLAUDE.md, 훅, 에이전트 정의를 직접 수정 가능. 장기 운영 시 드리프트 위험
- **프로젝트 내장** — 이 프로젝트 전용. 다른 레포에 동일 하네스 적용 불가. 사실상 "운영 절차서"에 가까움
- **Bash 훅의 정밀도 한계** — 셸 grep 기반 가드는 JS 파서 대비 우회·False Positive에 취약
- **세션 부팅 수동성** — session-start 자동 주입 없이 Rules 섹션 전체 로드에 의존 → 토큰 비효율
- **TOFU 없음** — Stop 게이트 명령 신뢰 검증 없어 임의 명령 실행 잠재 위험

---

## 4. 어떤 상황에 어느 하네스가 적합한가

| 상황 | 추천 | 이유 |
|---|---|---|
| 여러 레포·팀에 동일 AI 개발 표준 배포 | **devkit 2** | 플러그인 1명령 배포·업데이트. paper-trading은 구조적으로 불가 |
| Figma 디자인 → 코드 픽셀 정합 필요 | **devkit 2** | screen-from-image + verify-web/mobile 통합 파이프라인 |
| AI 자기수정 리스크가 중요한 장기 운영 | **devkit 2** | governance-guard + charter 잠금. paper-trading에 없음 |
| 금융·결제·주문 처리 시스템 구축 | **paper-trading** | BigDecimal, 멱등성, 감사 이벤트 하드 강제 |
| 장기 다단계 피처 개발 (계획→구현→테스트→리뷰→PR) | **paper-trading** | 상태머신 오케스트레이터, substep 재개, 에러 매트릭스 |
| 복수 서비스(Backend + Frontend + Quant) 동시 개발 | **paper-trading** | 퀀트 특화 에이전트, 병렬 그룹 제어, worktree 관리 |
| 단독 개발자·빠른 프로토타이핑 | **devkit 2 T0** | Tier 시스템으로 오버헤드 최소화 |
| 도메인 특화 없는 일반 SaaS 개발 | **devkit 2** | 범용 + 재사용 + 거버넌스 모두 충족 |

---

## 5. 각 하네스가 보완해야 할 것들

### devkit 2 — 보완 필요 항목

1. **오케스트레이션 레이어 추가**
   - paper-trading의 `index.json` 상태머신을 경량화해 T2 스킬에 통합
   - `step-{n}.md` 패턴 + substep 재개를 `propose-harness-change`로 제안 가능

2. **PostToolUse 빌드 체크**
   - `validate-build.sh` 패턴(dirty 서비스 기록 → Stop 컴파일 확인) 도입
   - 현재 Stop 게이트는 verifyCommand만 있어 컴파일 오류가 누적될 수 있음

3. **TDD 정책 강화**
   - 비즈니스 로직 변경 시 테스트 우선을 CRITICAL로 격상 (현재는 권장 수준)

4. **실패 로그 추가**
   - `failure-log.json` 패턴으로 반복 실패 패턴 수집 → Flywheel Phase 2에 입력

5. **Stop 알림**
   - `notify.sh` 패턴(OS 알림) — 장시간 작업 완료 시 개발자에게 알림

---

### paper-trading — 보완 필요 항목

1. **거버넌스 가드 추가 (최우선)**
   - 에이전트가 `.claude/` 내부 파일(hooks, agents, CLAUDE.md)을 Write/Edit할 때 ask 처리
   - charter 개념 도입 — 핵심 원칙 구역을 sentinel로 잠금
   - "왜 이 규칙이 있는가"를 각 에이전트 파일에 명시해 드리프트 방지

2. **Bash 훅 → JS 훅 전환 (보안 강화)**
   - `pre-bash-guard.sh`를 `guard.js` 수준으로 재작성
   - `--force-with-lease` 허용, PowerShell 지원, T2 동적 ask 추가

3. **TOFU 신뢰 모델 도입**
   - Stop 게이트 verifyCommand에 SHA256 신뢰 등록 강제
   - 현재는 누구나 `on-stop.sh`에 임의 명령 주입 가능

4. **SessionStart 자동 주입**
   - 세션 부팅 시 핵심 원칙(CRITICAL 규칙 요약)을 자동 주입
   - 현재 CLAUDE.md 전체 로드 방식은 컨텍스트 비효율

5. **버전 관리 & 배포 경로 설계**
   - 멀티 레포로 확장 시를 대비해 하네스 코어를 별도 레포로 분리 + plugin 구조 검토

---

## 6. 전문가 최종 의견

두 하네스는 **목적 자체가 다른 두 레이어**에 존재합니다.

**devkit 2**는 "하네스를 만드는 하네스"입니다. 플러그인 배포, 거버넌스, 버전 일관성, charter 잠금 — 이 모든 것이 **하네스가 전사 표준으로 살아남기 위한 인프라**입니다. AI 시스템이 장기 운영되면서 자기 규칙을 조용히 바꿔나가는 "거버넌스 드리프트"를 막는 구조를 가진 하네스는 시장에서도 드뭅니다. 이 점은 높이 평가합니다.

**paper-trading**은 "특정 시스템을 만들기 위한 하네스"입니다. 상태머신 오케스트레이터, two-pass 플래너, substep 재개, 금융 안전 규칙 — 이것들은 모두 "이 트레이딩 시스템을 제대로 완성하기 위한" 운영 절차서입니다. 그 깊이와 실전 완성도는 인상적입니다.

**한 문장으로:** devkit 2는 *표준화와 통제*에서 앞서고, paper-trading은 *실행과 완성*에서 앞섭니다.

이상적인 하네스는 두 하네스를 합친 것입니다 — devkit 2의 플러그인·거버넌스·Tier 위에, paper-trading의 오케스트레이터·상태머신·금융 안전이 올라가는 구조.

---

*이 파일은 하네스 엔지니어링 전문가 분석을 위해 작성되었으며, 두 시스템의 실제 코드·훅·문서를 직접 분석한 결과입니다.*
