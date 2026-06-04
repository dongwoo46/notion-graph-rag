# findings 원장 (`.devkit/findings`) — Agent Flywheel Phase 2 (수집)

리뷰에서 나온 findings 를 휘발시키지 않고 구조화 기록하는 **append-only 원장**. **지금은 "수집"만** 켜져 있습니다 — 반복 패턴 분석기·자동 규칙 제안은 실제 findings 가 쌓인 뒤 착수합니다(데이터 0에서 클러스터링은 공회전 + 성급한 일반화 위험; [거버넌스 설계서](agent-flywheel-governance.html) Phase 2/3).

## 위치·형식

- `<devkit 를 쓰는 프로젝트>/.devkit/findings/ledger.jsonl` — 한 줄 = JSON 1건, append-only. **devkit 플러그인 repo 가 아니라 소비 프로젝트**에 생성됩니다(플러그인 repo 는 `.gitignore` 로 `.devkit/` 제외).
- 팀 전체 플라이휠을 돌리려면 소비 프로젝트에서 이 원장을 **커밋해 공유**하는 걸 권장(분석기가 모두의 findings 를 봐야 함). 개인 실험이면 gitignore.

## 스키마 (`tools/record-findings.js` 가 채움)

| 필드 | 값 |
|---|---|
| `id` | `category\|title\|file` 의 content hash — **같은 finding 이 다른 `context` 에서 반복되는 것이 규칙 승격 신호** |
| `ts` | ISO 타임스탬프 |
| `source` | `spec-reviewer` · `pr-comment` |
| `category` | `convention` · `architecture` · `correctness` · `other` |
| `severity` / `confidence` | `low` · `med` · `high` |
| `title` / `file` / `context` / `detail` | 요약 · 위치(`file:line`) · PR/브랜치 ID · 상세 |

## 채우는 법

- **spec-reviewer** — 리뷰 후 confirmed findings 를 best-effort 기록(아래). *findings 수를 목표로 만들지 않음* — 인플레이션 금지(목표는 escaped-defect↓이지 findings-count↑ 아님).
  ```
  echo '[{"category":"architecture","severity":"high","confidence":"med","title":"...","file":"app/api/x.py:10","context":"PR-123"}]' \
    | node "$CLAUDE_PLUGIN_ROOT/tools/record-findings.js"
  ```
- **사람 PR 코멘트** — `node tools/collect-pr-comments.js <PR번호>` (gh 필요). 사람 코멘트는 free text 라 `category: other`.

## 보류된 작업 (분석기) — 백로그

수집(위)은 켰지만 **분석·자동 규칙 제안 절반은 일부러 보류**했습니다. 나중에 이어서 고도화할 수 있도록 *무엇을·왜 보류했고·언제·어떻게 잇는지*를 남깁니다.

### 무엇이 보류됐나
1. **반복 패턴 분석기** (`tools/findings-analyze.js`, 미작성) — 원장을 읽어 `id` 로 묶고, **같은 `id` 가 몇 개의 *서로 다른* `context` 에서 재발했는지** 세어 "규칙 후보"를 순위화(재발 context 수 × 심각도). provenance(어떤 finding·어느 context·파일) 포함.
2. **결정적 체크 우선 제안** — 후보를 가능하면 prose 가 아니라 lint/`guard.js` 패턴/`boundary-guard.rules`/도구/OpenAPI diff 로 떨어뜨려 `/devkit:propose-harness-change` 에 투입. correctness 류는 prose/테스트로.

### 왜 *일부러* 보류했나 (맥락)
- **데이터 의존.** 클러스터링은 *서로 다른 context 에서 재발*을 봐야 의미가 있다. findings 가 0~소수면 분석기는 아무것도 못 찾거나 **우연한 패턴**을 잡는다.
- **성급한 일반화 = 설계서가 명시한 역효과.** 우연한 1회 패턴을 규칙화하면 *틀린 규칙*이 팀 전체로 전파된다([설계서](agent-flywheel-governance.html) Risk 표). 데이터 없이 분석기를 켜는 건 이 함정에 자진해 들어가는 것.
- **devkit 자기 원칙과의 일관성.** "손으로 두 번 한 것만 승격" — 분석기는 *그 승격을 자동화*하는 건데, 그 "두 번(다른 context)" 이 실제로 일어나야 한다. 데이터 전에 만들면 *자기가 강제하려는 원칙을 자기가 위반*.
- **reward-hacking 인접.** "findings 묶음 → 규칙 생성" 을 잘하려 최적화하면 과다 기록·저품질 규칙으로 흐를 수 있다. 목표는 **escaped-defect↓ 이지 findings-count↑ 아님** — 이 측정 규율(Phase 3)이 같이 있어야 분석기를 안전하게 만들 수 있어, *측정과 함께/그 뒤*에 놓는 게 맞다.
- **결정성 가능 여부 미지.** 어떤 findings 가 기계화 가능한지(→ 결정적 체크)는 *실제 재발 findings 를 봐야* 안다. 추상적으로 후보→체크 매핑을 설계하면 *틀린 추상화*를 만들 위험.

### 언제 이어받나 (트리거)
원장에 **같은 `id` 가 2~3개 이상의 서로 다른 `context` 에서 반복**해 보이기 시작할 때(대략 실사용 몇 주~수십 PR). "재발이 눈으로 보이면" 그걸 기계화할 차례.

### 어떻게 이어받나 (다음 세션용 단계)
1. `tools/findings-analyze.js` 작성 — ledger 읽기 → `id` 그룹 → distinct `context` 수 카운트 → 임계(예: ≥N개 다른 context) 넘는 것만 후보 → 순위·provenance 출력.
2. 후보 분류 — 컨벤션/아키텍처/import → 결정적 체크 후보, correctness → prose/테스트.
3. `/devkit:propose-harness-change` 에 투입(why.html+diff+provenance+PR, **미적용·사람 승인**). 분석기는 절대 자동 적용 안 함.
4. **재상정 방지** — 이미 기각된 후보가 매 실행마다 다시 뜨지 않게 `.devkit/findings/decided.json` 같은 "결정됨" 집합을 둔다.
5. (Phase 3) 승격된 규칙에 provenance 태그 → 더는 안 잡히는 규칙은 **프루닝**, 측정은 escaped-defect·재발률(외부 PR/CI 데이터).

### 가져갈 가드레일 (재개 시 함정 재발 방지)
- **raw count 아니라 N-different-contexts 임계** — 단일 context 과적합 차단.
- **결정적 체크 우선**(토큰린·비게임성), prose 는 최소.
- **항상 사람 승인에서 끝**(propose-harness-change), 자동 적용 0.
- **escaped-defect↓ 목표**, findings-count↑ 를 타깃으로 두지 않음.
- **안전·거버넌스 코어·charter 는 절대 안 건드림.**
