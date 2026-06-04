#!/usr/bin/env node
/**
 * devkit Stop gate (tier-gated verification).
 *
 * Fires when Claude tries to end its turn — the correct moment for "before
 * declaring done". T0/T1 or no profile: no-op. T2 with a configured verifyCommand:
 * run it; if it fails, block the stop so the visual/contract loop is actually closed.
 *
 * WHY Stop and not PostToolUse: PostToolUse cannot surface advisory context to the
 * model (its stdout/additionalContext are not injected). Stop is the documented
 * place to gate "done" — it returns {"decision":"block","reason":"..."}.
 *
 * Safe by default: missing profile, tier < 2, missing verifyCommand, a
 * stop_hook_active re-entry, or ANY error => allow the stop (never trap the user).
 *
 * Keep verifyCommand FAST: this gate runs at every turn-end, so it should be a
 * focused smoke check (a small test target or a screenshot-diff), NOT a full suite.
 * Configure by adding to .claude/stack-profile.json, e.g.:
 *   { "tier": 2, "verifyCommand": "pytest -q tests/smoke" }
 *   { "tier": 2, "verifyCommand": "maestro test .maestro/smoke.yaml" }
 */
"use strict";
const fs = require("fs");
const path = require("path");
const { execSync } = require("child_process");
const os = require("os");
const crypto = require("crypto");

function ok() {
  process.exit(0);
}
function block(reason) {
  process.stdout.write(JSON.stringify({ decision: "block", reason }));
  process.exit(0);
}

let raw = "";
process.stdin.on("data", (c) => (raw += c));
process.stdin.on("end", () => {
  try {
    const input = JSON.parse(raw || "{}");
    if (input.stop_hook_active) return ok(); // avoid infinite re-block loops

    const base = process.env.CLAUDE_PROJECT_DIR || process.cwd();
    const pf = path.join(base, ".claude", "stack-profile.json");
    if (!fs.existsSync(pf)) return ok();

    const prof = JSON.parse(fs.readFileSync(pf, "utf8"));
    if ((prof.tier || 0) < 2) return ok();

    const cmd = prof.verifyCommand;
    if (!cmd || typeof cmd !== "string") return ok(); // nothing to enforce yet

    // Trust-on-first-use: only auto-run a verifyCommand the user explicitly trusted
    // for THIS project. The trust store lives OUTSIDE the repo (~/.devkit/), so a
    // cloned/poisoned repo cannot pre-approve its own command (it would otherwise be
    // arbitrary code executed on Stop without a permission prompt).
    const key = crypto.createHash("sha256").update(path.resolve(base) + "\0" + cmd).digest("hex");
    let trusted = false;
    try {
      const store = path.join(os.homedir(), ".devkit", "trusted-commands.json");
      if (fs.existsSync(store)) trusted = !!JSON.parse(fs.readFileSync(store, "utf8"))[key];
    } catch (_) {
      trusted = false;
    }
    if (!trusted) {
      return block(
        `T2 verifyCommand 가 신뢰 목록에 없어 자동 실행하지 않았습니다(미신뢰 repo 코드 실행 방지): \`${cmd}\`\n` +
          `종료를 차단합니다 — 명령을 사람이 직접 확인한 뒤 \`node "$CLAUDE_PROJECT_DIR/.claude/tools/trust-verify.js"\` 로 신뢰 등록하세요.`
      );
    }

    try {
      execSync(cmd, { cwd: base, stdio: "pipe", timeout: 120000 });
      return ok(); // verification passed
    } catch (e) {
      const tail = String((e.stdout || "") + (e.stderr || "")).slice(-1500);
      return block(
        `T2 검증 게이트 실패: \`${cmd}\`\n${tail}\n` +
          `위 검증을 통과시킨 뒤 종료하세요. (기준: .claude/stack-profile.json 의 verifyCommand)`
      );
    }
  } catch (_) {
    return ok();
  }
});
