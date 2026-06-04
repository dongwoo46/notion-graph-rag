#!/usr/bin/env bash
# 레벨2 준비 — 한 repo 에 .claude 는 하나만 활성이므로 작업본 2개를 만든다.
# (HARNESS-COMPARISON-GUIDE §1.1 방법 ㄴ)
set -euo pipefail

SRC="${1:-$HOME/Desktop/notion-graph-rag}"
DST="${2:-$HOME/Desktop/harness-ab}"

mkdir -p "$DST"

# A = devkit : .claude-devkit 를 .claude 로 승격
rm -rf "$DST/harness-A"
cp -R "$SRC" "$DST/harness-A"
( cd "$DST/harness-A" && rm -rf .claude && mv .claude-devkit .claude )
echo "A(devkit) → $DST/harness-A  (.claude = devkit governance hooks)"

# B = mine : 현재 .claude 를 그대로 사용
rm -rf "$DST/harness-B"
cp -R "$SRC" "$DST/harness-B"
echo "B(mine)   → $DST/harness-B  (.claude = paper-trading orchestration hooks)"

cat <<'NOTE'

다음:
  - 두 폴더에서 각각 claude code 세션을 새로 시작한다(훅은 세션 시작 시 로드).
  - 시각 시연이면  : level2-playwright.mjs (두 탭 동시 캡처)
  - ②④ 정량측정이면: level2-measure.sh   (headless claude -p, 턴/토큰/비용 JSON)
NOTE
