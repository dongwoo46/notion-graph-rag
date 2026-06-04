#!/usr/bin/env python
import argparse
import json
import os
import time
import urllib.error
import urllib.request
from collections import deque
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from notion_graph_rag.config import load_settings
from notion_graph_rag.graph_store import GraphStore


NOTION_VERSION = "2022-06-28"
ROOT_PAGE_ID = "3301a1c9-6f96-808a-9e9c-c54a9d485d35"
APP_DEV_PROJECT_PAGE_ID = "31b1a1c9-6f96-8098-b90d-c43f6a21fc72"
COST_RELATED_PAGE_IDS = [
    "36c1a1c9-6f96-80a7-a45e-ec2d5923e835",  # 매출 시나리오 기획
    "35f1a1c9-6f96-80b7-a948-cac5406727f4",  # 260508 BM 회의
    "35a1a1c9-6f96-80d3-890e-f72ae2341f07",  # 비즈니스 모델 보고서
    "3591a1c9-6f96-80e3-acaf-e68777a7430b",  # 비코 페이월 및 모험 XP / 마일스톤 보상 모델 개선안
    "3591a1c9-6f96-80a4-b0d0-d75135ce4742",  # 비즈니스 모델 정책
    "3591a1c9-6f96-8071-a911-f40c7bd19d38",  # 권한 체계 정책
    "3561a1c9-6f96-80bb-b3e8-fc5728dfb65b",  # 비즈니스 모델 정책
    "3121a1c9-6f96-802c-8709-cb392f612f8c",  # 제품 및 권한 체계 정의서 (v1.0)
    "36f1a1c9-6f96-8078-8c0d-f309df4167e5",  # 개발 요청 1차 리뷰 - 영양제 플로우 등
    "3281a1c9-6f96-8031-ab58-e5423ae89be0",  # 260319 상세 회의
    "3271a1c9-6f96-8057-8e93-dbc4781dced8",  # 260312 상세 회의 - 3차
    "3261a1c9-6f96-8032-8443-ea8931854f7a",  # 260312 상세 회의 - 1차
    "3221a1c9-6f96-8066-a34b-ecfd363210e1",  # 260313 진행 현황 브리핑 (to 개발팀)
    "31b1a1c9-6f96-8064-bebd-cd5746d472b1",  # 260309 앱 개발 Kick-off
]


def compact_id(value: str) -> str:
    return value.replace("-", "")


def notion_id(value: str) -> str:
    value = value.replace("-", "")
    if len(value) != 32:
        return value
    return f"{value[:8]}-{value[8:12]}-{value[12:16]}-{value[16:20]}-{value[20:]}"


class NotionClient:
    def __init__(self, token: str, delay: float = 0.35):
        self.token = token
        self.delay = delay

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        time.sleep(self.delay)
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"https://api.notion.com/v1/{path.lstrip('/')}",
            data=body,
            method=method,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Notion-Version": NOTION_VERSION,
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            text = exc.read().decode("utf-8")
            raise RuntimeError(f"Notion API {method} {path} failed: {exc.code} {text}") from exc

    def get_page(self, page_id: str) -> dict[str, Any]:
        return self.request("GET", f"pages/{notion_id(page_id)}")

    def get_database(self, database_id: str) -> dict[str, Any]:
        return self.request("GET", f"databases/{notion_id(database_id)}")

    def get_block_children(self, block_id: str) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        cursor: str | None = None
        while True:
            suffix = f"?page_size=100"
            if cursor:
                suffix += f"&start_cursor={cursor}"
            data = self.request("GET", f"blocks/{notion_id(block_id)}/children{suffix}")
            results.extend(data.get("results", []))
            if not data.get("has_more"):
                return results
            cursor = data.get("next_cursor")

    def query_data_source(self, data_source_id: str) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        cursor: str | None = None
        while True:
            payload: dict[str, Any] = {"page_size": 100}
            if cursor:
                payload["start_cursor"] = cursor
            data = self.request("POST", f"data_sources/{notion_id(data_source_id)}/query", payload)
            results.extend(data.get("results", []))
            if not data.get("has_more"):
                return results
            cursor = data.get("next_cursor")

    def query_database(self, database_id: str) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        cursor: str | None = None
        while True:
            payload: dict[str, Any] = {"page_size": 100}
            if cursor:
                payload["start_cursor"] = cursor
            data = self.request("POST", f"databases/{notion_id(database_id)}/query", payload)
            results.extend(data.get("results", []))
            if not data.get("has_more"):
                return results
            cursor = data.get("next_cursor")


