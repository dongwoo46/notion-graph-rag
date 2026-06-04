#!/bin/bash
# Stop 훅 — dirty 목록만 검증 (매 edit마다 아닌 turn 종료 시 1회)
# 스택: Python syntax(py_compile) + Next.js typecheck(tsc)

DIRTY_FILE="/tmp/.claude_dirty_services"

[ -f "$DIRTY_FILE" ] && [ -s "$DIRTY_FILE" ] || exit 0

FAILED=0

# venv python 우선, 없으면 시스템 python3
PYBIN="python3"
[ -x "test-harness/devkit/.venv/bin/python" ] && PYBIN="test-harness/devkit/.venv/bin/python"

while IFS='|' read -r type path; do
  case "$type" in
    python)
      echo "🔨 [py_compile] $path"
      if "$PYBIN" -m py_compile "$path" 2>&1; then
        echo "✅ OK"
      else
        echo "❌ FAILED — fix syntax errors before proceeding"
        FAILED=1
      fi
      ;;
    web)
      echo "🔨 [tsc --noEmit] $path"
      if (cd "$path" && npm run typecheck 2>&1); then
        echo "✅ OK"
      else
        echo "❌ FAILED — fix type errors before proceeding"
        FAILED=1
      fi
      ;;
  esac
done < <(sort -u "$DIRTY_FILE")

rm -f "$DIRTY_FILE"

[ $FAILED -ne 0 ] && exit 1
exit 0
