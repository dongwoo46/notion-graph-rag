# devkit — 사내 Claude Code 개발 하네스 (v0.9.1)

> Opus 4.8에 맞춘 얇은 사내 표준 개발 하네스. 작업명 `devkit` — `.claude-plugin/plugin.json`·`marketplace.json` 의 `name` 을 바꾸면 리브랜딩됩니다(이 이름이 스킬 네임스페이스가 됨, 예: `devkit:verify-web`).

---

## 📋 Executive Summary

### 배경 — 왜 필요한가
우리는 두 종류의 개발을 합니다.
- **(a) 1인 1시스템 사내 생산성 툴** (Next.js) — AI에게 자율성을 크게 줄 수 있는 영역.
- **(b) 메인 앱** (React Native/Expo) — 기획팀이 방대한 스펙 + 상세 Figma를 만들고, 여러 개발자가 **도메인을 화면/백엔드로 나눠** 개발. "화면과 요구사항이 **완벽히 일치**"해야 함.

> 단, (a)/(b)는 *출발점 예시*일 뿐 플랫폼이 규모를 정하지 않습니다 — **웹도 대규모·다도메인이면 T2**이고, 스케일은 `tier`가 전담합니다.

현실의 통증: ① Figma가 컴포넌트·오토레이아웃 없이 **이미지 복붙으로 난잡** → 개발자가 **눈으로 대조**. ② 공개 프레임워크 bkit은 훌륭하나 **무겁고 pre-4.8 고정**, 자체 BaaS(bkend.ai) 전제. ③ 규모(1인 vs 팀)·스택별 운용이 달라야 하는데 **표준이 없음**.

### 가설
> **Opus 4.8 네이티브의 얇은 하네스**에 ⓐ스택 프로파일 분기 ⓑ난잡-Figma 비전 우선 빌드 ⓒ규모(Tier)별 검증·자율 차등 ⓓ팀 운영 모델 ⓔ리뷰 피드백으로 하네스가 스스로 개선되는 거버넌스를 담으면 — 눈 대조를 자동 검증으로 대체하고, 전사 표준을 일관되게 깔고, 정합성·생산성을 동시에 올린다.

### 기대효과
| 통증 (As-Is) | devkit (To-Be) |
|---|---|
| 화면↔요구사항을 눈으로 대조 | 스크린샷·테스트 **자동 검증 게이트** (T2 통과 전 종료 차단) |
| 난잡 Figma → 난잡 코드 | **비전 우선 재구성** — 렌더 결과만 계약으로, 우리 토큰·컴포넌트로 정규화 |
| 개발자마다 제각각 운용 | **전사 표준 공통층** 자동 주입 + 표준 문서 |
| 규모 무관 동일 방식 | **Tier(T0/T1/T2) 차등** — 자율성·검증·문서·승인 |
| 팀 협업 규칙 부재 | **팀 운영 모델 v1** — 레이어 분할·worktree·조건부 리뷰·CI |
| 하네스가 한 번 만들고 끝 | **Agent Flywheel** — 리뷰 피드백으로 하네스 지속 개선(사람 승인 게이트) |

---

## 🗺️ 구성 한눈에

```
devkit/
├── CLAUDE.template.md        ← 전사 표준 정본(복사용) + 팀 지침. SessionStart가 요약 주입
├── settings.example.json     ← 권장 프로젝트 권한 플로어(.claude/settings.json 에 복사)
├── CHANGELOG.md              ← 하네스 변경 이력
├── LICENSE                   ← 사내 독점(UNLICENSED) · 무단 외부 배포 금지
├── docs/                     ← 설계서 · 변경 why-doc(HTML)
├── .mcp.json                 ← Figma(원격) + Playwright(웹 스크린샷)
├── hooks/
│   ├── session-start.js       · 원칙+팀지침+Tier 정책+경계 주입 (resume 시 리셋 경고)
│   ├── guard.js (PreToolUse)   · Bash·PowerShell 안전 가드 + Tier 승인 보수성
│   ├── governance-guard.js     · 하네스 변경 잠금 — 코어 deny / 하네스 ask / charter deny
│   ├── boundary-guard.js       · 의존성 경계 린터 — 코어↔완충실 import 위반 ask
│   ├── pr-size-guard.js        · 큰 커밋 경고 (작은 PR 유도)
│   └── verify-gate.js (Stop)   · Tier 검증 게이트 (T2 하드 차단)
├── agents/spec-reviewer.md   ← 읽기전용 정합성 리뷰어 (T2 통합 게이트)
├── skills/                   ← 10종 (아래)
└── tools/                    ← 계약 diff · 버전 체크 · findings 원장/PR 수집 · verifyCommand 신뢰
```

