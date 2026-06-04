# Notion MCP Input

이 프로젝트의 Python 코드는 Notion MCP 서버를 직접 실행하지 않습니다. Codex나 Claude Code가 Notion MCP 도구로 데이터를 읽고, 그 결과를 아래 JSON 형태로 저장한 뒤 `scripts/sync_json.py`로 Neo4j에 넣는 구조입니다.

## JSON Schema Shape

```json
{
  "pages": [
    {
      "id": "notion-page-id",
      "title": "Page title",
      "url": "https://www.notion.so/...",
      "last_edited_time": "2026-06-02T00:00:00.000Z",
      "tags": ["project", "rag"],
      "links_to": ["other-page-id"],
      "blocks": [
        {
          "id": "notion-block-id",
          "type": "paragraph",
          "text": "Block text"
        }
      ]
    }
  ]
}
```

## Workflow

1. Codex/Claude Code에서 Notion MCP로 원하는 workspace/page/database를 읽습니다.
2. 페이지 title, url, last edited time, block text, relation/tag 정보를 위 JSON 형태로 정리합니다.
3. 파일을 `exports/notion.json` 같은 경로에 저장합니다.
4. 아래 명령으로 Neo4j에 저장합니다.

```bash
python scripts/sync_json.py exports/notion.json
```

처음에는 모든 Notion을 한 번에 넣지 말고 작은 페이지 몇 개로 그래프 구조가 맞는지 확인하는 게 좋습니다.

