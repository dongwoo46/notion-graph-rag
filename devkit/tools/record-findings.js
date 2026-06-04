#!/usr/bin/env node
/**
 * devkit findings-ledger appender (Agent Flywheel Phase 2 — collection only).
 *
 * Appends structured review findings to <project>/.devkit/findings/ledger.jsonl
 * (append-only JSONL). Reads a JSON array of findings from stdin. Each is stamped
 * with a stable `id` (content hash of category|title|file) and `ts`. The SAME id
 * recurring across DIFFERENT `context`s is the recurrence signal a later analyzer
 * clusters — that analyzer / auto-proposal half is DEFERRED until real findings
 * accumulate (see docs/findings-ledger.md). This tool only collects.
 *
 * Finding fields (only `title` required): category(convention|architecture|
 * correctness|other) severity(low|med|high) confidence(low|med|high) title file
 * context detail source.
 *
 * Usage: echo '[{...}]' | node record-findings.js   (writes under CLAUDE_PROJECT_DIR)
 * Exit 0 on success, 1 on bad/empty input. Never throws on one malformed finding.
 */
"use strict";
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const projectDir = () => process.env.CLAUDE_PROJECT_DIR || process.cwd();

function normalize(f, now) {
  const title = f && typeof f.title === "string" ? f.title.trim() : "";
  if (!title) return null;
  const file = typeof f.file === "string" ? f.file : "";
  const category = ["convention", "architecture", "correctness", "other"].includes(f.category)
    ? f.category
    : "other";
  const id = crypto
    .createHash("sha1")
    .update(category + "|" + title + "|" + file)
    .digest("hex")
    .slice(0, 12);
  return {
    id,
    ts: now,
    source: typeof f.source === "string" ? f.source : "spec-reviewer",
    category,
    severity: ["low", "med", "high"].includes(f.severity) ? f.severity : "med",
    confidence: ["low", "med", "high"].includes(f.confidence) ? f.confidence : "med",
    title,
    file,
    context: typeof f.context === "string" ? f.context : "",
    detail: typeof f.detail === "string" ? f.detail : "",
  };
}

let raw = "";
process.stdin.on("data", (c) => (raw += c));
process.stdin.on("end", () => {
  let arr;
  try {
    arr = JSON.parse(raw || "[]");
    if (!Array.isArray(arr)) arr = [arr];
  } catch (_) {
    console.error("record-findings: stdin 이 JSON 배열이 아닙니다.");
    process.exit(1);
  }
  const now = new Date().toISOString();
  const rows = arr.map((f) => normalize(f, now)).filter(Boolean);
  if (!rows.length) {
    console.error("record-findings: 기록할 유효 finding 이 없습니다(title 필수).");
    process.exit(1);
  }
  const dir = path.join(projectDir(), ".devkit", "findings");
  fs.mkdirSync(dir, { recursive: true });
  const file = path.join(dir, "ledger.jsonl");
  fs.appendFileSync(file, rows.map((r) => JSON.stringify(r)).join("\n") + "\n");
  console.log(`findings ${rows.length}건 기록 → ${path.relative(projectDir(), file)}`);
  process.exit(0);
});