def plain_text(rich_text: list[dict[str, Any]]) -> str:
    return "".join(part.get("plain_text", "") for part in rich_text)


def title_from_properties(properties: dict[str, Any]) -> str:
    for prop in properties.values():
        if prop.get("type") == "title":
            title = plain_text(prop.get("title", []))
            if title.strip():
                return title.strip()
    return "Untitled"


def page_title(page: dict[str, Any]) -> str:
    properties = page.get("properties", {})
    return title_from_properties(properties)


def title_from_rich_text_mentions(rich_text: list[dict[str, Any]]) -> str | None:
    text = plain_text(rich_text).strip()
    return text or None


def property_summary(properties: dict[str, Any]) -> str:
    chunks: list[str] = []
    for name, prop in properties.items():
        prop_type = prop.get("type")
        if prop_type == "title":
            continue
        value = ""
        if prop_type == "select" and prop.get("select"):
            value = prop["select"].get("name", "")
        elif prop_type == "status" and prop.get("status"):
            value = prop["status"].get("name", "")
        elif prop_type == "multi_select":
            value = ", ".join(item.get("name", "") for item in prop.get("multi_select", []))
        elif prop_type == "people":
            value = ", ".join(item.get("name", "") for item in prop.get("people", []))
        elif prop_type == "date" and prop.get("date"):
            date = prop["date"]
            value = date.get("start", "")
            if date.get("end"):
                value += f" ~ {date['end']}"
        elif prop_type == "relation":
            ids = [item.get("id", "") for item in prop.get("relation", [])]
            value = ", ".join(ids)
        elif prop_type == "rich_text":
            value = plain_text(prop.get("rich_text", []))
        elif prop_type == "checkbox":
            value = str(prop.get("checkbox"))
        elif prop_type == "number":
            value = str(prop.get("number"))
        if value:
            chunks.append(f"{name}: {value}")
    return ". ".join(chunks)


def export_page_from_database_item(
    item: dict[str, Any],
    parent_id: str,
    extra_tags: list[str],
) -> dict[str, Any]:
    item_id = compact_id(item["id"])
    title = page_title(item)
    links_to = {compact_id(parent_id)}
    for prop in item.get("properties", {}).values():
        if prop.get("type") == "title":
            links_to.update(rich_text_links(prop.get("title", [])))
        elif prop.get("type") == "rich_text":
            links_to.update(rich_text_links(prop.get("rich_text", [])))
        elif prop.get("type") == "relation":
            links_to.update(link.get("id") for link in prop.get("relation", []) if link.get("id"))

    summary = property_summary(item.get("properties", {}))
    blocks = []
    if summary:
        blocks.append(
            {
                "id": f"{item_id}-properties",
                "type": "properties",
                "text": summary,
            }
        )

    return {
        "id": item_id,
        "title": title,
        "url": item.get("url"),
        "last_edited_time": item.get("last_edited_time"),
        "tags": ["notion-api", "app-planning-project", *extra_tags],
        "links_to": sorted(compact_id(link) for link in links_to if link),
        "blocks": blocks,
    }


def rich_text_links(rich_text: list[dict[str, Any]]) -> list[str]:
    links: list[str] = []
    for item in rich_text:
        mention = item.get("mention")
        if mention and mention.get("type") == "page":
            page_id = mention.get("page", {}).get("id")
            if page_id:
                links.append(page_id)
        text = item.get("text", {})
        link = text.get("link") if text else None
        if link and link.get("url", "").startswith("/"):
            links.append(link["url"].strip("/"))
    return links


def block_to_text(block: dict[str, Any]) -> tuple[str, list[str]]:
    block_type = block.get("type", "unknown")
    value = block.get(block_type, {})
    links: list[str] = []
    if "rich_text" in value:
        rich_text = value.get("rich_text", [])
        links.extend(rich_text_links(rich_text))
        return plain_text(rich_text).strip(), links
    if block_type == "child_database":
        return value.get("title", "Untitled database"), links
    if block_type == "child_page":
        return value.get("title", "Untitled page"), links
    if block_type == "to_do":
        text = plain_text(value.get("rich_text", [])).strip()
        return f"[{'x' if value.get('checked') else ' '}] {text}", links
    if block_type == "file":
        file_data = value.get("file") or value.get("external") or {}
        return f"첨부파일: {file_data.get('url', '')}".strip(), links
    return "", links


