#!/usr/bin/env node
/**
 * devkit PreToolUse guard.
 *
 * Plugin-portable deterministic guardrail for Bash commands, PLUS tier-conditional
 * approval conservatism read from .claude/stack-profile.json.
 *
 * WHY a hook and not settings.json: a plugin's settings.json only honors the
 * `agent` and `subagentStatusLine` keys — its `permissions` block is IGNORED when
 * the plugin is installed. So permission-style guardrails a plugin ships must run
 * through PreToolUse. The authoritative hard floor is still a project
 * .claude/settings.json deny list (see settings.example.json); this hook is the
 * portable backup plus the tier layer that settings cannot express.
 *
 * Contract (PreToolUse): print
 *   {"hookSpecificOutput":{"hookEventName":"PreToolUse",
 *     "permissionDecision":"deny|ask","permissionDecisionReason":"..."}}
 * and exit 0. No output + exit 0 = defer to the normal permission flow.
 * Non-blocking, zero-dependency, cross-platform.
 */
"use strict";
const fs = require("fs");
const path = require("path");

function readTier() {
  try {
    const base = process.env.CLAUDE_PROJECT_DIR || process.cwd();
    const p = path.join(base, ".claude", "stack-profile.json");
    if (!fs.existsSync(p)) return 0;
    const prof = JSON.parse(fs.readFileSync(p, "utf8"));
    return typeof prof.tier === "number" ? prof.tier : 0;
  } catch (_) {
    return 0;
  }
}

function isRmRf(c) {
  if (!/\brm\b/i.test(c)) return false;
  const seg = "\\brm\\b[^\\n;|&]*?";
  const hasR = new RegExp(seg + "(-[A-Za-z]*r|--recursive)", "i").test(c);
  const hasF = new RegExp(seg + "(-[A-Za-z]*f|--force)", "i").test(c);
  return hasR && hasF;
}

function isForcePush(c) {
  const m = String(c).match(/\bgit\s+push\b([^\n;|&]*)/i);
  if (!m) return false;
  const args = m[1];
  // The lease/includes long forms are the SAFE variants — never deny them.
  const stripped = args
    .replace(/--force-with-lease(=\S*)?/gi, "")
    .replace(/--force-if-includes/gi, "");
  if (/--force\b/i.test(stripped)) return true; // bare --force
  if (/\s-[A-Za-z]*f[A-Za-z]*\b/.test(stripped)) return true; // -f, -fq, -qf clusters
  if (/\s\+[^\s+]/.test(args)) return true; // plus-refspec force (e.g. push origin +main)
  return false;
}

function isPsRemoveRf(c) {
  // PowerShell destructive recursive delete — the rm -rf analog (Windows path).
  if (!/\b(Remove-Item|rmdir|rd|ri|del|erase)\b/i.test(c)) return false;
  const rec = /-Recurse\b/i.test(c) || /(^|\s)-r\b/i.test(c);
  const force = /-Force\b/i.test(c) || /(^|\s)-f\b/i.test(c);
  return rec && force;
}

function decide(cmd, tier) {
  const c = String(cmd);

  // --- Hard deny (backup for the project-settings floor) ---
  if (isRmRf(c) || isPsRemoveRf(c))
    return ["deny", "rm -rf · Remove-Item -Recurse -Force 류 파괴적 삭제는 devkit 가드가 차단합니다. 지울 대상을 명시해 개별 삭제하세요."];
  if (isForcePush(c))
    return ["deny", "강제 push(--force · -f · +refspec)는 차단됩니다. --force-with-lease 등 안전 대안을 쓰세요."];
  if (/--accept-data-loss\b/i.test(c))
    return ["deny", "--accept-data-loss(데이터 손실 허용)는 금지입니다."];
  if (/\bDROP\s+(TABLE|DATABASE|SCHEMA)\b/i.test(c))
    return ["deny", "DROP(TABLE/DATABASE/SCHEMA)은 금지입니다. 마이그레이션으로 처리하세요."];

  // --- Always ask (reversible but risky) ---
  if (/\bgit\s+reset\s+--hard\b/i.test(c))
    return ["ask", "git reset --hard 는 작업 손실 위험이 있어 확인이 필요합니다."];
  if (/\bgit\s+clean\s+-\S*f/i.test(c))
    return ["ask", "git clean -f 는 미추적 파일을 삭제합니다. 확인하세요."];
  if (/\bfind\b[^\n;|&]*\s-delete\b/i.test(c))
    return ["ask", "find -delete 는 대량 삭제입니다. 확인하세요."];
  if (/(?<![-\w])TRUNCATE\s+(TABLE\s+)?["'\w]/i.test(c))
    return ["ask", "TRUNCATE(파괴적 SQL)입니다. 확인하세요."];
  if (/\bUPDATE\s+\S+\s+SET\b/i.test(c) || /\bDELETE\s+FROM\b/i.test(c))
    return ["ask", "SQL UPDATE/DELETE 는 사용자 확인 후 실행합니다."];
  if (/\balembic\s+downgrade\b/i.test(c))
    return ["ask", "alembic downgrade 는 스키마를 되돌립니다. 확인하세요."];

  // --- Tier-conditional: T2 (main app / multi-domain) is more conservative ---
  if (tier >= 2) {
    if (/\bgit\s+push\b/i.test(c))
      return ["ask", "T2(대규모·다도메인)에서는 push 전 확인합니다. 계약/화면 검증을 마쳤는지 점검하세요."];
    if (/\balembic\s+upgrade\b/i.test(c))
      return ["ask", "T2에서는 마이그레이션 적용(alembic upgrade) 전 확인합니다."];
  }

  return null;
}

let raw = "";
process.stdin.on("data", (c) => (raw += c));
process.stdin.on("end", () => {
  let cmd = "";
  try {
    const input = JSON.parse(raw || "{}");
    if (input.tool_name && input.tool_name !== "Bash" && input.tool_name !== "PowerShell")
      return process.exit(0);
    cmd = (input.tool_input && input.tool_input.command) || "";
  } catch (_) {
    return process.exit(0);
  }

  const d = decide(cmd, readTier());
  if (!d) return process.exit(0);

  process.stdout.write(
    JSON.stringify({
      hookSpecificOutput: {
        hookEventName: "PreToolUse",
        permissionDecision: d[0],
        permissionDecisionReason: d[1],
      },
    })
  );
  process.exit(0);
});
