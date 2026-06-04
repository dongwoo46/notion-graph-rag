---
name: verify-web
description: |
  Close the visual verification loop for web (Next.js / Expo Web): render the implemented screen, screenshot it
  with the Playwright MCP, compare against the confirmed design, list differences, and fix until it matches.
  Triggers: verify web, screenshot diff, compare to design, visual check web, 웹 검증, 스크린샷 대조, 디자인 대조, 화면 검증 웹.
user-invocable: true
effort: high
---

# Verify Web (screenshot diff)

## Charter (locked)
<!-- devkit:charter:locked -->
"looks done"을 스크린샷 대조로 pass/fail로 바꾼다. 차이는 디자인 토큰 기준으로 보고하고, 성공을 단언하지 말고 증거(스크린샷+diff)를 낸다. 네이티브 RN에는 적용하지 않는다. 이 구역은 사람만 수정한다(거버넌스 보호).
<!-- /devkit:charter:locked -->

The verifier for `platform: web` (and Expo Web surfaces). Turns "looks done" into a pass/fail the model can read.

> 이 스킬은 **Playwright MCP** 가 필요합니다. frontmatter `allowed-tools` 는 의도적으로 비워 프로젝트/세션 권한을 상속합니다 — SKILL.md `allowed-tools` 는 MCP 도구 제한이 불안정해(Claude Code 이슈) 명시 allowlist 가 MCP 호출을 막을 수 있기 때문.

## Steps

1. Ensure the dev server is running (start it via the project's run command if not).
2. Use the `playwright` MCP to navigate to the screen and capture a screenshot at the target viewport(s).
3. Compare the screenshot against the confirmed design image. Report concrete differences: layout, spacing, color/token mismatches, missing states, typography.
4. Fix the differences in code, then re-screenshot and re-compare. Iterate until it matches or the remaining gaps are intentional.
5. Report the final screenshot plus the diff list as evidence — do not just assert success.

Token/layout differences should be expressed against our design tokens, not pixel guesses (pairs with `/devkit:screen-from-image`).

This skill sets `effort: high` in frontmatter — visual comparison benefits from careful reasoning.

## Not for mobile

React Native native screens are not web-renderable. Use `/devkit:verify-mobile` (Maestro) instead. Playwright only covers Expo Web / WebView surfaces.
