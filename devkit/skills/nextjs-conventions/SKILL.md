---
name: nextjs-conventions
description: |
  Conventions for our Next.js (App Router) web stack — server/client component split, data fetching/caching,
  route handlers, and server actions — so `web` screens stay consistent and the design↔contract seam holds.
  Pairs with fastapi-conventions (backend) and verify-web (screenshot check). Triggers: nextjs, next.js, app router,
  server component, use client, route handler, server action, 데이터 패칭, 넥스트, 서버 컴포넌트, web 규약.
user-invocable: true
effort: high
allowed-tools:
  - Read
  - Write
  - Edit
  - Glob
  - Grep
---

# Next.js Conventions (web)

## Charter (locked)
<!-- devkit:charter:locked -->
`web` 플랫폼(Next.js)의 시작 규약. 서버/클라이언트 경계와 데이터 패칭을 일관되게 가져가고, 공유 FastAPI 응답모델을 계약으로 삼는다. 레포 실제에 맞춰 조정하는 출발점이며 과설계 금지. 이 구역은 사람만 수정한다(거버넌스 보호).
<!-- /devkit:charter:locked -->

Applies when `platform: web` (Next.js). Adjust specifics to the actual repo; this is the starting contract.

## Structure

- App Router (`app/`). Group by route/domain; colocate `page`/`layout`/`loading`/`error` with local components.
- **Server Components by default.** Add `"use client"` only at the leaf that needs interactivity/state/browser APIs — keep it as low in the tree as possible.
- Route handlers (`app/api/<domain>/route.ts`) only for web-only endpoints. The shared business contract lives in FastAPI (see `fastapi-conventions`) — don't duplicate business logic in route handlers.

## Data & contract

- Fetch on the server (Server Components / server actions) where possible; pass typed data down. The FastAPI response models are the contract — type the client to them, don't reshape ad hoc.
- Be explicit about caching (`fetch` cache/`revalidate`, `dynamic`); don't rely on defaults silently — state the freshness intent.
- Mutations via server actions or a typed client; validate at the boundary, trust internal calls.

## Boundaries (pairs with boundary-guard)

- Never import server-only modules into client components. Keep customer customization in **padded rooms** (see CLAUDE.template 경계·완충실), not in core route/layout code.

## Verify

- Close the loop with `/devkit:verify-web` (Playwright screenshot vs design). Map colors/spacing to our tokens (pairs with `/devkit:screen-from-image`).

## Avoid over-engineering

Only build what the screen/feature needs — no speculative abstractions, no extra config surface. A bug fix doesn't require refactoring surrounding code.

This skill sets `effort: high` — server/client boundary + data-flow decisions benefit from careful reasoning. (`fastapi-conventions` omits effort because it is always-on backend context; this is an action skill, so it sets one.)