def export_page(
    client: NotionClient,
    page: dict[str, Any],
    parent_id: str | None,
    queue: deque[tuple[str, str | None]],
    seen_queue: set[str],
    include_body: bool = True,
) -> dict[str, Any]:
    page_id = compact_id(page["id"])
    title = page_title(page)
    blocks = []
    links_to = set()
    if parent_id:
        links_to.add(compact_id(parent_id))

    summary = property_summary(page.get("properties", {}))
    if summary:
        blocks.append(
            {
                "id": f"{page_id}-properties",
                "type": "properties",
                "text": summary,
            }
        )

    for prop in page.get("properties", {}).values():
        if prop.get("type") == "title":
            links_to.update(rich_text_links(prop.get("title", [])))
        if prop.get("type") == "rich_text":
            links_to.update(rich_text_links(prop.get("rich_text", [])))
        if prop.get("type") == "relation":
            links_to.update(item.get("id") for item in prop.get("relation", []) if item.get("id"))

    if include_body:
        for block in client.get_block_children(page_id):
            block_type = block.get("type", "unknown")
            text, links = block_to_text(block)
            links_to.update(links)
            if text:
                blocks.append({"id": block["id"], "type": block_type, "text": text})

            if block_type == "child_page":
                child_id = compact_id(block["id"])
                links_to.add(child_id)
                if child_id not in seen_queue:
                    seen_queue.add(child_id)
                    queue.append((child_id, page_id))
            elif block_type == "child_database":
                db_id = compact_id(block["id"])
                links_to.add(db_id)
                if db_id not in seen_queue:
                    seen_queue.add(db_id)
                    queue.append((db_id, page_id))
            elif block.get("has_children"):
                child_texts = client.get_block_children(block["id"])
                for child in child_texts:
                    child_text, child_links = block_to_text(child)
                    links_to.update(child_links)
                    if child_text:
                        blocks.append(
                            {
                                "id": child["id"],
                                "type": child.get("type", "unknown"),
                                "text": child_text,
                            }
                        )

    return {
        "id": page_id,
        "title": title,
        "url": page.get("url"),
        "last_edited_time": page.get("last_edited_time"),
        "tags": ["notion-api", "app-planning-project"],
        "links_to": sorted(compact_id(link) for link in links_to if link),
        "blocks": blocks,
    }


def export_database(
    client: NotionClient,
    database_id: str,
    parent_id: str | None,
    queue: deque[tuple[str, str | None]],
    seen_queue: set[str],
    include_item_pages: bool,
) -> list[dict[str, Any]]:
    database = client.get_database(database_id)
    database_id = compact_id(database["id"])
    title = plain_text(database.get("title", [])) or "Untitled database"
    links_to = {compact_id(parent_id)} if parent_id else set()
    data_sources = database.get("data_sources", [])
    blocks = [
        {
            "id": f"{database_id}-schema",
            "type": "database_schema",
            "text": f"데이터베이스: {title}. 속성: {', '.join(database.get('properties', {}).keys())}",
        }
    ]
    for source in data_sources:
        source_id = compact_id(source["id"])
        links_to.add(source_id)
        if source_id not in seen_queue:
            seen_queue.add(source_id)
            queue.append((source_id, database_id))

    item_pages = []
    for item in client.query_database(database_id):
        item_id = compact_id(item["id"])
        item_title = page_title(item)
        summary = property_summary(item.get("properties", {}))
        blocks.append(
            {
                "id": f"{item_id}-row",
                "type": "database_item",
                "text": f"{item_title}" + (f". {summary}" if summary else ""),
            }
        )
        links_to.add(item_id)
        if include_item_pages:
            item_pages.append(
                export_page_from_database_item(item, database_id, [f"database:{title}"])
            )

    database_page = {
        "id": database_id,
        "title": title,
        "url": database.get("url"),
        "last_edited_time": database.get("last_edited_time"),
        "tags": ["notion-api", "app-planning-project", "database"],
        "links_to": sorted(compact_id(link) for link in links_to if link),
        "blocks": blocks,
    }
    return [database_page, *item_pages]


