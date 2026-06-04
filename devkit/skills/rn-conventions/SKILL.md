---
name: rn-conventions
description: |
  Conventions for our React Native / Expo (`mobile`) stack — navigation, screen/component structure, a typed API
  client against the shared FastAPI contract, and platform-correct patterns — so multi-developer screen work stays
  consistent and matches Figma. Pairs with verify-mobile (Maestro) and fastapi-conventions. Triggers: react native,
  rn, expo, expo router, navigation, 네이티브, 모바일 컨벤션, RN 화면, 모바일 규약.
user-invocable: true
effort: high
allowed-tools:
  - Read
  - Write
  - Edit
  - Glob
  - Grep
---

# React Native Conventions (mobile)

## Charter (locked)
<!-- devkit:charter:locked -->
`mobile` 플랫폼(RN/Expo)의 시작 규약. 화면/네비게이션 구조와 공유 FastAPI 계약에 대한 타입 클라이언트를 일관되게. 레포 실제에 맞춰 조정하는 출발점이며 과설계 금지. 이 구역은 사람만 수정한다(거버넌스 보호).
<!-- /devkit:charter:locked -->

Applies when `platform: mobile`. Adjust specifics to the actual repo; this is the starting contract.

## Structure

- Screens under a clear feature/domain layout (e.g. `src/screens/<domain>/`); shared UI in `src/components/`. One screen cluster = one developer (team model v1).
- Navigation centralized (Expo Router or React Navigation) with **typed routes/params** — don't scatter navigation strings.
- Design tokens in one theme source; map Figma values to tokens, don't hard-code (pairs with `/devkit:screen-from-image`).

## Data & contract

- One **typed API client** against the shared FastAPI response models — that is the contract. Don't reshape responses per screen.
- Keep network/state out of presentational components; validate at the boundary.

## Platform correctness

- Respect safe areas and iOS/Android differences; virtualize long lists; don't block the JS thread with heavy work.

## Boundaries (pairs with boundary-guard)

- Keep customer customization in **padded rooms**, not in core navigation/contract code.

## Verify

- Close the loop with `/devkit:verify-mobile` (Maestro simulator screenshot vs design). Report concrete diffs + evidence; don't assert success.

## Avoid over-engineering

Only build what the screen needs — no speculative abstractions or variants.

This skill sets `effort: high` — screen/navigation structure + Figma fidelity benefit from careful reasoning.
