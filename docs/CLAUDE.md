# CLAUDE.md

이 문서는 Claude Code나 Codex가 이 repo를 열었을 때 Notion Graph RAG를 같은 방식으로 재구축하기 위한 실행 지침입니다.

## 목적

Notion의 특정 루트 페이지를 기준으로 하위 페이지와 database item을 Neo4j에 저장하고, 로컬 embedding 기반 RAG context를 생성한다. 최종 답변 생성은 별도 API 서버가 아니라 Claude Code/Codex가 `scripts/ask.py` 결과를 읽고 수행한다.

## 현재 기준 루트

```text
앱 기획 프로젝트
page_id: 3301a1c9-6f96-808a-9e9c-c54a9d485d35
```

이 루트 아래의 주요 child database:

```text
개발
산출물
문서
```

추가로 `앱 개발 프로젝트 관리 2026 (v1.0)` 페이지를 본문 포함 대상으로 둔다.

```text
page_id: 31b1a1c9-6f96-8098-b90d-c43f6a21fc72
```

## 구축 순서

1. `.env`에 Neo4j와 embedding 설정이 있는지 확인한다.

```env
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=password
NEO4J_DATABASE=neo4j
EMBEDDING_PROVIDER=sentence-transformers
EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
EMBEDDING_DIMENSIONS=384
```

2. Neo4j를 실행한다.

```bash
docker compose up -d
```

3. Notion token을 환경변수로 제공한다.

```bash
export NOTION_TOKEN=...
```

4. Notion export를 생성한다.

```bash
.venv/bin/python scripts/export_app_planning_project.py \
  --output exports/app_planning_project_export.json
```

5. 필요하면 기존 graph를 비운다.

```bash
.venv/bin/python scripts/clear_graph.py
```

6. Neo4j에 sync한다.

```bash
.venv/bin/python scripts/sync_json.py exports/app_planning_project_export.json
```

7. 카운트를 확인한다.

```bash
.venv/bin/python scripts/inspect_graph.py
```

8. 질문 context를 생성한다.

```bash
.venv/bin/python scripts/ask.py "앱 기획 프로젝트의 산출물은 뭐야?"
```

## 설계 메모

`scripts/export_app_planning_project.py`는 직접 child database의 item을 Page 노드로 등록한다. 모든 item 본문을 즉시 DFS로 긁으면 Notion API 요청량이 커지므로, 현재는 루트 페이지와 `앱 개발 프로젝트 관리 2026 (v1.0)`만 본문 block까지 포함한다.

추후 특정 page의 본문이 필요하면 해당 page id를 본문 포함 대상으로 추가하거나, 별도 DFS export 옵션을 만든다.

## 사용자가 자기 페이지를 넣는 방법

다른 사용자는 `--root-page-id`만 바꾸면 된다.

```bash
.venv/bin/python scripts/export_app_planning_project.py \
  --root-page-id <사용자_루트_PAGE_ID> \
  --output exports/my_export.json

.venv/bin/python scripts/sync_json.py exports/my_export.json
```

루트 페이지는 반드시 Notion integration에 공유되어 있어야 한다. 하위 database가 보이지 않으면 해당 database나 상위 페이지의 공유 권한을 확인한다.
