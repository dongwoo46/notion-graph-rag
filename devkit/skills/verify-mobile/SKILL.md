---
name: verify-mobile
description: |
  Close the visual verification loop for React Native / Expo: drive the app with a Maestro YAML flow on a
  simulator/emulator, capture screenshots, compare against the confirmed design, and fix until it matches.
  Maestro is a CLI (run via Bash), not an MCP. Triggers: verify mobile, maestro, RN screenshot, simulator check,
  모바일 검증, 메스트로, 시뮬레이터 대조, 앱 화면 검증.
user-invocable: true
effort: high
allowed-tools:
  - Read
  - Write
  - Edit
  - Bash
  - Glob
  - Grep
---

# Verify Mobile (Maestro)

## Charter (locked)
<!-- devkit:charter:locked -->
RN/Expo 네이티브 화면을 시뮬레이터 스크린샷으로 디자인과 대조해 닫는다. 웹 스크린샷 루프를 네이티브에 적용하지 않는다. 성공 단언 대신 증거(스크린샷+diff)를 낸다. 이 구역은 사람만 수정한다(거버넌스 보호).
<!-- /devkit:charter:locked -->

The verifier for `platform: mobile`. The web screenshot loop does not apply to native RN screens; Maestro drives a real simulator/emulator and captures screenshots.

## Why Maestro

YAML-driven, no native build wiring required, stays outside the project (no build-process impact), built-in Expo support, and it captures a screenshot at each step plus a flow recording — so a failure shows exactly what the screen looked like. For pure-native E2E that needs a built binary, Detox on EAS Build is the alternative; Playwright is only for Expo Web/WebView.

## Steps

1. Ensure Maestro is installed (`maestro --version`; if missing, point the user to install it — it is a host CLI, not an npm dep). Boot a simulator/emulator and the Expo/RN app.
2. Write a minimal Maestro flow (`.maestro/<screen>.yaml`) that navigates to the target screen and calls `takeScreenshot`.
3. Run it via Bash: `maestro test .maestro/<screen>.yaml`. Collect the screenshot output.
4. Compare against the confirmed design image; report concrete differences (layout, spacing, tokens, states, navigation).
5. Fix in code, re-run the flow, re-compare. Iterate until it matches.
6. Report the final screenshot + diff list as evidence.

For release gates, add real-device validation (BrowserStack) and, if visual regression is needed, pair Maestro with Percy snapshots (backlog).

This skill sets `effort: high` in frontmatter — the comparison/fix loop benefits from careful reasoning.