| 스킬 | 역할 | effort |
|---|---|---|
| `stack-detect` / `stack-interview` | 스택 프로파일 분기 → `.claude/stack-profile.json` (감지 우선, 인터뷰 폴백) | low |
| `screen-from-image` | 난잡 Figma → 비전 우선 화면 구현 | high |
| `verify-web` / `verify-mobile` | 화면 검증 (Playwright / Maestro) | high |
| `fastapi-conventions` | 공유 백엔드 계약 | inherit |
| `nextjs-conventions` / `rn-conventions` | 스택별 프론트 규약 (web / RN) | high |
| `문서작성` | 의사결정 중심 기술 문서 → HTML 산출 | high |
| `propose-harness-change` | 하네스 변경을 why-doc+PR로 제안(사람 승인) | high |

---

## 🚀 설치

**전사 표준 배포(권장).** 이 폴더를 팀 Git 호스트에 push한 뒤, 각 머신에서:
```
/plugin marketplace add <your-git-url>
/plugin install devkit@allosta-internal
```
모두 동일한 하네스를 받습니다(`~/.claude/plugins/` 캐시). 공통층은 SessionStart가 **매 세션 자동 주입** — 레포마다 파일 복사 불필요.

**로컬 테스트(push 전).** 이 디렉터리를 로컬 플러그인으로 지정 후 `/reload-plugins`. `SKILL.md` 편집은 즉시 반영, `hooks/`·`.mcp.json`·`agents/` 변경은 `/reload-plugins` 또는 재시작 필요.

---

## ▶️ 개발자 첫 작업 흐름 (day-1)

신규 입사자는 이 순서로 시작하면 됩니다. (각 단계의 "왜"는 아래 섹션에)

1. **설치** — 위 `/plugin install`. 이후 SessionStart 가 매 세션 **원칙·팀 지침·활성 Tier·경계**를 자동 주입합니다(복사 불필요).
2. **프로파일** — `/devkit:stack-detect`(감지 우선) → `.claude/stack-profile.json`(platform·**tier**·선택 verifyCommand). 안 잡히면 `/devkit:stack-interview`.
3. **권한 플로어** — `settings.example.json` 을 레포 `.claude/settings.json` 에 복사(안전 deny 가 실제로 강제됨).
4. **작업** — Tier 가 자율도를 정합니다: **T0** 바로 구현 / **T1** 짧은 계획 먼저 / **T2** 계획 합의·worktree 격리·계약 우선. 화면은 `/devkit:screen-from-image`(난잡 Figma) + 스택 규약(`nextjs-conventions`·`rn-conventions`).
5. **검증** — `/devkit:verify-web`(웹) 또는 `/devkit:verify-mobile`(RN) 로 디자인 대조. **T2 는 `verifyCommand` 가 통과해야 세션 종료**.
6. **리뷰·머지** — 계약·Figma 화면 변경(또는 T2)은 `spec-reviewer` 게이트 → **작은 PR**(큰 커밋은 경고) → 머지.
7. **하네스가 불편하면** — 직접 고치지 말고 `/devkit:propose-harness-change` 로 제안(사람 승인). 안전·거버넌스 코어는 잠겨 있습니다.

> **한 줄 철학.** 가장 희소한 자원은 *사람의 주의*입니다 — 그래서 문서·PR 은 린하게, 모델링·계약은 사람이 소유하고("no"라고 말하는 사람), 방어는 자동화(가드·검증 게이트·경계 린터)하며, "done" 은 주장이 아니라 **돌릴 수 있는 검증**으로 닫습니다.

---

## 🧱 핵심 모델 — 스택 프로파일 & Tier

`/devkit:stack-detect`(감지 우선) 또는 `/devkit:stack-interview`(신규/모호 폴백) → `.claude/stack-profile.json`(platform · backend · **tier** · 선택 verifyCommand).

