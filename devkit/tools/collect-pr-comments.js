#!/usr/bin/env node
/**
 * devkit PR-comment collector (Agent Flywheel Phase 2 — collection only).
 *
 * Pulls human conversation/review comments from a GitHub PR via `gh` and appends
 * them to the findings ledger as `source: pr-comment` (so human corrections count
 * alongside spec-reviewer findings). Human comments are free text → category stays
 * "other"; the deferred analyzer is what clusters them.
 *
 * Usage: node collect-pr-comments.js <pr-number>          (requires `gh` auth)
 * Offline/test: set DEVKIT_GH_JSON=<file> to read gh JSON from a file instead.
 * Exit 0 on success (incl. no comments), 1 on error.
 */
"use strict";
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

const pr = process.argv[2];
if (!pr || !/^\d+$/.test(pr)) {
  console.error("usage: node collect-pr-comments.js <pr-number>  (숫자만 — 셸 인젝션 방지)");
  process.exit(1);
}

let json;
try {
  json = process.env.DEVKIT_GH_JSON
    ? fs.readFileSync(process.env.DEVKIT_GH_JSON, "utf8")
    : execFileSync("gh", ["pr", "view", pr, "--json", "number,comments,reviews"], {
        stdio: ["ignore", "pipe", "pipe"],
      }).toString();
} catch (e) {
  console.error("collect-pr-comments: gh 호출 실패(설치·인증 확인). " + (e.message || ""));
  process.exit(1);
}

let data;
try {
  data = JSON.parse(json);
} catch (_) {
  console.error("collect-pr-comments: gh 출력이 JSON 이 아닙니다.");
  process.exit(1);
}

const context = `PR-${data.number || pr}`;
const findings = [];
const add = (body) => {
  const t = String(body || "").trim();
  if (!t) return;
  findings.push({
    source: "pr-comment",
    category: "other",
    title: t.slice(0, 120).replace(/\s+/g, " "),
    detail: t,
    context,
  });
};
(data.comments || []).forEach((c) => add(c.body));
(data.reviews || []).forEach((r) => add(r.body));

if (!findings.length) {
  console.log(`collect-pr-comments: ${context} 에 수집할 코멘트 없음.`);
  process.exit(0);
}

try {
  execFileSync(process.execPath, [path.join(__dirname, "record-findings.js")], {
    input: JSON.stringify(findings),
    stdio: ["pipe", "inherit", "inherit"],
  });
} catch (e) {
  console.error("collect-pr-comments: 원장 기록 실패. " + (e.message || ""));
  process.exit(1);
}
process.exit(0);
