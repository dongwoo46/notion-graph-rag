# Changelog

devkit 하네스의 버전별 변경 이력. 하네스 변경은 `/devkit:propose-harness-change` → PR → 사람 승인·머지 → 여기에 기록 → version bump → `/plugin update` 로 배포된다. 승인된 변경의 "왜" 문서(HTML)는 [docs/changes/](docs/changes/) 에 남는다.

## 0.9.1
- **TOFU 메시지 정정 + 신뢰 경고 (외부 리뷰 2차).** 미신뢰 verifyCommand 차단 메시지가 "다시 종료하면 통과"로 오해를 줘 **"종료를 차단합니다 — 신뢰 등록 필요"**로 수정(`stop_hook_active` 가드로 같은 턴 2번째 Stop 은 통과하나 새 턴마다 다시 차단되므로). `trust-verify.js` 는 신뢰 등록 시 **명령이 셸로 자동 실행됨**을 명시하고, 셸 체이닝·네트워크·삭제 패턴이 있으면 경고(informed trust). *preset/argv 전면 전환은 보류 — TOFU 가 이미 명령 신뢰를 게이트하고, argv 는 프로젝트 코드 실행을 못 막으면서 compound 명령(`cd app && pytest`)을 깨뜨림. 잔여 강화는 실사용 로그 단계 항목.*

## 0.9.0
- **보안·크로스플랫폼 보강 (외부 코드 리뷰 반영).**
  - **verifyCommand 신뢰-온-최초-사용(TOFU).** `verify-gate.js` 가 미신뢰 repo의 임의 verifyCommand 를 Stop 시 자동 실행하던 문제 차단 — repo 밖 `~/.devkit/trusted-commands.json` 에 (프로젝트·명령)이 등록된 경우만 실행. 신뢰 등록 도구 `tools/trust-verify.js`(사람이 1회 실행) 추가.
  - **가드 크로스플랫폼(Bash + PowerShell).** Mac(Bash) 기본 + Windows(PowerShell) 예외 모두 커버 — `guard.js`·`pr-size-guard.js` 가 PowerShell 도구도 검사(hooks.json matcher `Bash|PowerShell`), `Remove-Item -Recurse -Force` 등 PS 파괴적 삭제 deny. settings.example.json 에 PowerShell deny/ask 규칙 추가. (git/SQL 패턴은 셸 무관이라 자동 커버.)
  - **collect-pr-comments 셸 인젝션 차단.** PR 번호 `/^\d+$/` 검증 + `execFileSync`(셸 없이)로 전환(record-findings 호출 포함).
  - **MCP 의존 스킬 allowed-tools 제거.** `verify-web`(Playwright MCP)·`screen-from-image`(Figma MCP) 의 frontmatter `allowed-tools` 제거 — SKILL.md allowed-tools 의 MCP 제한이 불안정(Claude Code 이슈)해 명시 allowlist 가 MCP 호출을 막을 수 있어 프로젝트/세션 권한을 상속.
  - 보류: Playwright `@latest` 핀 고정(⑤)은 의도적 always-current 라 미적용.

## 0.8.0
- **Agent Flywheel Phase 2 — 수집 인프라 착수(분석은 보류).** findings 를 휘발시키지 않고 구조화 기록하는 append-only 원장 `.devkit/findings/ledger.jsonl` + `tools/record-findings.js`(spec-reviewer 가 best-effort 기록; 같은 finding 이 다른 `context` 에서 반복되면 같은 `id` → 재발 신호)·`tools/collect-pr-comments.js`(gh 로 PR 코멘트 적재). spec-reviewer 에 기록 단계 추가(읽기전용 유지·인플레이션 금지). 스키마·흐름: `docs/findings-ledger.md`. **반복 패턴 분석기·자동 규칙 제안은 실제 findings 축적 후** — 데이터 0에서 클러스터링은 공회전 + 성급한 일반화 위험.
- `.gitignore` 추가(`.devkit/`·`.claude/`·node_modules) — 플러그인 repo 가 dev 중 생성된 원장/프로파일을 커밋하지 않게(소비 프로젝트는 findings 공유 위해 커밋 권장).
- README 배경 (a)/(b) 중립 보정 — 플랫폼이 규모를 정하지 않음(웹도 대규모면 T2, 스케일은 tier).

