#!/usr/bin/env node
/**
 * devkit version-consistency check.
 *
 * plugin.json is the source of truth. Verifies every CURRENT version string agrees:
 *   - .claude-plugin/marketplace.json (top-level + plugins[].version)
 *   - README.md title "(vX.Y.Z)"
 *   - devkit-requirements.html footer "devkit X.Y.Z · working name"
 * Historical stamps are intentionally NOT checked (CHANGELOG entries,
 * docs/agent-flywheel-governance.html "v0.5.0 Phase 1", docs/changes filenames).
 *
 * Exit 0 if all agree, 1 on any mismatch (so a version-bump / CI step can gate).
 * Usage: node tools/check-version.js
 */
"use strict";
const fs = require("fs");
const path = require("path");

const root = path.join(__dirname, "..");
const read = (rel) => fs.readFileSync(path.join(root, rel), "utf8");

const canonical = JSON.parse(read(".claude-plugin/plugin.json")).version;
const ok = [];
const problems = [];

function check(label, actual, where) {
  if (actual === canonical) ok.push(`${label} = ${actual}`);
  else problems.push(`${label} = ${actual == null ? "(없음)" : actual}  (≠ ${canonical})  — ${where}`);
}

const mkt = JSON.parse(read(".claude-plugin/marketplace.json"));
check("marketplace.version", mkt.version, ".claude-plugin/marketplace.json");
(mkt.plugins || []).forEach((p, i) =>
  check(`marketplace.plugins[${i}].version`, p.version, ".claude-plugin/marketplace.json")
);

const readmeM = read("README.md").match(/^#\s.*\(v([0-9]+\.[0-9]+\.[0-9]+)\)/m);
check("README 제목", readmeM && readmeM[1], "README.md");

const reqM = read("devkit-requirements.html").match(
  /devkit\s+([0-9]+\.[0-9]+\.[0-9]+)\s*·\s*working name/
);
check("requirements 푸터", reqM && reqM[1], "devkit-requirements.html");

console.log(`canonical(plugin.json) = ${canonical}`);
for (const o of ok) console.log("  OK  " + o);
for (const p of problems) console.log("  X   " + p);
if (problems.length) {
  console.error(`\n버전 불일치 ${problems.length}건 — 위 위치를 ${canonical} 로 맞추세요.`);
  process.exit(1);
}
console.log("모든 현행 버전 표기 일치.");
process.exit(0);
