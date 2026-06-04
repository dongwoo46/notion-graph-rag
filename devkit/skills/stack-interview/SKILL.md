---
name: stack-interview
description: |
  Interview the user to set the stack profile when detection is impossible (empty/new repo) or ambiguous.
  Use AskUserQuestion; write the result to .claude/stack-profile.json. This is the fallback for /devkit:stack-detect.
  Triggers: stack interview, choose stack, new project stack, set profile, 스택 인터뷰, 스택 선택, 신규 프로젝트 스택.
user-invocable: true
effort: low
allowed-tools:
  - AskUserQuestion
  - Read
  - Write
---

# Stack Interview

## Charter (locked)
<!-- devkit:charter:locked -->
감지가 불가능할 때만 도는 폴백. 매니페스트가 답할 수 있는 것은 묻지 않는다. 최소 질문으로 프로파일을 정한다. 이 구역은 사람만 수정한다(거버넌스 보호).
<!-- /devkit:charter:locked -->

Only run when `/devkit:stack-detect` could not resolve a profile. Keep it to two questions; do not ask anything a manifest could answer.

## Steps

1. Ask platform with `AskUserQuestion`:
   - Question: "What kind of project is this?"
   - Options: `모바일 앱 (React Native / Expo)`, `웹 (Next.js 등 — 사내 툴/대규모 서비스)`, `기타`
2. Ask backend with `AskUserQuestion`:
   - Question: "Backend stack?"
   - Options: `FastAPI (PostgreSQL)`, `기타`
3. (Optional, only if relevant) Ask tier:
   - Options: `단독 자율 작업 (T0)`, `소~중 기능 (T1)`, `대규모 · 다도메인 · 고정합성 (T2)`
4. Map answers → `platform` (`mobile` / `web`; record `기타` under the user's own name), `backend` (`fastapi` / other), `tier` (0/1/2).
5. If `tier` is 2, optionally ask for a `verifyCommand` (the check the T2 Stop gate runs before "done"). It runs at every turn-end, so prefer a FAST smoke check (e.g. `pytest -q tests/smoke`, `maestro test .maestro/smoke.yaml`), not a full suite. Record it (or `null`).
6. Write `.claude/stack-profile.json` with `"confidence": "user-confirmed"` and `"detectedFrom": ["interview"]`.
7. Confirm the profile in one line and point to the matching conventions + verifier skill.

Note: on `기타` (platform or backend), still record the profile and tell the user that conventions/verifier for that stack are added **when the stack actually appears** (not pre-built) — so the branch is acknowledged, not a dead end. See README "새 스택 확장".

This skill sets `effort: low` in frontmatter — the interview is a short, mechanical branch.
