# codex.grade.md

# Harness Engineering Grade: devkit vs paper-trading

작성 기준: 현재 워크스페이스 `/Users/dongwoo/Downloads/devkit 2`의 devkit 하네스와 Desktop `/Users/dongwoo/Desktop/paper-trading`에 구축된 paper-trading 하네스를 코드/설정/문서 기준으로 비교했다. 평가는 "프롬프트가 좋은가"가 아니라 AI 개발 작업을 안전하고 반복 가능하게 굴리는 실행 하네스 관점이다.

---

## 1. 한 줄 결론

| 항목 | 결론 |
|---|---|
| 절대적인 하네스 엔지니어링 완성도 | **devkit 우세** |
| 특정 제품을 실제로 끝까지 개발시키는 운영력 | **paper-trading 우세** |
| 범용 배포/팀 표준화/플러그인화 | **devkit 압승** |
| 금융 도메인 업무 수행/phase 기반 자동 진행 | **paper-trading 압승** |
| 안전/거버넌스의 구조적 견고함 | **devkit 우세** |
| 작업 오케스트레이션의 실전성 | **paper-trading 우세** |

전문가 관점에서 보면 두 하네스는 목적이 다르다. devkit은 여러 레포에 깔 수 있는 **표준 플랫폼 하네스**이고, paper-trading은 한 금융 제품을 계속 개발하기 위한 **프로젝트 내장형 에이전트 운영체제**다.

따라서 "어느 쪽이 뛰어난가"는 기준에 따라 다르다.

- 회사/팀 표준으로 배포하고 여러 프로젝트에 적용하려면 **devkit이 더 뛰어나다**.
- paper-trading 같은 복잡한 금융 시스템을 기능 단위로 기획, 구현, 테스트, 리뷰, 정리까지 계속 밀고 가려면 **paper-trading 하네스가 더 적합하다**.
- 이상적인 방향은 **devkit의 안전/거버넌스/플러그인 구조 + paper-trading의 phase 오케스트레이션/도메인 운영 루프**를 합치는 것이다.

---

## 2. 비교 대상 요약

## devkit 하네스

위치: 현재 워크스페이스

핵심 구성:

- `CLAUDE.template.md`: 전사 표준 정본
- `hooks/session-start.js`: 세션 시작 시 공통 원칙, Tier 정책, 리셋 경고 주입
- `hooks/guard.js`: Bash/PowerShell 위험 명령 가드
- `hooks/verify-gate.js`: T2 verifyCommand Stop 게이트
- `hooks/governance-guard.js`: 하네스 자기수정 방지
- `hooks/boundary-guard.js`: 아키텍처 의존성 경계 가드
- `hooks/pr-size-guard.js`: 큰 PR 경고
- `skills/*`: stack-detect, verify-web, verify-mobile, screen-from-image, conventions, propose-harness-change 등
- `agents/spec-reviewer.md`: T2 정합성 리뷰어
- `tools/*`: openapi diff, findings ledger, verifyCommand trust 등

성격:

- 범용 표준 하네스
- 플러그인 배포 지향
- Tier 기반 자율성/검증 차등
- 안전/거버넌스/경계 강제에 강함
- 제품별 실제 오케스트레이션은 상대적으로 얇음

## paper-trading 하네스

위치: `/Users/dongwoo/Desktop/paper-trading`

핵심 구성:

- `CLAUDE.md`, `CODEX.md`: 프로젝트 헌법
- `.claude/commands/*.md`: `/orchestrate`, `/plan`, `/build`, `/test`, `/review`, `/cleanup` 등
- `.claude/agents/*.md`: orchestrator, planner, fullstack-dev, quant-dev, test-engineer, reviewer 등
- `.claude/skills/*.md`: TDD, DDD, clean architecture, API design, quant 등
- `.codex/skills/*/SKILL.md`: Codex용 명령 스킬 이식
- `.codex/references/**`: 역할/명령/스킬 참고 문서
- `.codex/hooks/*`: pre-bash guard, dirty compile, test check, failure tracking, notify
- `docs/state.md`, `docs/TODO.md`, `docs/phase/**`, `docs/done/**`: phase 상태 머신과 영속 문서
- `docs/harness_analysis/**`: 하네스 구조 문서화

성격:

- 프로젝트 내장 운영 하네스
- 금융 도메인 안전 규칙이 강함
- phase 기반 기획 -> 구현 -> 테스트 -> 리뷰 -> 정리 루프가 명확함
- 서브에이전트 역할 분담과 상태 영속화가 실전적임
- 범용성, 거버넌스 잠금, 배포형 관리에는 약함

---

## 3. 세부 평가표

점수는 10점 만점이다.

| 평가축 | devkit | paper-trading | 판정 |
|---|---:|---:|---|
| 안전 가드 | 9.2 | 8.2 | devkit 우세 |
| 검증 강제력 | 8.4 | 8.0 | 근소하게 devkit |
| 오케스트레이션 | 6.8 | 9.1 | paper-trading 우세 |
| 도메인 적합성 | 7.0 | 9.4 | paper-trading 우세 |
| 범용성/이식성 | 9.5 | 5.8 | devkit 압승 |
| 팀 표준화 | 9.0 | 7.2 | devkit 우세 |
| 상태 영속화/재개성 | 6.5 | 9.2 | paper-trading 압승 |
| 거버넌스/자기수정 통제 | 9.4 | 5.8 | devkit 압승 |
| 아키텍처 경계 통제 | 8.6 | 7.4 | devkit 우세 |
| TDD/개발 프로세스 강제 | 7.3 | 9.0 | paper-trading 우세 |
| 비용/컨텍스트 제어 | 8.1 | 8.5 | paper-trading 근소 우세 |
| 유지보수성 | 8.6 | 6.8 | devkit 우세 |
| 관측/학습 루프 | 7.2 | 8.3 | paper-trading 우세 |
| 문서화 품질 | 8.5 | 8.8 | paper-trading 근소 우세 |
| Codex/Claude 양쪽 대응 | 7.8 | 8.0 | 근소하게 paper-trading |

## 종합 점수

| 하네스 | 종합 | 해석 |
|---|---:|---|
| devkit | **8.6 / 10** | 범용 하네스 엔지니어링 기준으로 매우 우수. 안전/거버넌스/배포성 강함. |
| paper-trading | **8.2 / 10** | 특정 금융 제품의 실제 개발 운영 기준으로 매우 우수. 오케스트레이션/상태관리 강함. |

종합 점수는 devkit이 높지만, 이것은 "범용 하네스 품질"을 더 높게 반영했기 때문이다. paper-trading은 범용성 점수가 낮아서 종합이 깎였을 뿐, 자기 프로젝트 안에서는 더 강하게 작동한다.

---

## 4. devkit의 장점

## 4.1 안전 가드가 구조적으로 더 탄탄함

devkit의 `guard.js`는 Bash와 PowerShell을 모두 고려하고, 단순 문자열 차단보다 위험 패턴을 더 정교하게 다룬다.

강점:

- `rm -rf`, PowerShell `Remove-Item -Recurse -Force` 모두 차단
- `git push --force`, `-f`, `+refspec` 차단
- `--force-with-lease`, `--force-if-includes`는 안전 변형으로 예외 처리
- `DROP TABLE/DATABASE/SCHEMA`, `--accept-data-loss` 차단
- `UPDATE/DELETE`, `TRUNCATE`, `git reset --hard`, `git clean -f`는 ask로 격상
- T2에서는 `git push`, `alembic upgrade`도 추가 확인

paper-trading도 위험 명령 차단이 있지만, 프로젝트 경로와 shell script 중심이라 범용성/정확도는 devkit이 더 좋다.

## 4.2 Tier 모델이 좋음

devkit은 T0/T1/T2로 작업 규모와 정합성 부담을 나눈다.

- T0: 단독 자율 작업
- T1: 소~중 기능
- T2: 대규모, 다도메인, 높은 정합성

이 설계는 중요하다. AI 하네스에서 모든 작업을 같은 강도로 다루면 작은 작업은 느려지고 큰 작업은 위험해진다. devkit은 검증, 승인, 서브에이전트 사용, 문서화 수준을 Tier로 조절한다.

## 4.3 Stop 게이트 설계가 좋음

`verify-gate.js`는 T2에서 `verifyCommand`가 통과하지 않으면 세션 종료를 막는다. "작업 완료"를 말로 선언하지 못하게 하고, 실제 검증 명령으로 닫는 구조다.

특히 좋은 점:

