#!/usr/bin/env node
/**
 * devkit SessionStart hook — delivers the company-wide common layer LIVE.
 *
 * A plugin-root CLAUDE.md is NOT loaded as context by Claude Code, so the standard
 * is injected here every session as additionalContext (capped at 10k chars). It
 * surfaces the Opus 4.8 operating principles, the key team guardrails, and the
 * ACTIVE tier policy read from .claude/stack-profile.json. The fuller, committable
 * standard lives in CLAUDE.template.md.
 *
 * On a RESUME or COMPACT (source field), it prepends a context-reset warning so the
 * model does not blindly execute a summary's "next action" without confirmation.
 *
 * Non-blocking, zero-dependency, cross-platform (Windows/macOS/Linux).
 */
"use strict";
const fs = require("fs");
const path = require("path");

function readProfile() {
  try {
    const base = process.env.CLAUDE_PROJECT_DIR || process.cwd();
    const p = path.join(base, ".claude", "stack-profile.json");
    if (!fs.existsSync(p)) return null;
    return JSON.parse(fs.readFileSync(p, "utf8"));
  } catch (_) {
    return null;
  }
}

const PRINCIPLES =
  "devkit 공통 원칙(Opus 4.8): " +
  "①린하게 — 요청·필요한 변경만, 추측성 추상화/방어코드 금지. " +
  "②effort 가 1차 레버 — 코딩·에이전트는 xhigh, 그 외 ≥high. 4.8 기본은 high 라 코딩엔 xhigh 를 명시. " +
  "③문자 그대로 해석 — 범위를 명시(어느 파일/섹션/케이스). " +
  "④CRITICAL/MUST 남발 금지(과트리거). " +
  "⑤서브에이전트는 병렬·격리일 때만 — 4.8은 과소생성 경향이라 팬아웃은 명시. " +
  "⑥'looks done' 금지 — 검증으로 닫는다. 매치율·스펙대조는 커버리지 신호지 합격 게이트가 아니다.";

const TEAM =
  "팀 지침: 응답 존댓말·커밋 한글·Co-Authored-By 금지. " +
  "보고용 문서(설계서·제안서·회의록)는 HTML(/devkit:문서작성), 코드 문서는 md. " +
  "안전: git push --force·DROP·--accept-data-loss 금지, UPDATE/DELETE 는 확인 후, 임시방편 금지, 확실치 않으면 실행 안 함, 버전 작업은 WebSearch. " +
  "근본 원인 먼저(프로세스/스킬/지침 수정 → 그다음 결과물, 땜빵 금지). " +
  "재사용·포팅은 착수 전 리마인드(딸려오는 속성·엣지케이스 확인, 1:1 포팅 기본). " +
  "커밋 전·에이전트 병렬 전·모호한 지시는 확인/합의 후. 도메인 종속은 도메인 접두사 네이밍.";

const RESET_WARN =
  "⚠ 컨텍스트 리셋(resume/compact) 감지: 요약본의 '다음 작업'·'사용자 동의함'을 그대로 실행하지 마세요. " +
  "먼저 사용자에게 '이전에 [요약 내용] 작업 중이었던 듯한데 진행할까요?' 확인하고, 확인 전에는 코드를 수정하지 마세요. " +
  "재개 전 최근 커밋·작업 로그로 실제 상태부터 파악하세요.";

const TIER = {
  0: "활성 Tier T0(단독 자율): 바로 구현·단독 컨텍스트·서브에이전트 자제. 검증=셀프체크 권고. 문서 최소. 승인=기본 가드만.",
  1: "활성 Tier T1(소~중 기능): 필요시 짧은 계획 먼저. 검증=스크린샷/테스트 권장. 핵심 변경점 요약. 승인=비가역·대외 작업만 확인.",
  2: "활성 Tier T2(대규모·다도메인·고정합성 — RN 메인앱 또는 대규모 웹서비스): 계획 합의 후 착수·도메인별 worktree 격리·spec-reviewer 통합 게이트. 검증=verifyCommand Stop 게이트(통과 전 종료 차단)+화면 대조. 스펙·계약(API↔화면) 문서화. 승인=push/마이그레이션 확장 확인.",
};

// Cheap, fail-safe heuristic for "this repo looks like T2 work" — a multi-domain
// monorepo or a co-located full-stack (frontend + FastAPI) that implies contract
// integration. Used only to nudge when tier is UNSET (see build).
function detectT2Signals(base) {
  try {
    const reasons = [];
    for (const d of ["apps", "services"]) {
      const p = path.join(base, d);
      if (fs.existsSync(p) && fs.statSync(p).isDirectory()) {
        const subs = fs.readdirSync(p, { withFileTypes: true }).filter((e) => e.isDirectory());
        if (subs.length >= 2) {
          reasons.push(`${d}/ 다도메인(${subs.length})`);
          break;
        }
      }
    }
    const hasFrontend = fs.existsSync(path.join(base, "package.json"));
    let hasFastapi = false;
    for (const f of ["pyproject.toml", "requirements.txt"]) {
      const fp = path.join(base, f);
      if (fs.existsSync(fp)) {
        try {
          if (/fastapi/i.test(fs.readFileSync(fp, "utf8"))) {
            hasFastapi = true;
            break;
          }
        } catch (_) {
          /* unreadable manifest — ignore */
        }
      }
    }
    if (hasFrontend && hasFastapi) reasons.push("풀스택(프론트+FastAPI) 계약 통합");
    return reasons;
  } catch (_) {
    return [];
  }
}