**Tier**는 작업의 **규모 · 자율성 · 화면↔요구 정합성 부담**으로 3단계를 나눕니다.

| Tier | 개념 | 분류 기준 | 예시 |
|---|---|---|---|
| **T0** 단독 자율 | 독립된 단일 화면·작업, AI 자율성 크게 허용 | 혼자 · 단일 파일/화면 · 정합성 부담 낮음 · 되돌리기 쉬움 | 사내 1인 툴 화면 1개, 유틸 스크립트, 독립 컴포넌트, 프로토타입 |
| **T1** 소~중 기능 | 여러 파일에 걸친 기능 1개(주로 단독) | 혼자~소수 · 다중 파일 · 기능 단위 · 중간 정합성 | 폼+검증+API 연동 1세트, 기존 화면 개선, 중간 리팩터링 |
| **T2** 대규모·정합·다도메인 | 정합성이 중요하고 여러 도메인을 여러 명이 개발 | 다인 · 다도메인 · 높은 정합성 · 백엔드 계약 연동 | RN 메인앱 화면군 또는 대규모 웹서비스, Figma 픽셀 정합 화면, 화면/백엔드 분할 협업 |

> **빠른 판단:** 혼자·단일·자율 → **T0** / 단독 다중파일 기능 → **T1** / 다인·다도메인·높은 정합성 → **T2**. 애매하면 한 단계 위로.

Tier가 *실제 동작*을 어떻게 바꾸는지는 ↓ 작동 방식 참고.

---

## ⚙️ 작동 방식

**1) 공통층 주입.** 플러그인 루트 `CLAUDE.md` 는 로드되지 않으므로, `session-start.js`(SessionStart)가 Opus 4.8 원칙 + 팀 지침 + **활성 Tier 정책**을 매 세션 주입합니다(`source=resume/compact` 면 컨텍스트 리셋 경고도, **T2 징후인데 tier 미설정이면 fail-open 방지용 설정 경고**도). 전체 표준은 `CLAUDE.template.md`(레포에 `CLAUDE.md`/`​.claude/rules/`로 복사하면 커밋 버전으로 자동 로드).

**2) 안전 가드 — `guard.js` (PreToolUse·Bash·PowerShell).** 플러그인 `settings.json` 의 permissions는 무시되므로 가드는 훅으로 갑니다. **Mac(Bash) 기본 + Windows(PowerShell) 둘 다 커버** — git/SQL 패턴은 셸 무관, 파괴적 삭제만 셸별로.
- **deny:** `rm -rf` · `Remove-Item -Recurse -Force`(PowerShell) · `git push --force`/`-f`/`+refspec`(단 `--force-with-lease`/`--force-if-includes` 허용) · `DROP TABLE/DATABASE/SCHEMA` · `--accept-data-loss`
- **ask:** `reset --hard` · `clean -f` · `find -delete` · `TRUNCATE` · `alembic downgrade` · SQL `UPDATE … SET`/`DELETE FROM` · (T2 추가) `git push` · `alembic upgrade`
- **하드 플로어:** `settings.example.json` 의 permissions(Bash·PowerShell)를 각 레포 `.claude/settings.json` 에 복사(프로젝트 설정은 실제 강제됨).

**3) 검증 게이트 — `verify-gate.js` (Stop).** T2이고 `verifyCommand` 가 있으면 통과 전 종료 차단. T0/T1·미설정·오류 시 안전 통과. **`verifyCommand` 는 신뢰-온-최초-사용(TOFU)** — 미신뢰 repo의 임의 명령이 종료 시 자동 실행되지 않도록, 명령을 사람이 확인한 뒤 `node "$CLAUDE_PLUGIN_ROOT/tools/trust-verify.js"` 로 1회 신뢰 등록해야 실행됩니다(신뢰 저장소는 repo 밖 `~/.devkit/`).

**4) 경계·PR 가드 — `boundary-guard.js`(Write|Edit) · `pr-size-guard.js`(Bash).** 코어가 완충실/커스터마이즈를 import 하면(`boundaries.rules`) ask. 큰 커밋(기본 800줄/25파일↑)이면 "작은 PR로 쪼개라" ask. 둘 다 설정 없으면 무동작.

**5) Tier가 바꾸는 4가지** — 2개는 코드 하드 강제, 2개는 주입 정책:

