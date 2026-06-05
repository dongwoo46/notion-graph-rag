# TODO

## Figma/화면정의 Neo4j 연동

목표: Figma 전체 파일을 수집하지 않고, 기능 개발에 필요한 화면만 Neo4j에 수동/부분 삽입해서 Notion 기획 문서와 함께 RAG 검색되도록 한다.

### 방향

- Figma MCP는 전체 ingestion 용도로 사용하지 않는다.
- Figma API 접근이 없다는 전제로 설계한다.
- 필요한 기능 화면만 선별해서 Neo4j에 넣는다.
- Neo4j에는 Figma 원본 전체 구조가 아니라 개발에 필요한 화면 정의 정보만 저장한다.
- Figma URL은 참조 링크로 저장하고, 검색 대상은 화면명/기능명/상태/텍스트/컴포넌트/개발 메모로 제한한다.

### Neo4j 모델 초안

- `Feature`: 기능 단위
- `FigmaScreen`: 개발자가 참고할 Figma 화면
- `FigmaText`: 화면 내 주요 문구
- `FigmaComponent`: 화면에서 사용하는 주요 컴포넌트
- `NotionPage`: 기존 기획 문서

관계 초안:

- `(Feature)-[:HAS_SCREEN]->(FigmaScreen)`
- `(Feature)-[:HAS_SPEC]->(NotionPage)`
- `(FigmaScreen)-[:HAS_TEXT]->(FigmaText)`
- `(FigmaScreen)-[:USES_COMPONENT]->(FigmaComponent)`
- `(FigmaScreen)-[:RELATED_TO]->(NotionPage)`

### 스크립트 작업

- `scripts/add_figma_screen.py` 추가
  - `--feature`
  - `--screen-name`
  - `--figma-url`
  - `--summary`
  - `--state` 반복 입력
  - `--ui-text` 반복 입력
  - `--component` 반복 입력
  - `--note` 반복 입력
- 삽입 시 검색용 `Chunk` 생성
  - 기능명
  - 화면명
  - 요약
  - 상태
  - UI 텍스트
  - 컴포넌트명
  - 개발 메모
- 기존 벡터 검색에서 Figma 화면 chunk도 같이 검색되도록 확장
- 기존 Notion 문서와 키워드 기반 연결
  - 예: `캐릭터 선택`, `캐릭터 구매`, `레벨`, `인벤토리`

### 사용 예시

```bash
.venv/bin/python scripts/add_figma_screen.py \
  --feature "캐릭터 선택" \
  --screen-name "캐릭터 선택 화면" \
  --figma-url "https://figma.com/..." \
  --summary "알 부화 후 캐릭터를 선택하는 화면" \
  --state default \
  --state selected \
  --ui-text "이 캐릭터로 시작하기" \
  --component CharacterCard \
  --component PrimaryButton \
  --note "최초 선택 이후 변경은 변경권 정책과 연결"
```

### 검색 목표

아래 질문에서 Notion 기획 문서와 Figma 화면 정의가 같이 검색되어야 한다.

```text
캐릭터 선택 화면 개발에 필요한 기획과 UI 알려줘
캐릭터 구매 개발할 때 필요한 화면 정의와 정책 알려줘
레벨 보상 UI 개발에 필요한 문서와 화면 알려줘
인벤토리 아이템 리스트 화면 개발에 필요한 UI 텍스트 알려줘
```

### 보류

- Figma 전체 파일 자동 ingestion
- Figma API 기반 주기적 sync
- Figma MCP 기반 대량 수집
- 이미지/좌표/레이어 전체 구조 저장
