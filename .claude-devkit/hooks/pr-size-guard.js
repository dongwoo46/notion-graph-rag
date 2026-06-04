#!/usr/bin/env node
/**
 * devkit PR-size guard (PreToolUse on Bash).
 *
 * "PR is the unit of attention" — a commit larger than a human's context window
 * gets approved but not read. On `git commit` (not --amend/--dry-run), this counts
 * the staged diff; if it exceeds prMaxLines / prMaxFiles (from stack-profile.json,
 * defaults 800 / 25) it returns `ask`, nudging toward small / stacked PRs. A
 * non-commit command, no staged changes, no git, or any error => allow (fail-safe).
 *
 * Tune per project in .claude/stack-profile.json: { "prMaxLines": 600, "prMaxFiles": 20 }
 */
"use strict";
const fs = require("fs");
const path = require("path");
const { execSync } = require("child_process");

function thresholds(base) {
  try {
    const p = path.join(base, ".claude", "stack-profile.json");
    if (fs.existsSync(p)) {
      const prof = JSON.parse(fs.readFileSync(p, "utf8"));
      return {
        maxLines: typeof prof.prMaxLines === "number" ? prof.prMaxLines : 800,
        maxFiles: typeof prof.prMaxFiles === "number" ? prof.prMaxFiles : 25,
      };
    }
  } catch (_) {
    /* fall through to defaults */
  }
  return { maxLines: 800, maxFiles: 25 };
}

function isPlainCommit(c) {
  return /\bgit\s+commit\b/i.test(c) && !/--amend\b/.test(c) && !/--dry-run\b/.test(c);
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

  if (!isPlainCommit(cmd)) return process.exit(0);

  const base = process.env.CLAUDE_PROJECT_DIR || process.cwd();
  const { maxLines, maxFiles } = thresholds(base);
  try {
    const out = execSync("git diff --cached --numstat", {
      cwd: base,
      stdio: "pipe",
      timeout: 5000,
    }).toString();
    let lines = 0;
    let files = 0;
    for (const row of out.split("\n")) {
      if (!row.trim()) continue;
      const cols = row.split("\t");
      files++;
      if (cols[0] !== "-") lines += parseInt(cols[0], 10) || 0; // "-" = binary
      if (cols[1] !== "-") lines += parseInt(cols[1], 10) || 0;
    }
    if (lines > maxLines || files > maxFiles) {
      process.stdout.write(
        JSON.stringify({
          hookSpecificOutput: {
            hookEventName: "PreToolUse",
            permissionDecision: "ask",
            permissionDecisionReason:
              `이 커밋은 ${files}개 파일·${lines}줄 변경으로 큽니다(기준 ${maxFiles}파일/${maxLines}줄). ` +
              `PR은 주의(attention)의 단위입니다 — 컨텍스트 윈도우를 넘으면 승인은 받아도 읽히지 않습니다. ` +
              `작은 PR·필요하면 stacked PR 로 쪼개는 걸 권합니다. 그래도 커밋할까요?`,
          },
        })
      );
    }
  } catch (_) {
    /* no git / nothing staged / error → allow */
  }
  process.exit(0);
});
