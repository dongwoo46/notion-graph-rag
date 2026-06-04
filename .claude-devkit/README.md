# devkit 하네스 사용 설명서

이 `.claude/` 디렉터리는 devkit 하네스를 Claude Code 프로젝트에 직접 이식한 것입니다.  
플러그인 설치 없이 `.claude/` 아래 파일만으로 동일한 하네스 기능이 작동합니다.

---

## 디렉터리 구조

```
.claude/
├── settings.json          훅 설정 + 권한 deny/ask 플로어
├── settings.local.json    MCP 서버 활성화 제어 (figma/playwright 기본 비활성)
├── stack-profile.json     이 프로젝트의 스택·Tier 설정
├── hooks/                 자동 실행 훅 (Claude가 도구를 쓸 때마다 실행)
├── commands/              슬래시 커맨드 (직접 호출 가능)
├── agents/                서브에이전트 정의
└── tools/                 JS 유틸리티 (훅/스킬에서 호출)
```

---

## 훅 — 자동 실행 안전장치

훅은 설정을 마치면 자동으로 작동합니다. 별도 호출 불필요.

| 훅 파일 | 실행 시점 | 역할 |
|---|---|---|
| `hooks/session-start.js` | 세션 시작 시 | 팀 원칙·Tier 정책·리셋 경고 자동 주입 |
| `hooks/guard.js` | Bash/PowerShell 명령 전 | `rm -rf`, force push, DROP 등 위험 명령 차단 |
| `hooks/pr-size-guard.js` | git commit 전 | 커밋이 너무 크면(800줄/25파일↑) 경고 |
| `hooks/governance-guard.js` | Write/Edit 전 | 하네스 파일(훅·스킬·설정) 직접 수정 차단 |
| `hooks/boundary-guard.js` | Write/Edit 전 | `stack-profile.json`에 정의된 의존성 경계 위반 감지 |
| `hooks/verify-gate.js` | 세션 종료(Stop) 시 | T2에서 `verifyCommand` 통과 전 종료 차단 |

---

## 스킬 — 직접 호출하는 커맨드

채팅창에서 `/스킬명` 으로 호출합니다.

| 커맨드 | 역할 |
|---|---|
| `/stack-detect` | 이 프로젝트의 스택을 자동 감지해 `stack-profile.json` 생성 |
| `/stack-interview` | 스택 감지 실패 시 질문으로 `stack-profile.json` 작성 |
| `/verify-web` | Playwright 스크린샷으로 디자인↔구현 대조 |
| `/verify-mobile` | Maestro 시뮬레이터 스크린샷으로 디자인↔구현 대조 |
| `/screen-from-image` | 난잡 Figma 대응 — 렌더 결과를 계약으로 삼아 구현 |
| `/fastapi-conventions` | FastAPI 백엔드 계약 규약 적용 |
| `/nextjs-conventions` | Next.js 프론트엔드 규약 적용 |
| `/rn-conventions` | React Native 규약 적용 |
| `/문서작성` | 의사결정 중심 기술 문서를 HTML로 생성 |
| `/propose-harness-change` | 하네스 변경을 why-doc + diff 제안으로 (직접 수정 대신) |

---

## stack-profile.json 설정

`.claude/stack-profile.json`이 하네스의 핵심 설정 파일입니다.

```json
{
  "platform": "backend",        // "web" | "mobile" | "backend"
  "backend": "python",          // "fastapi" | "python" | 기타
  "tier": 0,                    // 0 | 1 | 2 (아래 Tier 설명 참고)
  "verifyCommand": "pytest -q", // T2에서만 유효. Stop 시 자동 실행할 검증 명령
  "prMaxLines": 800,            // 커밋 경고 줄 수 임계값 (기본 800)
  "prMaxFiles": 25              // 커밋 경고 파일 수 임계값 (기본 25)
}
```

### Tier 선택 기준

| Tier | 언제 | 동작 |
|---|---|---|
| **T0** | 혼자·단일 화면·프로토타입 | 바로 구현. 서브에이전트 자제. 검증=셀프체크 |
| **T1** | 단독 다중파일 기능 | 짧은 계획 먼저. 스크린샷/테스트 권장 |
| **T2** | 다인·다도메인·높은 정합성 | 계획 합의 후 착수. verifyCommand 게이트 필수 |

---

## T2 verifyCommand 신뢰 등록

T2에서 `verifyCommand`를 설정한 경우, 처음 한 번 신뢰 등록이 필요합니다.  
(악성 repo가 종료 시 임의 명령을 자동 실행하는 것을 막기 위한 TOFU 보안)

```bash
node "$CLAUDE_PROJECT_DIR/.claude/tools/trust-verify.js"
```

신뢰 정보는 `~/.devkit/trusted-commands.json`에 저장됩니다 (repo 밖).

---

## 경계(boundaries) 설정 — 고급

`stack-profile.json`에 경계 규칙을 추가하면 `boundary-guard`가 import 위반을 감지합니다.

```json
{
  "boundaries": {
    "core": ["src/domain/**"],
    "paddedRooms": ["src/adapters/**"],
    "rules": [
      {
        "from": "src/domain/**",
        "denyImport": "src/adapters/",
        "why": "도메인이 어댑터에 의존 금지"
      }
    ]
  }
}
```

---

## tools — 스킬·에이전트에서 사용하는 유틸

직접 호출도 가능합니다.

```bash
# T2 verifyCommand 신뢰 등록
node ".claude/tools/trust-verify.js"

# OpenAPI 스키마 breaking change 감지 (exit 1 = 변경 있음)
node ".claude/tools/openapi-diff.js" old.json new.json

# findings 원장에 리뷰 결과 기록
echo '[{"category":"correctness","severity":"high","title":"..."}]' \
  | node ".claude/tools/record-findings.js"

# 플러그인/README 버전 일치 확인
node ".claude/tools/check-version.js"

# PR 코멘트 수집 (Agent Flywheel Phase 2)
node ".claude/tools/collect-pr-comments.js"
```

---

## 하네스 파일 수정 방법

**직접 수정하지 마세요.** `governance-guard`가 차단합니다.

수정이 필요하면 `/propose-harness-change`로 제안하세요.  
→ why-doc + diff가 생성되고 사람이 검토 후 직접 수정합니다.

단, `.claude/stack-profile.json`은 프로젝트 설정 파일이므로 자유롭게 수정 가능합니다.

---

## MCP 서버 활성화

`.claude/settings.local.json`에서 MCP 서버를 켤 수 있습니다.

```json
{
  "disabledMcpjsonServers": []
}
```

- **figma**: `https://mcp.figma.com/mcp` — Figma 레이어 추출 (Figma 계정 필요)
- **playwright**: 웹 스크린샷 검증 (`/verify-web`에서 사용)

기본값은 두 서버 모두 비활성화입니다.