| 차원 | 메커니즘 | 종류 |
|---|---|---|
| 검증 강도 | `verify-gate.js` Stop 게이트 (T2 하드 차단) | **강제** |
| 승인 보수성 | `guard.js` (T2 추가 ask) | **강제** |
| 자율성·서브에이전트 | 주입 Tier 정책 (SessionStart) | 주입 정책 |
| 스캐폴딩·문서 | 주입 Tier 정책 + T2 spec-reviewer | 주입 정책 |

각 Tier의 행동 상세는 `CLAUDE.template.md` 의 Tier 정책 표 참고.

---

## ♻️ 거버넌스 & Agent Flywheel

리뷰 피드백으로 하네스를 개선하되, **AI가 자기 규칙을 무인 수정하는 역효과**(의도 드리프트·안전장치 무력화·reward hacking·팀 분기)를 막습니다. 원칙: **AI는 제안만, 사람이 승인**(티어 무관).

- **`governance-guard.js` (PreToolUse·Write|Edit) — 잠금.** 안전·거버넌스 코어(`guard.js`·settings·거버넌스 훅·charter) → **deny**. 그 외 하네스(스킬·규칙·에이전트·매니페스트) → **ask**. 앱 코드 → 통과.
- **charter 잠금.** 각 스킬·에이전트의 의도를 `<!-- devkit:charter:locked -->` 구역에 고정 — 이 구역 편집은 거부(드리프트·과적합 방지).
- **`/devkit:propose-harness-change` — 사관된 변경 경로.** 직접 수정 대신 `.devkit/proposals/<id>/`(why.html · change.diff · provenance.json) + PR을 생성(미적용).
- **단일 소스 배포(팀 일관성).** 사람이 PR 승인·머지 → version bump → `/plugin update` 로 전원 수렴. version bump 시 `node tools/check-version.js` 로 표기 일치 확인(plugin·marketplace·README 제목·requirements 푸터; 불일치 exit 1). 변경 "왜" 문서는 [docs/changes/](docs/changes/), 이력은 [CHANGELOG.md](CHANGELOG.md).

> 설계 전문: [docs/agent-flywheel-governance.html](docs/agent-flywheel-governance.html). Phase 2(findings 원장·반복 분석)·Phase 3(외부 지표·프루닝)는 백로그.

---

## 👥 팀 운영 모델 v1 (확정)

대규모 다인 개발(T2)의 표준 — RN 메인앱이든 대규모 웹서비스든:

| 축 | 확정 |
|---|---|
| ① 도메인 경계 | **레이어 분할(화면/백엔드)** + 계약 우선 |
| ② 격리 | **worktree-per-domain** (worktree 브랜치 → PR 머지) |
| ③ 통합 리뷰 | **T2 의무 + 조건부** (계약·Figma 화면 변경은 Tier 무관 항상) |
| ④ 검증 CI | **연결(단계적)** — 로컬 → T2 백엔드·웹 → 모바일 EAS |

흐름: `기획 Figma → 백엔드 계약 확정·배포 → 화면·백엔드 worktree 병렬 → PR + spec-reviewer → (T2) CI → 머지`. 상세는 `CLAUDE.template.md`.

---

## 📦 백로그 (손으로 두 번 한 것만 승격)

거버넌스 Flywheel **Phase 2** — *수집*(findings 원장 `.devkit/findings` + `record-findings`/`collect-pr-comments` + spec-reviewer 기록)은 **착수**. *분석기*(반복 패턴 → 규칙 제안)는 **백로그** — *왜 일부러 보류했고 언제·어떻게 잇는지*는 [docs/findings-ledger.md](docs/findings-ledger.md) "보류된 작업" 절에 맥락까지 문서화. **Phase 3**(외부 지표·dead-rule 프루닝)은 그 다음. 설계: [agent-flywheel-governance.html](docs/agent-flywheel-governance.html).

> **플러그인 백로그가 아닌 "배포 단계 운영".** PR CI 게이트(`pytest`·스크린샷 diff·`tools/openapi-diff.js`·spec-reviewer 자동화)·시각회귀(Percy)·실기기(BrowserStack)·모바일 EAS 는 **팀 CI/계정이 생길 때** 연결하는 운영 항목입니다(팀 운영 모델 §검증 CI). 새 기술스택은 미리 만들지 않고 발생 시 확장 — 아래 🧩.