def export_data_source(
    client: NotionClient,
    data_source_id: str,
    parent_id: str | None,
    queue: deque[tuple[str, str | None]],
    seen_queue: set[str],
) -> dict[str, Any]:
    data_source = client.request("GET", f"data_sources/{notion_id(data_source_id)}")
    data_source_id = compact_id(data_source["id"])
    title = plain_text(data_source.get("title", [])) or "Untitled data source"
    links_to = {compact_id(parent_id)} if parent_id else set()
    blocks = [
        {
            "id": f"{data_source_id}-schema",
            "type": "data_source_schema",
            "text": f"데이터소스: {title}. 속성: {', '.join(data_source.get('properties', {}).keys())}",
        }
    ]

    for item in client.query_data_source(data_source_id):
        item_id = compact_id(item["id"])
        item_title = page_title(item)
        summary = property_summary(item.get("properties", {}))
        blocks.append(
            {
                "id": f"{item_id}-row",
                "type": "database_item",
                "text": f"{item_title}" + (f". {summary}" if summary else ""),
            }
        )
        links_to.add(item_id)
        if item_id not in seen_queue:
            seen_queue.add(item_id)
            queue.append((item_id, data_source_id))

    return {
        "id": data_source_id,
        "title": title,
        "url": data_source.get("url"),
        "last_edited_time": data_source.get("last_edited_time"),
        "tags": ["notion-api", "app-planning-project", "data-source"],
        "links_to": sorted(compact_id(link) for link in links_to if link),
        "blocks": blocks,
    }


def export_app_planning(
    root_page_id: str,
    max_pages: int,
    force_body_page_ids: list[str] | None = None,
) -> dict[str, Any]:
    token = os.environ.get("NOTION_TOKEN")
    if not token:
        raise RuntimeError("NOTION_TOKEN is required.")

    client = NotionClient(token)
    pages: list[dict[str, Any]] = []
    seen_exported: set[str] = set()
    force_body_ids = {compact_id(page_id) for page_id in (force_body_page_ids or [])}
    initial_items = [
        (compact_id(root_page_id), None),
        (compact_id(APP_DEV_PROJECT_PAGE_ID), compact_id(root_page_id)),
    ]
    initial_items.extend((page_id, compact_id(root_page_id)) for page_id in sorted(force_body_ids))

    seen_queue: set[str] = {item_id for item_id, _ in initial_items}
    queue: deque[tuple[str, str | None]] = deque(initial_items)

    while queue and len(pages) < max_pages:
        object_id, parent_id = queue.popleft()
        if object_id in seen_exported:
            continue
        seen_exported.add(object_id)

        try:
            try:
                page = client.get_page(object_id)
                include_body = object_id in {
                    compact_id(root_page_id),
                    compact_id(APP_DEV_PROJECT_PAGE_ID),
                } or object_id in force_body_ids
                pages.append(export_page(client, page, parent_id, queue, seen_queue, include_body))
                continue
            except RuntimeError as page_error:
                if "404" not in str(page_error) and "is a database" not in str(page_error):
                    raise

            try:
                pages.extend(
                    export_database(
                        client,
                        object_id,
                        parent_id,
                        queue,
                        seen_queue,
                        include_item_pages=True,
                    )
                )
                continue
            except RuntimeError as database_error:
                if "404" not in str(database_error) and "is a data_source" not in str(database_error):
                    raise

            pages.append(export_data_source(client, object_id, parent_id, queue, seen_queue))
        except RuntimeError as exc:
            pages.append(
                {
                    "id": object_id,
                    "title": f" inaccessible: {object_id}",
                    "url": None,
                    "last_edited_time": None,
                    "tags": ["notion-api", "app-planning-project", "inaccessible"],
                    "links_to": [compact_id(parent_id)] if parent_id else [],
                    "blocks": [{"id": f"{object_id}-error", "type": "error", "text": str(exc)}],
                }
            )

    return {
        "meta": {
            "root_page_id": compact_id(root_page_id),
            "exported_at": datetime.now(UTC).isoformat(),
        },
        "pages": pages,
    }


