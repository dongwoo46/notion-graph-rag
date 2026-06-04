#!/usr/bin/env node
/**
 * devkit boundary guard (PreToolUse on Write|Edit).
 *
 * Enforces architecture/dependency boundaries so LLM-speed code can't quietly
 * couple the load-bearing core to disposable "padded rooms" (incl. customer
 * customization). Reads `boundaries.rules` from .claude/stack-profile.json; for a
 * file matching a rule's `from`, any import that matches the rule's `denyImport`
 * is surfaced as an `ask`. No config / no match / any error => allow (fail-safe).
 *
 * A rule:
 *   { "from": "app/api/**", "denyImport": "app/custom/", "why": "코어가 완충실에 의존 금지" }
 *
 * Deterministic, single-file (sees only the edited content), zero-dependency.
 *
 * Contract (PreToolUse): print
 *   {"hookSpecificOutput":{"hookEventName":"PreToolUse",
 *     "permissionDecision":"ask","permissionDecisionReason":"..."}}
 * and exit 0. No output + exit 0 = defer to the normal permission flow.
 */
"use strict";
const fs = require("fs");
const path = require("path");

function readBoundaries() {
  try {
    const base = process.env.CLAUDE_PROJECT_DIR || process.cwd();
    const p = path.join(base, ".claude", "stack-profile.json");
    if (!fs.existsSync(p)) return null;
    const prof = JSON.parse(fs.readFileSync(p, "utf8"));
    const b = prof.boundaries;
    if (!b || !Array.isArray(b.rules) || !b.rules.length) return null;
    return b;
  } catch (_) {
    return null;
  }
}

function norm(p) {
  return String(p || "").replace(/\\/g, "/").replace(/^\.\//, "");
}

// glob → RegExp: ** => any, * => non-slash. Anchored.
function globToRe(glob) {
  const g = String(glob).replace(/\\/g, "/");
  let re = "";
  for (let i = 0; i < g.length; i++) {
    const ch = g[i];
    if (ch === "*") {
      if (g[i + 1] === "*") {
        re += ".*";
        i++;
      } else re += "[^/]*";
    } else if (".+?^${}()|[]\\".includes(ch)) {
      re += "\\" + ch;
    } else {
      re += ch;
    }
  }
  return new RegExp("^" + re + "$");
}

// A path matches a glob/prefix. Tries the raw path and a dots->slashes variant so
// Python dotted imports (app.custom.x) match slash globs (app/custom/).
function matches(p, glob) {
  const re = globToRe(glob);
  const prefix = norm(glob).replace(/\*+$/g, "");
  const variants = [norm(p), norm(p).replace(/\./g, "/")];
  for (const s of variants) {
    if (re.test(s)) return true;
    if (prefix && s.indexOf(prefix) !== -1) return true; // forgiving prefix/alias match
  }
  return false;
}

function extractImports(code) {
  const out = [];
  const txt = String(code || "");
  const push = (re) => {
    let m;
    while ((m = re.exec(txt))) out.push(m[1]);
  };
  push(/(?:import|export)\s[^'"]*from\s*['"]([^'"]+)['"]/g); // JS/TS import|export ... from '...'
  push(/import\s*['"]([^'"]+)['"]/g); // JS side-effect import '...'
  push(/require\(\s*['"]([^'"]+)['"]\s*\)/g); // CJS require('...')
  push(/^\s*from\s+([.\w/]+)\s+import\s/gm); // Python: from X import ...
  push(/^\s*import\s+([.\w]+)/gm); // Python: import X
  return out;
}

// Resolve a relative import against the editing file's dir; else return as-is.
function resolveImport(imp, filePath) {
  if (imp.startsWith(".") && imp.indexOf("/") !== -1) {
    const dir = path.posix.dirname(norm(filePath));
    return norm(path.posix.normalize(dir + "/" + imp));
  }
  return norm(imp);
}

function decide(input) {
  const b = readBoundaries();
  if (!b) return null;
  const fp = input.tool_input && (input.tool_input.file_path || input.tool_input.path);
  if (!fp) return null;
  const file = norm(fp);
  const code =
    input.tool_name === "Write"
      ? input.tool_input && input.tool_input.content
      : input.tool_input && input.tool_input.new_string;
  if (!code) return null;

  const imports = extractImports(code);
  if (!imports.length) return null;

  for (const rule of b.rules) {
    if (!rule || !rule.from || !rule.denyImport) continue;
    if (!matches(file, rule.from)) continue;
    for (const imp of imports) {
      if (matches(resolveImport(imp, file), rule.denyImport) || matches(imp, rule.denyImport)) {
        return [
          "ask",
          `아키텍처 경계 위반 가능: \`${rule.from}\` 는 \`${rule.denyImport}\` 를 import 할 수 없습니다` +
            (rule.why ? ` — ${rule.why}` : "") +
            `. (import: ${imp}) 코어가 완충실/커스터마이즈에 의존하지 않게 경계를 지키세요.`,
        ];
      }
    }
  }
  return null;
}

let raw = "";
process.stdin.on("data", (c) => (raw += c));
process.stdin.on("end", () => {
  let d = null;
  try {
    d = decide(JSON.parse(raw || "{}"));
  } catch (_) {
    return process.exit(0); // fail-safe: never block on malformed input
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
