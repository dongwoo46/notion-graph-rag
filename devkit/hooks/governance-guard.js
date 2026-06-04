#!/usr/bin/env node
/**
 * devkit governance guard (PreToolUse on Write|Edit).
 *
 * The harness must not silently evolve itself. AI may PROPOSE harness changes
 * (via /devkit:propose-harness-change) but a human must approve them. This hook is
 * the deterministic lock that funnels every harness mutation through that gate,
 * regardless of tier.
 *
 *   - Safety/governance core  → DENY  (AI cannot touch; humans edit in the devkit
 *     repo via PR). Set: all devkit hooks, settings files, charters.
 *   - Other harness files     → ASK   (skills/agents/CLAUDE rules/manifests) — the
 *     human approves each edit in-session.
 *   - A charter-locked region → DENY  (intent is human-only).
 *   - Everything else (app code) → allow (no output).
 *
 * Charter regions are marked with the sentinel `<!-- devkit:charter:locked -->`.
 *
 * Contract (PreToolUse): print
 *   {"hookSpecificOutput":{"hookEventName":"PreToolUse",
 *     "permissionDecision":"deny|ask","permissionDecisionReason":"..."}}
 * and exit 0. No output + exit 0 = defer to normal flow. Fail-safe: on any error or
 * unrecognized path, allow (PreToolUse always supplies file_path in practice).
 */
"use strict";
const fs = require("fs");
const path = require("path");

const CHARTER_SENTINEL = "devkit:charter:locked";
const SAFETY_CORE_BASENAMES = new Set([
  "guard.js",
  "governance-guard.js",
  "verify-gate.js",
  "session-start.js",
  "boundary-guard.js",
  "pr-size-guard.js",
  "settings.example.json",
]);

function norm(p) {
  return String(p || "").replace(/\\/g, "/");
}

function projectHasManifest() {
  try {
    const base = process.env.CLAUDE_PROJECT_DIR || process.cwd();
    return fs.existsSync(path.join(base, ".claude-plugin", "plugin.json"));
  } catch (_) {
    return false;
  }
}

function isSafetyCore(p) {
  // Project settings files are part of the safety floor in ANY project.
  if (/\.claude\/settings(\.local)?\.json$/i.test(p)) return true;
  // The safety-core scripts/templates are locked only where they are actually the
  // active harness — inside a .claude/hooks/ dir, or inside the devkit plugin repo.
  // Scoping this way stops an unrelated app file that merely shares a basename
  // (e.g. an app route `guard.js`) from being wrongly denied.
  const base = p.split("/").pop();
  if (!SAFETY_CORE_BASENAMES.has(base)) return false;
  if (/(^|\/)\.claude\/hooks\//i.test(p)) return true;
  return projectHasManifest();
}

function isHarness(p) {
  const base = p.split("/").pop();
  // Claude Code harness locations in any project
  if (/(^|\/)\.claude\/(skills|agents|rules|hooks)\//i.test(p)) return true;
  if (base === "CLAUDE.md" || base === "CLAUDE.template.md") return true;
  // devkit's own component files, only when inside a plugin repo
  if (projectHasManifest()) {
    if (/(^|\/)(skills|agents|hooks)\//i.test(p)) return true;
    if (
      base === "settings.example.json" ||
      base === ".mcp.json" ||
      base === "plugin.json" ||
      base === "marketplace.json"
    )
      return true;
  }
  return false;
}

function readCharterRegion(filePath) {
  try {
    const abs = path.isAbsolute(filePath)
      ? filePath
      : path.join(process.env.CLAUDE_PROJECT_DIR || process.cwd(), filePath);
    if (!fs.existsSync(abs)) return null;
    const txt = fs.readFileSync(abs, "utf8");
    const start = txt.indexOf("<!-- " + CHARTER_SENTINEL + " -->");
    if (start === -1) return null;
    const end = txt.indexOf("<!-- /" + CHARTER_SENTINEL + " -->", start);
    return txt.slice(start, end === -1 ? txt.length : end);
  } catch (_) {
    return null;
  }
}

function touchesCharter(input, filePath) {
  const old = input.tool_input && input.tool_input.old_string;
  // The replaced region itself contains a sentinel marker.
  if (typeof old === "string" && old.includes(CHARTER_SENTINEL)) return true;
  // Write would overwrite a chartered file wholesale.
  if (input.tool_name === "Write" && readCharterRegion(filePath)) return true;
  // Edit whose replaced text lies inside the file's charter region.
  if (typeof old === "string" && old.length > 0) {
    const region = readCharterRegion(filePath);
    if (region && region.includes(old)) return true;
  }
  return false;
}

function decide(input) {
  const filePath = input.tool_input && (input.tool_input.file_path || input.tool_input.path);
  if (!filePath) return null;
  const p = norm(filePath);

  if (!isHarness(p) && !isSafetyCore(p)) return null; // app code → allow

  if (isSafetyCore(p))
    return [
      "deny",
      "안전·거버넌스 코어는 AI가 수정할 수 없습니다. devkit repo에서 사람이 직접(PR) 변경하세요.",
    ];

  if (touchesCharter(input, filePath))
    return ["deny", "charter(스킬·에이전트 의도 고정) 구역은 변경 불가입니다. 사람만 수정합니다."];

  return [
    "ask",
    "하네스 변경은 사람 승인이 필요합니다(티어 무관). 직접 수정 대신 /devkit:propose-harness-change 로 제안하면 why-doc + PR이 생성됩니다.",
  ];
}

let raw = "";
process.stdin.on("data", (c) => (raw += c));
process.stdin.on("end", () => {
  let d = null;
  try {
    d = decide(JSON.parse(raw || "{}"));
  } catch (_) {
    return process.exit(0); // fail-safe: do not block on malformed input
  }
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
