#!/usr/bin/env node
/**
 * devkit OpenAPI contract-diff helper (starter).
 *
 * Compares two OpenAPI JSON schemas (old → new) and reports likely BREAKING changes
 * for the design ↔ FastAPI route ↔ client contract:
 *   - removed endpoint (path or method)
 *   - removed/renamed required parameter, or a NEW required parameter
 *   - removed response field (2xx JSON)
 *   - newly-required request-body field
 * Exit 1 if breaking changes are found (so a CI step or verifyCommand can gate),
 * 0 if compatible, 2 on usage error. NOT exhaustive — a starting check, tune per repo.
 *
 * Usage: node openapi-diff.js <old.json> <new.json>
 */
"use strict";
const fs = require("fs");

function load(p) {
  return JSON.parse(fs.readFileSync(p, "utf8"));
}

function deref(doc, node, seen) {
  if (!node || typeof node !== "object") return node || {};
  if (node.$ref) {
    if (seen.has(node.$ref)) return {};
    seen.add(node.$ref);
    const parts = node.$ref.replace(/^#\//, "").split("/");
    let t = doc;
    for (const k of parts) t = t && t[k];
    return deref(doc, t, seen);
  }
  return node;
}

// property keys + required set of an object schema (one level, refs + allOf resolved)
function props(doc, schema) {
  const s = deref(doc, schema, new Set());
  let properties = s.properties || {};
  let required = s.required || [];
  if (Array.isArray(s.allOf)) {
    properties = {};
    required = [];
    for (const part of s.allOf) {
      const p = deref(doc, part, new Set());
      Object.assign(properties, p.properties || {});
      required = required.concat(p.required || []);
    }
  }
  return { keys: new Set(Object.keys(properties)), required: new Set(required) };
}

function jsonSchemaOf(doc, container) {
  const c = deref(doc, container, new Set());
  const content = c.content || {};
  const mt = content["application/json"] || Object.values(content)[0];
  return mt && mt.schema ? mt.schema : null;
}

function respSchema(doc, op) {
  const responses = op.responses || {};
  for (const code of Object.keys(responses)) {
    if (/^2/.test(code)) return jsonSchemaOf(doc, responses[code]);
  }
  return null;
}

const METHODS = ["get", "post", "put", "patch", "delete", "head", "options"];
const breaking = [];
const B = (m) => breaking.push(m);

const [, , oldPath, newPath] = process.argv;
if (!oldPath || !newPath) {
  console.error("usage: node openapi-diff.js <old.json> <new.json>");
  process.exit(2);
}

const oldDoc = load(oldPath);
const newDoc = load(newPath);
const oldPaths = oldDoc.paths || {};
const newPaths = newDoc.paths || {};

for (const p of Object.keys(oldPaths)) {
  if (!newPaths[p]) {
    B(`endpoint 제거: ${p}`);
    continue;
  }
  for (const m of METHODS) {
    const oOp = oldPaths[p][m];
    if (!oOp) continue;
    const nOp = newPaths[p][m];
    if (!nOp) {
      B(`endpoint 제거: ${m.toUpperCase()} ${p}`);
      continue;
    }
    const tag = `${m.toUpperCase()} ${p}`;

    // parameters
    const oParams = (oOp.parameters || []).map((x) => deref(oldDoc, x, new Set()));
    const nParams = (nOp.parameters || []).map((x) => deref(newDoc, x, new Set()));
    for (const np of nParams) {
      if (!np.required) continue;
      const match = oParams.find((x) => x.name === np.name && x.in === np.in);
      if (!match) B(`새 필수 파라미터: ${tag} (${np.in} ${np.name})`);
      else if (!match.required) B(`파라미터 필수화: ${tag} (${np.in} ${np.name})`);
    }
    for (const op of oParams) {
      const still = nParams.find((x) => x.name === op.name && x.in === op.in);
      if (op.required && !still) B(`필수 파라미터 제거: ${tag} (${op.in} ${op.name})`);
    }

    // response (2xx JSON) — removed field breaks clients
    const oResp = respSchema(oldDoc, oOp);
    const nResp = respSchema(newDoc, nOp);
    if (oResp && nResp) {
      const a = props(oldDoc, oResp);
      const b = props(newDoc, nResp);
      for (const k of a.keys) if (!b.keys.has(k)) B(`응답 필드 제거: ${tag} → ${k}`);
    }

    // request body — newly-required field breaks clients
    const oReq = jsonSchemaOf(oldDoc, oOp.requestBody);
    const nReq = jsonSchemaOf(newDoc, nOp.requestBody);
    if (oReq && nReq) {
      const a = props(oldDoc, oReq);
      const b = props(newDoc, nReq);
      for (const k of b.required) if (!a.required.has(k)) B(`새 필수 요청 필드: ${tag} → ${k}`);
    }
  }
}

if (breaking.length) {
  console.log(`BREAKING 변경 ${breaking.length}건:`);
  for (const b of breaking) console.log("  - " + b);
  process.exit(1);
}
console.log("breaking 변경 없음 (호환).");
process.exit(0);
