---
name: screen-from-image
description: |
  Build a screen from a confirmed design image (wireframe snapshot / PNG export) when the Figma file is messy
  — pasted images, no components, no auto-layout — so Figma MCP's structural extraction is useless.
  Reconstructs the *rendered result* into our component library + design tokens. Input messiness must NOT
  propagate into code. Triggers: build from image, screen from image, implement this screenshot, 와이어프레임 구현,
  난잡한 피그마, 이미지 보고 구현, 스냅샷 구현, figma messy.
user-invocable: true
effort: high
---

# Screen From Image (vision-first)

## Charter (locked)
<!-- devkit:charter:locked -->
입력 난잡 ≠ 출력 난잡. 렌더된 결과만 계약으로 삼아 우리 디자인 토큰·컴포넌트로 재구성한다. 원본 레이어 구조·복붙 흔적은 코드에 전파하지 않는다. 이 구역은 사람만 수정한다(거버넌스 보호).
<!-- /devkit:charter:locked -->

For planner-made Figma that is structurally messy (copy-pasted images, no components/variables/auto-layout), do not route through Figma MCP — its layer-tree extraction will produce messy code. Treat the **rendered result as the contract**, not the layer tree.

## Core principle

Input messiness ≠ output messiness. Reconstruct what the image *shows* using our own component conventions and design tokens. Ignore the source's layer structure and copy-paste artifacts entirely.

## Steps

1. Take the confirmed design as an image (the user pastes/`@`-references a PNG, or you screenshot the Figma frame).
2. Read our design system: token source (CSS variables / Tailwind config / theme file) and existing components. Reuse components over inventing new ones.
3. Describe the screen from the image in structural terms (sections, hierarchy, spacing rhythm, states) — the structure the planner *should* have built.
4. Implement using our tokens and components. Map observed colors/type/spacing to the nearest existing tokens; flag genuinely missing tokens rather than hard-coding values.
5. Close the loop with the stack-appropriate verifier: `/devkit:verify-web` (web) or `/devkit:verify-mobile` (RN). List pixel/layout differences and fix.
6. Keep new files minimal; do not add abstractions or variants the screen doesn't need.

## When the Figma is actually clean

If components, variables, and auto-layout are present, prefer the Figma MCP path (`figma` server) to pull tokens/variables structurally, then still verify with the screenshot loop. (이 경로는 Figma MCP 가 필요하므로 frontmatter `allowed-tools` 를 비워 권한을 상속한다.)

This skill sets `effort: high` in frontmatter — the build step is vision + design judgment, and the model's vision is strong here, so give it room to reason.