## 0.7.0
- **백로그 실행 — 컨벤션 스킬 + 계약 diff 도구.** `nextjs-conventions`(web/Next.js)·`rn-conventions`(RN) 스킬 추가(시작 규약, 레포에 맞춰 조정 — fastapi-conventions 와 동일 패턴, 단 액션성이라 effort 설정). **`tools/openapi-diff.js`** — 두 OpenAPI 스키마의 breaking 변경(endpoint/응답필드 제거·필수 파라미터/필드 추가·파라미터 필수화)을 exit 1 로 보고(verifyCommand/CI 연결용); fastapi-conventions·CLAUDE.template 에 연결.
- **백로그 정본화·축소.** README 백로그를 거버넌스 Flywheel Phase 2/3 만 남김. CI 게이트(pytest·스크린샷 diff·openapi-diff·spec-reviewer 자동화)·Percy·BrowserStack·EAS 는 **"팀 CI/계정 생길 때 연결하는 배포 단계 운영"**으로 재분류(플러그인 백로그 아님). 추측성 항목(모델링 SSOT·동료 slop judge·컨텍스트 예산 sprint) 제거(boundaries 가 부분 충족하거나 CI 의존).
- **버전 일관성 체크(근본 원인 대응).** `tools/check-version.js` — plugin.json 정본 대비 marketplace·README 제목·requirements 푸터의 버전 표기 일치를 검증(불일치 exit 1, CI/version-bump 게이트용). 0.6.0·0.7.0 에서 제목/푸터가 두 번 드리프트한 것을 결정적 체크로 승격(이번에 표기도 0.7.0 현행화).
- **README 온보딩 보강.** "▶️ 개발자 첫 작업 흐름(day-1)" 7단계 + "🔎 외부 검증(설계 근거)" 섹션 추가 — 동작 전제를 공식 문서로 교차검증한 출처(Opus 4.8 프롬프트 가이드·Claude Code skills/hooks/plugins·Figma remote MCP)를 명시.
- **desktop 사전 스캐폴딩 제거 + 새 스택 확장 경로.** desktop-install 의 감지·인터뷰 옵션·verify 카드·백로그 항목 제거 — 미리 만들지 않고 발생 시 확장. README "🧩 새 스택 확장"(감지 1줄 + 검증기 재사용/추가 + 필요 시 conventions 스킬)로 명문화. 강제 훅은 platform 무관이라 확장 저비용.

## 0.6.0
- **아키텍처 경계 강제(③) + 완충실/하중 모델(①).** 새 훅 `boundary-guard.js`(PreToolUse Write|Edit) — 편집 내용의 import 를 보고 `stack-profile.json` 의 `boundaries.rules` 위반(예: 코어가 완충실/커스터마이즈를 import)을 ask. 코어/완충실 분류(`boundaries.core`/`paddedRooms`)는 SessionStart 가 주입해 "어디서 자율·어디서 신중"을 모델에 알림. 고객 커스터마이즈는 완충실에 가두는 규율을 CLAUDE.template 에 문서화.
- **작은 PR 규율(②).** 새 훅 `pr-size-guard.js`(PreToolUse Bash) — `git commit` 시 스테이지 diff 가 임계(기본 800줄/25파일, `prMaxLines`/`prMaxFiles` 로 조정)를 넘으면 "PR 은 주의의 단위 — 작은/stacked PR 로 쪼개라" ask. 둘 다 설정 없으면 무동작·fail-safe.
- 거버넌스: 두 신규 훅을 `governance-guard` 안전코어로 보호(repo 외 동일 이름 앱 파일은 무영향). CLAUDE.template 에 "경계·완충실" 섹션 + 작은 PR 규칙, README 작동방식·트리·백로그 반영.
- 백로그 추가(④⑤⑥): 저지 CI 자동 게이트화 · 압축 모델링 SSOT · 동료 산출물 slop 저지. (출처: "LLM 시대의 엔지니어링" 검토 — 휴먼 컨텍스트 희소·slop-feeds-slop·모델링은 인간·자동 방어층.)

## 0.5.3
- **fail-open 보강 — T2 징후 시 tier 설정 경고.** `session-start.js` 가 다도메인 모노레포(`apps/`·`services/` 하위 2개+) 또는 풀스택(프론트+FastAPI) 계약 구조를 감지하면, tier 미설정 시 "tier:2 에서만 강제가 작동한다"는 경고를 주입(fail-open 방지). tier 가 명시(0/1/2)돼 있으면 사용자 선택 존중 — 경고 안 함. 휴리스틱은 가볍고 fail-safe(오류 시 무경고).
- **문서 정합화.** README·requirements HTML 버전 표기 현행화(→0.5.3), README 파일트리에 `LICENSE` 추가, README·CLAUDE.template 에 fail-open 경고 설명 반영. (거버넌스 설계서의 `v0.5.0 Phase 1` 표기는 Phase 1 이 실제로 0.5.0 에서 완료된 사실이라 유지.)