- Stop 시점에 검증한다.
- T2에만 강제해서 과도한 비용을 줄인다.
- `verifyCommand`는 TOFU 신뢰 등록이 필요해, 악성 repo가 임의 명령을 종료 시 자동 실행하는 위험을 줄인다.

## 4.4 하네스 자기수정 통제가 우수함

`governance-guard.js`가 하네스 변경을 통제한다.

- 안전/거버넌스 코어는 deny
- 스킬/에이전트/규칙 변경은 ask
- charter locked 영역은 deny
- 변경은 `propose-harness-change`를 통해 why-doc + PR로 제안

이건 매우 중요한 차이다. paper-trading은 하네스가 프로젝트 안에 있고, AI가 `.codex`, `.claude`, `CLAUDE.md`를 수정할 여지가 상대적으로 크다. devkit은 "AI가 자기 규칙을 조용히 바꾸는 문제"를 명시적으로 방어한다.

## 4.5 플러그인/전사 표준 배포에 적합함

devkit은 특정 제품의 문맥을 빼고도 여러 레포에 설치할 수 있게 설계되어 있다. SessionStart 주입, stack-detect, stack-interview, stack-profile, conventions skill 등이 있어 새 프로젝트에 적용하기 쉽다.

---

## 5. devkit의 단점

## 5.1 실제 작업 오케스트레이션은 약함

devkit은 표준과 안전장치가 강하지만, paper-trading처럼 "현재 phase를 읽고, step을 진행하고, 서브에이전트에게 넘기고, 결과를 상태 파일에 기록하는" 완전한 운영 루프는 없다.

즉, devkit은 좋은 하네스 플랫폼이지만, 프로젝트 실행 엔진은 아직 얇다.

## 5.2 상태 영속화 모델이 약함

paper-trading은 `docs/state.md`, `docs/phase/**/index.json`, `step-N.md`로 세션이 끊겨도 이어갈 수 있다. devkit은 Tier profile은 있지만, feature/phase/substep 단위의 상태 머신은 없다.

## 5.3 도메인 규칙이 추상적임

devkit은 범용성을 위해 금융, 의료, 커머스 같은 도메인별 안전 규칙을 깊게 갖고 있지 않다. paper-trading처럼 "금액은 BigDecimal/Decimal", "주문/체결/정산은 idempotent", "금융 상태 변경은 감사 가능해야 함" 같은 도메인 생존 규칙은 프로젝트에 따로 심어야 한다.

## 5.4 검증 게이트가 verifyCommand 하나에 의존함

T2 Stop 게이트는 좋지만, 검증의 구성은 사용자가 `verifyCommand`를 잘 설정해야 한다. phase별 targeted test, 변경 서비스 compile, visual diff, contract diff 등을 자동 조합하는 수준은 아직 부족하다.

---

## 6. paper-trading의 장점

## 6.1 실전 오케스트레이션이 매우 강함

paper-trading은 `/orchestrate` 중심으로 기능 하나를 phase로 관리한다.

표준 흐름:

1. 기획
2. 구현
3. 테스트
4. 리뷰
5. 정리/PR

각 단계는 agent role이 다르고, 결과는 `docs/phase/{project}/{feature}/index.json`에 기록된다. 이 구조는 장기 작업, 세션 재개, 다단계 구현에 매우 강하다.

## 6.2 상태 영속화가 좋음

`docs/state.md`와 `docs/phase/**/index.json`이 SSOT다. 현재 모드, 활성 phase, current_step, blockers, substeps를 기록할 수 있다.

AI 코딩에서 가장 큰 문제 중 하나는 컨텍스트가 끊기면 "어디까지 했는지" 잃는 것이다. paper-trading은 이 문제를 문서 상태 머신으로 잘 해결한다.

## 6.3 금융 도메인 규칙이 구체적임

`CLAUDE.md`, `CODEX.md`에 금융 안전 규칙이 명확하다.

- 금액 계산에 floating point 금지
- Kotlin/Java는 `BigDecimal`
- Python은 `Decimal`
- 주문 실행은 idempotent
- Order/Execution/Settlement 상태 전이는 explicit
- 금융 상태 변경은 audit/event trace 가능해야 함

이런 규칙은 generic best practice보다 훨씬 가치가 높다. paper-trading 같은 시스템에서는 실제 장애와 돈 문제를 막는 규칙이다.

