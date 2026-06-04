#!/bin/bash
# PostToolUse(Edit|Write) — 변경된 영역을 dirty 목록에 기록 (검증은 Stop 훅에서 1회)
# 스택: FastAPI(Python) backend + Next.js(TS) frontend

INPUT=$(cat)
FILE_PATH=$(echo "$INPUT" | python3 -c "
import sys, json
d = json.load(sys.stdin)
print(d.get('tool_input', {}).get('file_path', ''))
" 2>/dev/null)

# 경로 정규화 (Windows 백슬래시 → 슬래시)
FILE_PATH=$(echo "$FILE_PATH" | tr '\\' '/')

# 소스 파일이 아니면 skip
if [[ "$FILE_PATH" != *.py && "$FILE_PATH" != *.ts && "$FILE_PATH" != *.tsx ]]; then
  exit 0
fi

DIRTY_FILE="/tmp/.claude_dirty_services"

record() {
  grep -qF "$1" "$DIRTY_FILE" 2>/dev/null || echo "$1" >> "$DIRTY_FILE"
}

# 프론트(web) 변경 → web 디렉터리 단위로 typecheck 예약
if [[ "$FILE_PATH" == *"/web/"* && ( "$FILE_PATH" == *.ts || "$FILE_PATH" == *.tsx ) ]]; then
  WEBDIR="${FILE_PATH%%/web/*}/web"
  record "web|${WEBDIR}"

# 백엔드(Python) 변경 → 파일 단위 syntax 체크 예약
elif [[ "$FILE_PATH" == *.py ]]; then
  record "python|${FILE_PATH}"
fi
