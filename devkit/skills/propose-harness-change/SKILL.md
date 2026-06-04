---
name: propose-harness-change
description: >
  하네스(스킬·훅·규칙·에이전트) 변경을 직접 적용하지 않고, 이유 문서(HTML)+패치+근거를 담은 제안 번들과 PR을 만든다.
  AI는 제안만, 승인·머지는 사람이 한다(티어 무관). TRIGGER: 반복되는 리뷰 피드백을 규칙/스킬로 승격하자는 판단,
  "하네스 고치자", "이 규칙 추가하자", "스킬 바꾸자", "컨벤션 룰로 만들자", 거버넌스 훅이 하네스 수정을 ask/deny 했을 때.
  DO NOT TRIGGER: 일반 앱 코드 수정, 안전·거버넌스 코어(guard.js·settings·거버넌스 훅·charter) 변경(이건 사람이 repo에서 직접).
user-invocable: true
effort: high
allowed-tools:
  - Read
  - Write
  - Glob
  - Grep
  - Bash
---

# Propose Harness Change (사람 승인 게이트)

## Charter (locked)
<!-- devkit:charter:locked -->
하네스를 AI가 직접 바꾸지 않는다. 제안 번들(why-doc·패치·근거)만 만들고 PR로 올린다. 승인·머지·배포는 사람이 한다(티어 무관). 안전·거버넌스 코어와 charter는 제안 대상이 아니다. 이 구역은 사람만 수정한다(거버넌스 보호).
<!-- /devkit:charter:locked -->

거버넌스 훅이 하네스 파일 직접 수정을 막으므로(ask/deny), **이 스킬이 하네스를 바꾸는 유일한 경로**입니다. 활성 하네스 파일은 절대 직접 편집하지 않습니다.

## 무엇을 만드나

```
.devkit/proposals/<id>/
  ├─ why.html        ← 변경 이유 문서 (/devkit:문서작성 구조)
  ├─ change.diff     ← 제안 패치 (적용하지 않음)
  └─ provenance.json ← 근거 findings/PR코멘트, 재현 횟수·컨텍스트 수, 영향 파일
```
그리고 devkit repo로 PR 1개. **PR은 열기만 — 머지는 사람.**

## 절차

1. **무엇을·왜** 파악: 반복된 리뷰 피드백/findings(`.devkit/findings`)이나 사용자 요청. 1~2회·단일 컨텍스트면 보류(성급한 일반화 금지) — 서로 다른 컨텍스트에서 반복될 때만 승격.
2. **결정적 우선**: 가능하면 prose 규칙이 아니라 lint 규칙·`guard.js` 패턴·OpenAPI diff로 떨어뜨린다. prose는 최소화(토큰). 더는 안 잡히는 규칙이면 **제거 제안**도 한다.
3. **패치 계획**: 변경 대상 파일과 정확한 diff를 만든다 — `.devkit/proposals/<id>/change.diff` 에 저장하고 **적용하지 않는다**.
4. **why.html 생성**: `/devkit:문서작성` 구조로 — Executive Summary → 문제(반복 패턴/근거) → 설계 결정(이 변경 채택, 대안 기각) → Design Detail(diff 요약) → Risk → Next Step.
5. **provenance.json**: 근거 findings 식별자, 재현 횟수·컨텍스트 수, 영향 파일, 제안 일시(사용자에게 받음).
6. **PR 생성**: 번들을 브랜치에 커밋하고 `gh pr create` 로 devkit repo에 PR. 본문에 why 요약 + 영향 파일. gh가 없으면 번들 경로와 수동 절차를 사용자에게 안내.
7. 사람이 PR에서 why+diff 검토 → 승인·패치 적용·머지 → version bump → `/plugin update` 로 팀 배포. 승인된 why.html은 repo `docs/changes/` 로 이동(영구 감사).

## 범위 밖 (제안 대상 아님)

`guard.js`·`settings.example.json`·거버넌스 훅·각 스킬 charter = 안전/거버넌스 코어. 이것은 사람이 devkit repo에서 직접 변경합니다(AI 제안 경로를 타지 않음).

## 주의

- 활성 하네스 파일을 직접 Write/Edit 하지 않는다(거버넌스 훅이 막음 — 정상).
- 측정 지표(findings 수 등)를 *목표*로 두지 않는다. 목표는 escaped-defect↓이지 findings-count↓가 아니다.
- 저장 경로·PR 생성 전 사용자에게 확인한다.