## 6.4 TDD와 역할 분리가 강함

business logic은 test-first를 강제하고, planner/dev/test/reviewer/cleanup 역할이 분리되어 있다. 특히 `step-N.md`에 읽을 파일과 완료 조건을 넣는 방식은 서브에이전트 컨텍스트 격리에 적합하다.

## 6.5 dirty compile 훅이 실용적임

`.codex/hooks/validate-build.sh`와 `compile-dirty.sh`는 변경된 서비스만 기록했다가 Stop 시점에 컴파일한다.

장점:

- 매 edit마다 빌드하지 않아 빠름
- Kotlin/Python 변경은 최소 컴파일/문법 확인 가능
- 서비스별 monorepo에서 실용적

## 6.6 실패 학습 루프가 있음

`track-failure.sh`는 실패 명령을 분류해 `.codex/failure-log.json`에 누적하고, 반복 장애를 규칙으로 남기는 구조다. devkit에도 findings ledger 방향은 있지만, paper-trading은 프로젝트 내부에서 더 직접적인 실패 누적 루프를 갖고 있다.

---

## 7. paper-trading의 단점

## 7.1 범용 하네스로는 무겁고 강하게 결합됨

paper-trading 하네스는 이 프로젝트의 구조, 서비스명, 금융 도메인, docs 상태 구조에 강하게 결합되어 있다. 다른 레포로 옮기려면 많은 수정이 필요하다.

예:

- `backend/trading-api`
- `backend/collector-api`
- `backend/quant-worker`
- `frontend/trading-web`
- `docs/phase/{project}/{feature}`
- 금융 도메인 규칙

이건 단점이지만 동시에 장점이다. 특정 제품에는 강력하지만 표준 배포용으로는 부적합하다.

## 7.2 하네스 거버넌스 잠금이 약함

AI가 `.codex/skills`, `.codex/references`, `.codex/hooks`, `CODEX.md` 등을 어떻게 변경해야 하는지에 대한 deterministic lock이 devkit만큼 강하지 않다.

하네스가 오래 운영되면 다음 문제가 생길 수 있다.

- 임시방편 규칙이 계속 추가됨
- 특정 실패에 과적합된 규칙이 누적됨
- 역할 문서와 실제 훅 동작이 어긋남
- Claude용 `.claude`와 Codex용 `.codex`가 drift됨

## 7.3 shell 기반 훅의 정밀도가 낮음

`pre-bash-guard.sh`는 실용적이지만 정규식 기반 shell parsing이라 복잡한 명령 조합, quoting, PowerShell/Unix 차이, plus refspec 등에서는 devkit의 Node 기반 가드보다 취약하다.

## 7.4 web 검증이 약함

Kotlin/Python은 Stop compile이 있지만, web은 "npm run build로 확인하라" 안내만 한다. 프론트엔드 변경이 많은 프로젝트라면 실제 build/test/Playwright visual 검증을 자동으로 붙이는 편이 낫다.

## 7.5 전체 테스트 제한은 양날의 검

중간 step에서 전체 테스트를 막고 targeted test만 허용하는 정책은 비용 절감에 좋다. 하지만 shared domain, schema, infra 변경에서는 전체 회귀 테스트가 필요한 순간이 있다. 현재 구조는 "언제 전체 테스트를 예외 허용할지"가 더 정교해야 한다.

---

## 8. 어떤 하네스가 어느 상황에 적합한가

## devkit이 적합한 경우

- 여러 팀/프로젝트에 같은 하네스를 배포해야 한다.
- Next.js, RN, FastAPI 등 여러 스택을 표준화해야 한다.
- 하네스 자체의 변경을 통제해야 한다.
- 안전/거버넌스/경계 강제가 중요하다.
- 프로젝트마다 다른 Tier로 자율성과 검증 수준을 조절해야 한다.
- Figma 화면 정합성, 모바일/web visual verification을 표준화하고 싶다.
- 신규 레포에 얇게 깔아도 작동해야 한다.

## paper-trading 하네스가 적합한 경우

- 이미 큰 제품 레포가 있고 기능을 phase 단위로 계속 밀어야 한다.
- 금융처럼 도메인 안전 규칙이 강한 시스템이다.
- 기획 -> 구현 -> 테스트 -> 리뷰 -> 정리/PR을 문서 상태 머신으로 운영하고 싶다.
- 세션이 끊겨도 정확히 이어가야 한다.
- 서브에이전트 역할 분담이 중요하다.
- 도메인별 서비스가 많고 변경 범위가 명확하다.
- 프로젝트 내부 생산성이 범용성보다 중요하다.

