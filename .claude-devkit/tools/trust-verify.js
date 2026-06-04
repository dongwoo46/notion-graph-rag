#!/usr/bin/env node
/**
 * devkit — trust this project's T2 verifyCommand (for verify-gate.js).
 *
 * The Stop gate (verify-gate.js) only auto-runs a `verifyCommand` that has been
 * explicitly trusted for THIS project. The trust store lives OUTSIDE the repo
 * (~/.devkit/trusted-commands.json) so a cloned/poisoned repo cannot pre-approve
 * its own command (which would otherwise be arbitrary code run on Stop).
 *
 * Run this ONCE, after reviewing the command, from inside the project:
 *   node "$CLAUDE_PROJECT_DIR/.claude/tools/trust-verify.js"
 * It reads .claude/stack-profile.json → verifyCommand and records (project, cmd).
 */
"use strict";
const fs = require("fs");
const path = require("path");
const os = require("os");
const crypto = require("crypto");

const base = process.env.CLAUDE_PROJECT_DIR || process.cwd();
const pf = path.join(base, ".claude", "stack-profile.json");
if (!fs.existsSync(pf)) {
  console.error("stack-profile.json 이 없습니다: " + pf);
  process.exit(1);
}
let prof;
try {
  prof = JSON.parse(fs.readFileSync(pf, "utf8"));
} catch (_) {
  console.error("stack-profile.json 파싱 실패.");
  process.exit(1);
}
const cmd = prof.verifyCommand;
if (!cmd || typeof cmd !== "string") {
  console.error("verifyCommand 가 없습니다 — 신뢰할 명령이 없습니다.");
  process.exit(1);
}

const key = crypto
  .createHash("sha256")
  .update(path.resolve(base) + "\0" + cmd)
  .digest("hex");
const store = path.join(os.homedir(), ".devkit", "trusted-commands.json");
let data = {};
try {
  if (fs.existsSync(store)) data = JSON.parse(fs.readFileSync(store, "utf8"));
} catch (_) {
  data = {};
}
// Informed trust: the command is run as-is in a SHELL after trust. Surface risky
// shapes so the human reviews them deliberately (argv/preset is not enforced — see
// CHANGELOG: it can't sandbox project code and breaks compound commands).
if (/[;&|><`]|\$\(|\bcurl\b|\bwget\b|\brm\b|Remove-Item|\bsudo\b/i.test(cmd)) {
  console.log(
    `⚠ 주의: 이 명령에 셸 체이닝·네트워크·삭제 패턴이 보입니다. 신뢰하면 종료 시 셸로 자동 실행됩니다 — 내용을 확실히 검토했는지 확인하세요.`
  );
}
data[key] = { project: path.resolve(base), cmd, ts: new Date().toISOString() };
fs.mkdirSync(path.dirname(store), { recursive: true });
fs.writeFileSync(store, JSON.stringify(data, null, 2));
console.log(
  `신뢰 등록 완료: "${cmd}"  (신뢰 후 종료 시 셸로 자동 실행됩니다)\n  → ${store}\n` +
    `이제 이 프로젝트의 T2 검증 게이트가 이 명령을 실행합니다. 해지하려면 위 파일에서 항목을 지우세요.`
);
