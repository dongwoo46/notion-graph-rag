---
name: stack-detect
description: |
  Detect the project's stack profile from manifests and write it to .claude/stack-profile.json.
  Detect-first: only fall back to /devkit:stack-interview when the repo is empty or signals conflict.
  Triggers: stack detect, detect stack, which stack, profile this project, 스택 감지, 프로파일, 이 프로젝트 스택.
user-invocable: true
effort: low
allowed-tools:
  - Read
  - Glob
  - Grep
  - Write
---

# Stack Detect

## Charter (locked)
<!-- devkit:charter:locked -->
감지 우선으로 stack-profile을 정하는 기계적 스킬. 코드가 드러내는 것은 묻지 않는다. 감지 불가/충돌일 때만 stack-interview로 폴백. 이 구역은 사람만 수정한다(거버넌스 보호).
<!-- /devkit:charter:locked -->

Determine the platform + backend profile so the right conventions and verifier activate. Prefer detection over asking — never ask what the code already reveals.

## Detection signatures

Read the manifests, then map:

| Signature | platform |
|---|---|
| `package.json` deps include `expo` or `react-native` | `mobile` |
| `package.json` deps include `next` | `web` |

| Signature | backend |
|---|---|
| `pyproject.toml` / `requirements*.txt` includes `fastapi` | `fastapi` |
| `package.json` includes a server framework (`express`, `nestjs`, …) | note it, but flag as non-standard |

A new stack (e.g. Tauri/Electron desktop, another server) is not pre-built: record the detected platform under its own name and add a conventions/verifier only when the stack actually appears (see README "새 스택 확장"). Don't scaffold ahead of need.

Also infer `tier` (0 = single autonomous screen/task, 1 = small multi-file feature, 2 = main app / Figma-fidelity / multi-domain) from repo size and structure; when unsure, leave `tier` null and proceed.

## Steps

1. Glob for `package.json`, `pyproject.toml`, `requirements*.txt`, `tauri.conf.json` at the repo root and one level into a monorepo (`apps/*`, `services/*`, `frontend/`, `backend/`).
2. Resolve `platform` and `backend` from the table. A monorepo may yield more than one platform — record them as a list.
3. Write `.claude/stack-profile.json`:
   ```json
   { "platform": "mobile", "backend": "fastapi", "tier": 2, "verifyCommand": null, "detectedFrom": ["app/package.json", "api/pyproject.toml"], "confidence": "high" }
   ```
   `verifyCommand` (optional) is the check the T2 Stop gate runs before allowing "done". It runs at every turn-end, so make it a FAST smoke check — a small test target or a light screenshot-diff (e.g. `pytest -q tests/smoke`, `maestro test .maestro/smoke.yaml`), not a full suite. Leave `null` if none exists yet; set it when the project has a runnable check.
4. If no manifest is found (empty/new repo) or signals conflict (`confidence: low`), tell the user and suggest `/devkit:stack-interview`. Do not guess silently.
5. Report the resolved profile in one line.

This skill sets `effort: low` in frontmatter — detection is mechanical inspection.