---

## 9. 보완해야 할 것들

## devkit 보완안

1. **Phase 오케스트레이션 스킬 추가**
   - paper-trading의 `/orchestrate` 모델을 범용화한다.
   - `.devkit/state.md` 또는 `.devkit/phase/**/index.json` 같은 표준 상태 파일을 제공한다.
   - 단, 제품 레포에서는 root `docs/`와 충돌하지 않도록 configurable해야 한다.

2. **검증 프로파일을 verifyCommand 하나에서 matrix로 확장**
   - 예: `verify.web.build`, `verify.web.playwright`, `verify.api.contract`, `verify.mobile.maestro`, `verify.backend.unit`
   - T2 Stop 게이트가 변경 범위에 맞는 검증만 조합하도록 한다.

3. **도메인 safety pack 도입**
   - finance pack: Decimal/BigDecimal, idempotency, audit trail, state transition
   - healthcare pack: PHI/PII logging guard, consent checks
   - commerce pack: price/tax/discount calculation guard

4. **dirty-service compile 기능 추가**
   - paper-trading의 dirty compile은 monorepo에서 매우 유용하다.
   - devkit도 stack-profile 기반으로 변경 경로 -> 검증 명령을 매핑하면 좋다.

5. **Findings ledger를 실제 자동 분석 루프로 승격**
   - 현재 devkit은 findings ledger와 PR 수집 도구 방향이 좋다.
   - 반복 패턴을 규칙 제안으로 만들고, propose-harness-change로 연결하면 완성도가 올라간다.

6. **Codex용 명령 스킬 세트 강화**
   - paper-trading은 `.codex/skills/*/SKILL.md`로 Codex 실행 경로를 갖고 있다.
   - devkit도 Codex 플러그인/스킬 실행 경로를 더 명시하면 이식성이 좋아진다.

## paper-trading 보완안

1. **하네스 변경 거버넌스 잠금 추가**
   - `.codex/hooks`, `.codex/skills`, `.codex/references`, `CODEX.md`, `CLAUDE.md` 변경은 ask/deny로 통제한다.
   - devkit의 `governance-guard.js` 개념을 이식하는 것이 좋다.

2. **pre-bash guard를 Node/Python parser 기반으로 개선**
   - 현재 shell grep 기반은 실용적이지만 edge case에 약하다.
   - devkit의 `guard.js` 수준으로 force push, PowerShell, SQL, destructive delete를 더 정밀하게 처리한다.

3. **web 검증 자동화 강화**
   - `frontend/trading-web` 변경 시 `npm run build`를 안내만 하지 말고, scoped build/test를 자동 실행한다.
   - 주요 화면은 Playwright screenshot smoke를 둔다.

4. **phase 상태 스키마 검증 추가**
   - `docs/phase/**/index.json`에 JSON schema를 적용한다.
   - current_step, status, blocker, substeps가 깨지면 orchestrator가 잘못 재개할 수 있다.

5. **전체 테스트 예외 정책 정교화**
   - 중간 step에서 전체 테스트를 막는 것은 비용 절감에 좋지만 shared 변경에는 위험하다.
   - schema, common domain, infra, API contract 변경 시 전체 테스트/통합 테스트 예외를 허용해야 한다.

6. **Claude/Codex drift 방지**
   - `.claude`와 `.codex`가 동시에 존재하므로 역할/명령/스킬 문서가 갈라질 위험이 있다.
   - 정본을 하나로 두고 생성/검증 스크립트로 양쪽을 동기화하는 구조가 필요하다.

7. **하네스 자체 버전 관리**
   - `HARNESS_VERSION`, changelog, migration note를 둔다.
   - 훅/역할/명령이 바뀌면 기존 phase에 어떤 영향이 있는지 추적해야 한다.

---

## 10. 이상적인 통합 설계

가장 좋은 방향은 둘 중 하나를 버리는 것이 아니라 계층을 나누는 것이다.

## 권장 구조