## 0.5.2
- **플랫폼·스케일 디커플(Option A).** `platform` 에서 스케일 의미를 분리 — `web-internal` → `web` 로 일반화(Next.js 사내 툴부터 대규모 웹서비스까지 포함, 규모는 `tier` 가 전담). T2 라벨도 "메인앱(RN)" 고정에서 **"대규모·다도메인·고정합성(RN 메인앱 또는 대규모 웹서비스)"**으로 플랫폼 중립화. 강제(guard·verify-gate)는 원래 tier-only라 동작 변화 없음 — 모델·라벨·문구만 정리. (session-start·guard·CLAUDE.template·README·stack-detect/interview·verify-web·fastapi-conventions·requirements HTML)
- *마이그레이션:* 기존 `stack-profile.json` 의 `"platform": "web-internal"` 은 `"web"` 으로 바꾸면 됨(안 바꿔도 tier 강제·verify-web 라우팅은 그대로 동작).

## 0.5.1
- **거버넌스 가드 오탐 수정(F1).** `governance-guard.js` 안전코어 잠금이 파일명(`guard.js` 등)만으로 모든 경로를 deny 하던 문제 수정 — `.claude/hooks/` 경로 또는 devkit 레포 안일 때만 잠근다(`.claude/settings.json` 플로어 잠금은 전역 유지). 앱 코드에 우연히 같은 이름 파일이 있어도 막지 않는다.
- **T2 검증 게이트 가이드 보강(F2).** `verifyCommand` 는 Stop 게이트가 매 턴 종료마다 실행하므로 full 스위트가 아닌 빠른 smoke 체크를 권장하도록 문구 정리(verify-gate · CLAUDE.template · stack-detect/interview).
- **거버넌스 설계서 정리.** baseline 측정 전제(도입 전 2~4주)는 필수 목표가 아니라 선택이므로 설계서에서 제거.
- **라이선스 명확화(사내 전용).** 템플릿 기본값으로 들어가 있던 MIT 표기를 제거하고 `plugin.json` license 를 `UNLICENSED` 로 변경, "사내 한정·무단 외부 배포 금지" `LICENSE` 파일 추가. (devkit 는 외부 공개용이 아니라 allosta 사내 독점 자산.)

## 0.5.0
- **거버넌스 & Agent Flywheel(Phase 1).** 하네스 자가수정을 통제: `hooks/governance-guard.js`(PreToolUse Write|Edit) — 안전/거버넌스 코어는 deny, 그 외 하네스 파일은 ask, charter 구역은 deny. AI는 제안만, 사람이 승인(티어 무관).
- `skills/propose-harness-change` — 하네스 변경을 why.html + change.diff + provenance 번들 + PR로 제안(미적용).
- 모든 스킬 + spec-reviewer 에 `## Charter (locked)` 추가(의도 고정, 드리프트 방지).
- `CHANGELOG.md` + `docs/changes/` 감사 추적 규약 추가.

## 0.4.0
- 팀 전역 지침 통합(커뮤니케이션·안전·네이밍·테스트·근본 원인·재사용·컨텍스트 리셋·워크플로우)을 CLAUDE.template + SessionStart 디지스트에.
- guard.js 안전 강제 확장: `git push --force`/`DROP`/`--accept-data-loss` deny, SQL `UPDATE`/`DELETE` ask. (`--force` 는 git push로 한정.)
- 컨텍스트 리셋 경고를 SessionStart `source=resume/compact` 에서만 주입.
- `문서작성` 스킬 추가(의사결정 중심 → HTML).

## 0.3.0
- 팀 운영 모델 v1 확정(레이어 분할·worktree-per-domain·T2 조건부 리뷰·CI 단계적).
- 문서 한글화·시각화·구조화(README·CLAUDE.template·요구사항 HTML).

## 0.2.0
- 감사 후 재빌드: 플러그인 settings.json permissions 무시 → `guard.js`(PreToolUse) + `settings.example.json`. PostToolUse 컨텍스트 주입 불가 → `verify-gate.js`(Stop, T2). 죽은 $schema URL 수정. 훅 timeout 초 단위 수정.
- 공통층을 SessionStart 주입 + `CLAUDE.template.md` 로 전달. Tier 4차원 연결.

## 0.1.0
- 초기 MVP: 스택 프로파일 분기, 난잡-Figma 비전 우선 빌드, 스택별 화면 검증, spec-reviewer.