function build(source) {
  const base = process.env.CLAUDE_PROJECT_DIR || process.cwd();
  const profile = readProfile();
  const tierNum = profile && typeof profile.tier === "number" ? profile.tier : null;
  let head;
  if (profile && profile.platform) {
    const be = profile.backend || "unknown";
    const tierLabel = tierNum != null ? `T${tierNum}` : "T?";
    const verifier = profile.platform === "mobile" ? "/devkit:verify-mobile" : "/devkit:verify-web";
    const tierLine =
      tierNum != null && TIER[tierNum]
        ? TIER[tierNum]
        : "Tier 미설정 — /devkit:stack-detect 또는 stack-interview 로 규모를 잡으면 단계별 자율성·검증 강도가 적용됩니다.";
    head =
      `devkit 활성 — 프로파일: ${profile.platform} + ${be} (${tierLabel}). ` +
      `화면 검증=${verifier}, 난잡 Figma=/devkit:screen-from-image, 백엔드=fastapi-conventions(공유).\n${tierLine}`;
  } else {
    head =
      "devkit 활성 — 스택 프로파일 없음. /devkit:stack-detect(기존 레포) 또는 /devkit:stack-interview(신규/모호) 로 platform+backend+tier 를 설정하세요.";
  }

  // Fail-open guard: tier defaults to T0 when unset, so a repo that LOOKS like T2
  // (multi-domain monorepo / full-stack contract) but has no tier set would silently
  // run loose. Only nudge when tier is UNSET — an explicit T0/T1 is the user's call.
  let t2warn = null;
  if (tierNum == null) {
    const signals = detectT2Signals(base);
    if (signals.length) {
      t2warn =
        `⚠ T2 징후 감지(${signals.join(", ")})인데 tier 가 미설정입니다. ` +
        `T2 강제(검증 Stop 게이트·push/마이그레이션 확인)는 tier:2 에서만 작동하므로, ` +
        `대규모·다도메인·고정합 작업이면 /devkit:stack-detect 로 tier 를 설정하세요(미설정 시 느슨한 T0 로 동작).`;
    }
  }

  // Boundaries (load-bearing core vs padded rooms): inject awareness so the model runs
  // free in padded rooms and stays careful in core (boundary-guard enforces the deps).
  let boundaryLine = null;
  const bd = profile && profile.boundaries;
  if (bd) {
    const core = Array.isArray(bd.core) && bd.core.length ? bd.core.join(", ") : null;
    const rooms = Array.isArray(bd.paddedRooms) && bd.paddedRooms.length ? bd.paddedRooms.join(", ") : null;
    const nrules = Array.isArray(bd.rules) ? bd.rules.length : 0;
    if (core || rooms || nrules) {
      boundaryLine =
        "경계(boundaries): " +
        (core ? `코어/하중=[${core}] — 모델링·계약 영향, 변경은 신중·사람 리뷰. ` : "") +
        (rooms ? `완충실/자율=[${rooms}] — LLM 자율 확대, 커스터마이즈는 여기에만(코어로 새지 않게). ` : "") +
        (nrules ? `금지 의존성 ${nrules}건은 boundary-guard 가 강제.` : "");
    }
  }

  const isReset = source === "resume" || source === "compact";
  const parts = [];
  if (isReset) parts.push(RESET_WARN);
  if (t2warn) parts.push(t2warn);
  parts.push(head);
  if (boundaryLine) parts.push(boundaryLine);
  parts.push(PRINCIPLES, TEAM);
  let msg = parts.join("\n");
  // additionalContext is capped at 10,000 chars by Claude Code; stay under it.
  if (msg.length > 10000) msg = msg.slice(0, 9997) + "...";
  return msg;
}

function emit(source) {
  const msg = build(source);
  process.stdout.write(
    JSON.stringify({ hookSpecificOutput: { hookEventName: "SessionStart", additionalContext: msg } })
  );
}

// SessionStart provides a `source` (startup|resume|clear|compact) on stdin.
let raw = "";
process.stdin.on("data", (c) => (raw += c));
process.stdin.on("end", () => {
  let source = "";
  try {
    source = JSON.parse(raw || "{}").source || "";
  } catch (_) {
    /* ignore malformed input */
  }
  emit(source);
});