## 🧩 새 스택 확장

플랫폼은 문자열일 뿐이고 강제 훅(guard·verify-gate·boundary-guard)은 platform 무관(tier/설정 기반)이라 새 스택은 저비용으로 붙습니다. **미리 만들지 말고 실제로 생길 때:**
1. `stack-detect` 에 감지 시그니처 1줄(매니페스트 신호 → platform).
2. 검증기 — 웹류면 `verify-web` 재사용, 아니면 새 경로(예: 데스크톱=Playwright+Electron).
3. 필요하면 `<stack>-conventions` 스킬(`nextjs-conventions` 등과 동일 구조).

감지 안 되는 스택은 `stack-interview` 의 "기타"로 기록돼 막다른 길이 아닙니다.

---

## 📎 부록

**전역 지침 취사선택 (why).** 기존 팀 CLAUDE.md를 **"4.8에서 이 줄이 빠지면 실수가 나는가?"** 로 추렸습니다. 토큰 절약이 목적이라 **CLAUDE.template.md 엔 규칙만 lean하게**, "왜 뺐는지"는 (주입 안 되는) 여기에 둡니다.
- **생존(대부분):** 커뮤니케이션·문서정책(보고서=HTML)·안전(guard.js로 강제, 목록은 작동 방식)·컨텍스트 리셋·네이밍(도메인 접두사)·구체 코드 규칙(중첩3+ early return·enum·40줄)·재사용 점검·테스트·근본 원인 우선·워크플로우·하네스 변경 제안. → 4.8이 추론 못 하거나, 하드 금지거나, 프로젝트 고유 규약.
- **제외:** 일반론 코드 스타일(`SOLID 준수`·`가독성 우선`·`자기설명적 이름`). → 4.8 기본 수행, 명시해도 토큰만 씀(over-prompting). *단 구체 실천(early return·enum·40줄)은 측정 가능해 남김.*

**Opus 4.8 원칙(체화됨).** 린 > 포괄 · effort가 1차 레버(코딩 xhigh — 4.8 기본은 *high* 라 명시) · 문자 그대로 따름(스코프 명시) · 서브에이전트는 병렬·격리만 · "done" 주장보다 **돌릴 수 있는 검증**.

---

## 🔎 외부 검증 (설계 근거)

이 하네스의 동작 전제는 추측이 아니라 **공식 문서로 교차검증**했습니다(구축 중 실제 확인). 새 입사자가 "왜 이렇게 만들었나"를 추적할 수 있게 출처를 남깁니다.

- [Prompting best practices (Opus 4.8 포함) — Claude Docs](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) — **effort 가 4.8에서 가장 중요한 레버**(코딩·에이전트 `xhigh`, 지능 작업 최소 `high`)·**문자 그대로 해석**(범위 명시)·**서브에이전트 과소생성 → 팬아웃 명시**·**길이는 복잡도에 맞춰 자기 조절**(과설명 억제)·디자인 기본 하우스스타일은 *구체 대안 지정*으로 우회. → devkit "Opus 4.8 원칙"·`screen-from-image`(우리 토큰으로 재구성)가 이 공식 지침과 **1:1 정합**.
- [Agent Skills (SKILL.md) — Claude Code Docs](https://code.claude.com/docs/en/skills) — 스킬 frontmatter `allowed-tools`·`user-invocable`·`effort` 키 확인.
- [Hooks reference — Claude Code Docs](https://code.claude.com/docs/en/hooks) — PreToolUse `permissionDecision(deny/ask)`·Stop `decision:block`·SessionStart `source(startup/resume/clear/compact)`·timeout **초 단위** 확인.
- [Plugins — Claude Code Docs](https://code.claude.com/docs/en/plugins) — 플러그인 `settings.json` permissions **무시**(→ 가드를 훅으로)·루트 `CLAUDE.md` **미로드**(→ SessionStart 주입)·`${CLAUDE_PLUGIN_ROOT}`·스킬 네임스페이스(`plugin:skill`) 확인.
- [Figma remote MCP server — Developer Docs](https://developers.figma.com/docs/figma-mcp-server/remote-server-installation/) — `.mcp.json` 의 `https://mcp.figma.com/mcp`(http transport) 가 현재 공식 엔드포인트임을 확인.