| 계층 | 담당 |
|---|---|
| 공통 안전/거버넌스/플러그인 배포 | devkit |
| 프로젝트 도메인 규칙 | paper-trading의 CODEX/CLAUDE 규칙 |
| phase 오케스트레이션 | paper-trading 모델을 devkit skill로 일반화 |
| 검증 게이트 | devkit T2 verify-gate + paper-trading dirty compile |
| 실패 학습 | paper-trading failure-log + devkit propose-harness-change |
| 경계 통제 | devkit boundary-guard + paper-trading DDD aggregate 규칙 |

## 통합 시 우선순위

1. paper-trading에 devkit형 governance guard를 먼저 넣는다.
2. devkit에 paper-trading형 phase orchestrator를 추가한다.
3. dirty compile과 verify matrix를 합친다.
4. `.claude`/`.codex` 정본 drift 방지 스크립트를 만든다.
5. finance safety pack을 devkit 스킬로 분리한다.

---

## 11. 전문가 평점

## devkit

| 관점 | 점수 | 코멘트 |
|---|---:|---|
| 하네스 아키텍처 | 9.0 | 계층화, Tier, hooks, skills, tools 구성이 좋음 |
| 안전성 | 9.2 | Bash/PowerShell, force push, DB, data loss 방어 우수 |
| 거버넌스 | 9.4 | 자기수정 통제가 매우 좋음 |
| 검증 철학 | 8.6 | Stop gate와 TOFU가 좋음 |
| 실행 오케스트레이션 | 6.8 | 실제 phase runner는 부족 |
| 범용성 | 9.5 | 여러 레포에 배포하기 좋음 |
| 실전 제품 개발 지속성 | 7.4 | 프로젝트별 운영 루프가 추가로 필요 |

총평: **A- / 8.6점**. 표준 하네스로는 매우 좋다. 단, 실제 제품 작업을 phase 단위로 계속 밀어주는 오케스트레이션 계층이 보강되면 A급에서 A+로 올라간다.

## paper-trading

| 관점 | 점수 | 코멘트 |
|---|---:|---|
| 하네스 아키텍처 | 8.2 | 프로젝트 내장형으로 잘 구성됨 |
| 안전성 | 8.2 | 금융 규칙과 위험 명령 가드는 좋으나 parser 정밀도는 보완 필요 |
| 거버넌스 | 5.8 | 하네스 자기수정 방지가 약함 |
| 검증 철학 | 8.0 | TDD/dirty compile/targeted test 루프가 실용적 |
| 실행 오케스트레이션 | 9.1 | phase/state/subagent 흐름이 강함 |
| 범용성 | 5.8 | 프로젝트 결합도가 높음 |
| 실전 제품 개발 지속성 | 9.3 | 이 레포 안에서는 매우 강력함 |

총평: **B+ ~ A- / 8.2점**. 범용 하네스로는 무겁지만, paper-trading 제품을 계속 개발하는 운영 하네스로는 매우 강하다. 거버넌스 잠금과 검증 자동화를 보강하면 8.8점 이상까지 올라갈 수 있다.

---

## 12. 최종 판정

## 절대 우위

**devkit이 더 뛰어나다.**

이유는 하네스 엔지니어링의 핵심인 안전, 거버넌스, 이식성, 표준화, Tier별 강제 모델이 더 성숙하기 때문이다. 특히 `governance-guard.js`, `verify-gate.js`, `session-start.js`, `boundary-guard.js`는 paper-trading보다 설계 수준이 높다.

## 목적별 우위

| 목적 | 더 적합한 쪽 |
|---|---|
| 여러 레포에 배포할 사내 표준 | devkit |
| 신규 프로젝트 bootstrap | devkit |
| 대규모 화면 정합성 표준화 | devkit |
| 금융 제품의 실제 기능 개발 진행 | paper-trading |
| phase 기반 장기 작업 재개 | paper-trading |
| 도메인별 TDD/DDD 강제 | paper-trading |
| 하네스 자체의 안전한 진화 | devkit |

## 최종 권고

devkit을 상위 표준 하네스로 삼고, paper-trading의 오케스트레이션 모델을 devkit에 흡수하는 방향이 가장 좋다.

반대로 paper-trading에는 devkit의 governance guard, boundary guard, verify-gate, Tier 모델을 부분 이식하는 것이 좋다.

즉:

> **표준은 devkit으로, 실행 운영 모델은 paper-trading에서 가져오는 조합이 최선이다.**

