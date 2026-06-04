# docs/changes — 하네스 변경 감사 추적

승인된 하네스 변경의 **"왜" 문서**(HTML)를 모아 둡니다. 팀 누구나 "이 규칙/스킬이 왜, 언제, 어떤 findings 때문에 생겼는지"를 추적할 수 있어야 합니다.

## 규약

- 파일명: `<version>-<slug>.html` (예: `0.6.0-naming-lint-rule.html`).
- 출처: `/devkit:propose-harness-change` 가 만든 `.devkit/proposals/<id>/why.html`. PR 승인·머지 시 이 디렉터리로 이동.
- 각 문서는 [CHANGELOG.md](../../CHANGELOG.md) 의 해당 버전 항목과 연결됩니다.

## 흐름

```
반복 findings → /devkit:propose-harness-change (why.html + change.diff + provenance)
  → PR → 사람 승인·패치 적용·머지 → version bump → 여기로 why.html 이동 → /plugin update 배포
```

자세한 거버넌스 설계는 [agent-flywheel-governance.html](../agent-flywheel-governance.html) 참고.
