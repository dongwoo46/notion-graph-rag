# TODO

- [ ] **meeting-room-reservation** — 회의실 예약 기능 전체 (B 하네스로 from-scratch 재구축)
  - source of truth: `docs/PRD.md`
  - target: `test-harness/mine/` (backend: `meeting_room/`, frontend: `web/`, tests: `tests/`)
  - ⚠️ 비교 실험: `test-harness/devkit/`(A=devkit 결과물)은 **읽지 말 것** — 독립 재구축이어야 공정
  - ⚠️ **git worktree 사용 금지** — 현재 브랜치에서 `test-harness/mine/` 에 직접 구현
  - project: `meeting-room`, feature: `reservation`
