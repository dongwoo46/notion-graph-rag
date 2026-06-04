# Notion Graph RAG

Notion 데이터를 Neo4j에 그래프로 저장하고, 관련 chunk와 주변 graph context를 검색해 Claude Code나 Codex에 넘기는 로컬 Graph RAG 프로젝트입니다.

## 목표

```text
Notion API / Notion MCP / JSON export
-> Page, Block, Chunk, Tag를 Neo4j에 저장
-> 로컬 embedding 저장
-> LangChain Neo4jVector로 관련 문맥 검색
-> Codex/Claude가 검색된 context를 읽고 답변
```

API 서버는 지금 단계에서 필요하지 않습니다. CLI로 동기화하고 검색하면 됩니다.

## 현재 구축 범위

현재 기준 루트 페이지는 Notion의 `앱 기획 프로젝트`입니다.

```text
앱 기획 프로젝트
  개발
  산출물
  문서
  앱 개발 프로젝트 관리 2026 (v1.0)
```

`scripts/export_app_planning_project.py`는 이 루트 페이지의 직접 하위 database item을 전부 Page 노드로 export하고, `앱 개발 프로젝트 관리 2026 (v1.0)`는 본문 block까지 포함합니다.

```bash
NOTION_TOKEN=... .venv/bin/python scripts/export_app_planning_project.py \
  --output exports/app_planning_project_export.json

.venv/bin/python scripts/sync_json.py exports/app_planning_project_export.json
```

생성된 export는 현재 `exports/app_planning_project_export.json`에 있습니다.

## 설치

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

`.env`에는 Neo4j 접속 정보를 넣습니다. 기본 embedding provider는 `sentence-transformers`라서 API 키가 필요 없습니다.

```env
EMBEDDING_PROVIDER=sentence-transformers
EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
EMBEDDING_DIMENSIONS=384
```

처음 설치할 때는 sentence-transformers extra를 포함합니다.

```bash
pip install -e ".[sentence-transformers,dev]"
```

Ollama embedding을 쓰려면:

```bash
pip install -e ".[ollama,dev]"
ollama pull nomic-embed-text
```

그리고 `.env`에 아래를 추가합니다.

```env
EMBEDDING_PROVIDER=ollama
EMBEDDING_MODEL=nomic-embed-text
EMBEDDING_DIMENSIONS=768
OLLAMA_BASE_URL=http://localhost:11434
```

## Neo4j 실행 예시

이 repo에는 `docker-compose.yml`이 있으면 그걸 우선 사용합니다.

```bash
docker compose up -d
```

직접 Docker로 실행하려면:

```bash
docker run \
  --name notion-neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/password \
  neo4j:5
```

Neo4j Browser는 `http://localhost:7474`에서 확인할 수 있습니다.

## 원하는 Notion 페이지 넣기

1. Notion integration token을 준비합니다.

```bash
export NOTION_TOKEN=secret_or_ntn_...
```

2. 원하는 루트 페이지를 Notion integration에 공유합니다.

3. 루트 page id를 확인합니다. Notion URL의 32자리 id를 사용하면 됩니다.

4. 현재 스크립트의 기본 루트를 바꾸거나 옵션으로 지정합니다.

```bash
.venv/bin/python scripts/export_app_planning_project.py \
  --root-page-id 3301a1c9-6f96-808a-9e9c-c54a9d485d35 \
  --output exports/my_notion_export.json
```

5. Neo4j에 저장합니다.

```bash
.venv/bin/python scripts/sync_json.py exports/my_notion_export.json
```

기존 graph를 비우고 다시 시작하려면:

```bash
.venv/bin/python scripts/clear_graph.py
.venv/bin/python scripts/sync_json.py exports/my_notion_export.json
```

## 샘플 데이터 넣기

```bash
python scripts/sync_json.py examples/notion_export.sample.json
```

임베딩 없이 그래프 구조만 먼저 넣으려면:

```bash
python scripts/sync_json.py examples/notion_export.sample.json --no-embed
```

## 검색

```bash
python scripts/ask.py "Notion Graph RAG 구현 목표가 뭐야?"
```

출력된 `CONTEXT`를 Claude Code나 Codex에 그대로 붙여서 답변하게 만들 수 있습니다.

예시:

```bash
.venv/bin/python scripts/ask.py "앱 기획 프로젝트의 산출물은 뭐가 있어?"
```

## 현재 구조

```text
src/notion_graph_rag/
  graph_store.py   Neo4j upsert
  retriever.py     LangChain Neo4jVector 검색
  graph_expander.py 검색된 chunk 주변 Page/Tag/Link 확장
  chunker.py       텍스트 분할
  embeddings.py    sentence-transformers/hash/Ollama embedding
scripts/
  export_app_planning_project.py  Notion API에서 앱 기획 프로젝트 export
  sync_json.py     JSON export를 Neo4j에 저장
  ask.py           질문에 맞는 context 검색
  clear_graph.py   Neo4j graph 초기화
  inspect_graph.py Neo4j node/relationship 카운트 확인
```

## 운영 원칙

1. 루트 페이지를 정합니다.
2. 루트의 직접 child database를 가져옵니다.
3. database item은 Page 노드로 등록합니다.
4. 중요한 페이지는 본문 block까지 가져옵니다.
5. 질문할 때는 `ask.py`가 검색 context를 만들고, 최종 답변은 Claude Code/Codex가 생성합니다.

Notion MCP 입력 형식은 [docs/notion_mcp_input.md](docs/notion_mcp_input.md)를 참고합니다.
Claude Code/Codex 운용 지침은 [docs/CLAUDE.md](docs/CLAUDE.md)를 참고합니다.