def export_changed_from_neo4j(max_pages: int) -> dict[str, Any]:
    token = os.environ.get("NOTION_TOKEN")
    if not token:
        raise RuntimeError("NOTION_TOKEN is required.")

    settings = load_settings()
    store = GraphStore(settings)
    try:
        store.verify_connection()
        stored_times = store.get_page_last_edited_times()
    finally:
        store.close()

    client = NotionClient(token)
    pages: list[dict[str, Any]] = []
    checked = 0
    skipped = 0
    inaccessible = 0

    for object_id, stored_time in sorted(stored_times.items()):
        if checked >= max_pages:
            break
        checked += 1

        try:
            try:
                page = client.get_page(object_id)
                current_time = page.get("last_edited_time")
                if stored_time == current_time:
                    skipped += 1
                    continue
                pages.append(
                    export_page(
                        client,
                        page,
                        parent_id=None,
                        queue=deque(),
                        seen_queue=set(),
                        include_body=True,
                    )
                )
                continue
            except RuntimeError as page_error:
                if "404" not in str(page_error) and "is a database" not in str(page_error):
                    raise

            try:
                database = client.get_database(object_id)
                current_time = database.get("last_edited_time")
                if stored_time == current_time:
                    skipped += 1
                    continue
                pages.extend(
                    export_database(
                        client,
                        object_id,
                        parent_id=None,
                        queue=deque(),
                        seen_queue=set(),
                        include_item_pages=True,
                    )
                )
                continue
            except RuntimeError as database_error:
                if "404" not in str(database_error) and "is a data_source" not in str(database_error):
                    raise

            data_source = client.request("GET", f"data_sources/{notion_id(object_id)}")
            current_time = data_source.get("last_edited_time")
            if stored_time == current_time:
                skipped += 1
                continue
            pages.append(
                export_data_source(
                    client,
                    object_id,
                    parent_id=None,
                    queue=deque(),
                    seen_queue=set(),
                )
            )
        except RuntimeError as exc:
            inaccessible += 1
            print(f"Skipped inaccessible object {object_id}: {exc}")

    print(
        "Checked "
        f"{checked} Neo4j pages. "
        f"Unchanged: {skipped}. "
        f"Changed/exported: {len(pages)}. "
        f"Inaccessible: {inaccessible}."
    )
    return {
        "meta": {
            "root_page_id": store_root_page_id(),
            "exported_at": datetime.now(UTC).isoformat(),
        },
        "pages": pages,
    }


def store_root_page_id() -> str | None:
    settings = load_settings()
    store = GraphStore(settings)
    try:
        store.verify_connection()
        return store.get_sync_root_page_id()
    finally:
        store.close()


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Export App Planning Project from Notion.")
    parser.add_argument("--root-page-id", default=ROOT_PAGE_ID)
    parser.add_argument("--output", type=Path, default=Path("exports/app_planning_project_export.json"))
    parser.add_argument("--max-pages", type=int, default=500)
    parser.add_argument(
        "--include-cost-pages",
        action="store_true",
        help="Fetch full bodies for the current cost/BM/paywall candidate pages.",
    )
    parser.add_argument(
        "--include-page-id",
        action="append",
        default=[],
        help="Fetch full body for a specific Notion page ID. Can be passed multiple times.",
    )
    parser.add_argument(
        "--changed-only-from-neo4j",
        action="store_true",
        help="Fetch full Notion bodies only for Neo4j pages whose last_edited_time changed.",
    )
    parser.add_argument(
        "--use-neo4j-sync-root",
        action="store_true",
        help="Use the root page ID recorded in Neo4j SyncRoot as --root-page-id.",
    )
    args = parser.parse_args()

    force_body_page_ids = list(args.include_page_id)
    if args.include_cost_pages:
        force_body_page_ids.extend(COST_RELATED_PAGE_IDS)

    if args.changed_only_from_neo4j:
        export = export_changed_from_neo4j(args.max_pages)
    else:
        if args.use_neo4j_sync_root:
            root_page_id = store_root_page_id()
            if not root_page_id:
                raise RuntimeError("No SyncRoot root_page_id is recorded in Neo4j.")
            args.root_page_id = root_page_id
        export = export_app_planning(args.root_page_id, args.max_pages, force_body_page_ids)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(export, ensure_ascii=False, indent=2))
    print(f"Wrote {len(export['pages'])} pages to {args.output}")


if __name__ == "__main__":
    main()
