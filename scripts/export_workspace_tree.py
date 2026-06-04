#!/usr/bin/env python
import argparse
import json
import os
import time
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path
from typing import Any


NOTION_VERSION = "2022-06-28"


def compact_id(value: str | None) -> str | None:
    if not value:
        return None
    return value.replace("-", "")


def notion_id(value: str) -> str:
    value = value.replace("-", "")
    if len(value) != 32:
        return value
    return f"{value[:8]}-{value[8:12]}-{value[12:16]}-{value[16:20]}-{value[20:]}"


def load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


class NotionClient:
    def __init__(self, token: str, delay: float = 0.34, retries: int = 5):
        self.token = token
        self.delay = delay
        self.retries = retries

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        last_error: Exception | None = None
        for attempt in range(self.retries + 1):
            time.sleep(self.delay if attempt == 0 else min(2**attempt, 30))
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
                with urllib.request.urlopen(req, timeout=45) as response:
                    return json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                text = exc.read().decode("utf-8")
                last_error = RuntimeError(f"Notion API {method} {path} failed: {exc.code} {text}")
                if exc.code not in {429, 500, 502, 503, 504} or attempt >= self.retries:
                    raise last_error from exc
                print(f"Retrying {method} {path} after HTTP {exc.code}...", flush=True)
            except urllib.error.URLError as exc:
                last_error = exc
                if attempt >= self.retries:
                    raise RuntimeError(f"Notion API {method} {path} failed: {exc}") from exc
                print(f"Retrying {method} {path} after URL error...", flush=True)
        raise RuntimeError(f"Notion API {method} {path} failed: {last_error}")

    def self(self) -> dict[str, Any]:
        return self.request("GET", "users/me")

    def search(self, object_type: str, max_items: int | None = None, progress: bool = False) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        cursor: str | None = None
        while True:
            payload: dict[str, Any] = {
                "page_size": 100,
                "filter": {"property": "object", "value": object_type},
                "sort": {"timestamp": "last_edited_time", "direction": "descending"},
            }
            if cursor:
                payload["start_cursor"] = cursor
            data = self.request("POST", "search", payload)
            results.extend(data.get("results", []))
            if progress:
                print(f"Fetched {len(results)} {object_type}s...", flush=True)
            if max_items is not None and len(results) >= max_items:
                return results[:max_items]
            if not data.get("has_more"):
                return results
            cursor = data.get("next_cursor")

    def get_block(self, block_id: str) -> dict[str, Any]:
        return self.request("GET", f"blocks/{notion_id(block_id)}")


def plain_text(rich_text: list[dict[str, Any]]) -> str:
    return "".join(part.get("plain_text", "") for part in rich_text)


def title_from_properties(properties: dict[str, Any]) -> str:
    for prop in properties.values():
        if prop.get("type") == "title":
            title = plain_text(prop.get("title", [])).strip()
            if title:
                return title
    return "Untitled"


def title_from_rich_text(rich_text: list[dict[str, Any]]) -> str:
    return plain_text(rich_text).strip() or "Untitled data source"


def parent_ref(parent: dict[str, Any] | None) -> tuple[str, str | None]:
    if not parent:
        return ("workspace", None)
    parent_type = parent.get("type")
    if parent_type == "workspace":
        return ("workspace", None)
    if parent_type == "page_id":
        return ("page", compact_id(parent.get("page_id")))
    if parent_type == "database_id":
        return ("database", compact_id(parent.get("database_id")))
    if parent_type == "data_source_id":
        return ("data_source", compact_id(parent.get("data_source_id")))
    if parent_type == "block_id":
        return ("block", compact_id(parent.get("block_id")))
    return (parent_type or "unknown", compact_id(parent.get(parent_type or "")))


def resolve_block_parent(
    client: NotionClient,
    block_id: str,
    block_parent_cache: dict[str, tuple[str, str | None]],
) -> tuple[str, str | None]:
    current = compact_id(block_id)
    seen: set[str] = set()
    while current:
        if current in block_parent_cache:
            parent_type, parent_id = block_parent_cache[current]
        else:
            block = client.get_block(current)
            parent_type, parent_id = parent_ref(block.get("parent"))
            block_parent_cache[current] = (parent_type, parent_id)

        if parent_type != "block":
            return parent_type, parent_id
        if parent_id in seen:
            return "unresolved", parent_id
        seen.add(parent_id or "")
        current = parent_id
    return "workspace", None


def mermaid_label(text: str, max_len: int = 90) -> str:
    clean = " ".join(text.replace('"', "'").split())
    clean = clean.replace("&", "and")
    return clean if len(clean) <= max_len else clean[: max_len - 1] + "..."


def render_tree_markdown(
    workspace_name: str,
    nodes: dict[str, dict[str, Any]],
    children: dict[str, list[str]],
    max_children: int,
    max_roots: int,
) -> str:
    text_lines = ["## Full DFS Tree", ""]

    def render_text_node(node_id: str, depth: int = 0, seen: set[str] | None = None) -> None:
        if seen is None:
            seen = set()
        if node_id in seen:
            return
        seen.add(node_id)
        node = nodes.get(node_id)
        if not node:
            return
        prefix = "  " * depth + "- "
        kind = "DB" if node["kind"] == "data_source" else "PAGE"
        url = f" - {node['url']}" if node.get("url") else ""
        text_lines.append(f"{prefix}[{kind}] {node['title']} (`{node_id}`){url}")
        child_ids = sorted(
            children.get(node_id, []),
            key=lambda child_id: (nodes.get(child_id, {}).get("kind", ""), nodes.get(child_id, {}).get("title", "")),
        )
        for child_id in child_ids:
            render_text_node(child_id, depth + 1, seen)

    for child_id in sorted(
        children.get("workspace", []),
        key=lambda item: (nodes.get(item, {}).get("kind", ""), nodes.get(item, {}).get("title", "")),
    ):
        render_text_node(child_id)

    if children.get("unresolved"):
        text_lines.extend(["", "- [UNRESOLVED] Parent is not accessible or is a block id"])
        for child_id in sorted(children["unresolved"], key=lambda item: nodes.get(item, {}).get("title", "")):
            render_text_node(child_id, 1)

    lines = [
        "# Notion Workspace DFS Tree",
        "",
        f"Workspace: `{workspace_name}`",
        "",
        "This tree is built from accessible Notion pages and data sources. It follows stored parent relationships, so it is meant for choosing a graph DB ingestion root.",
        "",
        "```mermaid",
        "flowchart TD",
        f'  workspace["{mermaid_label(workspace_name)}"]',
    ]
    emitted: set[str] = set()
    counter = 0
    aliases = {"workspace": "workspace"}

    def alias(node_id: str) -> str:
        nonlocal counter
        if node_id not in aliases:
            counter += 1
            aliases[node_id] = f"n{counter:05d}"
        return aliases[node_id]

    def emit_node(node_id: str, depth: int = 0) -> None:
        if node_id in emitted:
            return
        emitted.add(node_id)
        node = nodes.get(node_id)
        if not node:
            return
        node_alias = alias(node_id)
        icon = "DB: " if node["kind"] == "data_source" else ""
        lines.append(f'  {node_alias}["{icon}{mermaid_label(node["title"])}"]')

        child_ids = sorted(
            children.get(node_id, []),
            key=lambda child_id: (nodes.get(child_id, {}).get("kind", ""), nodes.get(child_id, {}).get("title", "")),
        )
        if max_children > 0 and len(child_ids) > max_children:
            shown = child_ids[:max_children]
            omitted = len(child_ids) - max_children
        else:
            shown = child_ids
            omitted = 0

        for child_id in shown:
            child_alias = alias(child_id)
            emit_node(child_id, depth + 1)
            lines.append(f"  {node_alias} --> {child_alias}")
        if omitted:
            omitted_id = f"{node_id}:omitted"
            omitted_alias = alias(omitted_id)
            lines.append(f'  {omitted_alias}["... {omitted} more"]')
            lines.append(f"  {node_alias} --> {omitted_alias}")

    top_children = sorted(
        children.get("workspace", []),
        key=lambda child_id: (nodes.get(child_id, {}).get("kind", ""), nodes.get(child_id, {}).get("title", "")),
    )
    if max_roots > 0 and len(top_children) > max_roots:
        shown_top_children = top_children[:max_roots]
        omitted_top_children = len(top_children) - max_roots
    else:
        shown_top_children = top_children
        omitted_top_children = 0

    for child_id in shown_top_children:
        emit_node(child_id)
        lines.append(f"  workspace --> {alias(child_id)}")
    if omitted_top_children:
        omitted_alias = alias("workspace:omitted")
        lines.append(f'  {omitted_alias}["... {omitted_top_children} more top-level nodes"]')
        lines.append(f"  workspace --> {omitted_alias}")

    if children.get("unresolved"):
        lines.append('  unresolved_root["Unresolved parents"]')
        lines.append("  workspace --> unresolved_root")
        unresolved_children = sorted(children["unresolved"], key=lambda item: nodes.get(item, {}).get("title", ""))
        shown_unresolved = unresolved_children[:max_roots] if max_roots > 0 else unresolved_children
        for child_id in shown_unresolved:
            emit_node(child_id)
            lines.append(f"  unresolved_root --> {alias(child_id)}")
        if max_roots > 0 and len(unresolved_children) > max_roots:
            omitted_alias = alias("unresolved:omitted")
            lines.append(f'  {omitted_alias}["... {len(unresolved_children) - max_roots} more unresolved nodes"]')
            lines.append(f"  unresolved_root --> {omitted_alias}")

    lines.extend(
        [
            "```",
            "",
            "## Summary",
            "",
            f"- Pages: `{sum(1 for node in nodes.values() if node['kind'] == 'page')}`",
            f"- Data sources: `{sum(1 for node in nodes.values() if node['kind'] == 'data_source')}`",
            f"- Top-level children: `{len(top_children)}`",
            f"- Max children rendered per node: `{'unlimited' if max_children <= 0 else max_children}`",
            f"- Max top-level nodes rendered in Mermaid: `{'unlimited' if max_roots <= 0 else max_roots}`",
            "",
            "A data source is prefixed with `DB:` in the Mermaid diagram.",
            "",
            *text_lines,
        ]
    )
    return "\n".join(lines) + "\n"


def export_workspace_tree(args: argparse.Namespace) -> dict[str, Any]:
    load_dotenv(Path(args.env_file))
    token = os.environ.get("NOTION_TOKEN")
    if not token:
        raise RuntimeError("NOTION_TOKEN is required. Put it in the environment or .env.")

    client = NotionClient(token, delay=args.delay, retries=args.retries)
    bot = client.self()
    workspace_name = bot.get("bot", {}).get("workspace_name") or "Notion workspace"

    pages = client.search("page", args.max_pages, args.progress)
    data_sources = client.search("data_source", args.max_data_sources, args.progress)

    nodes: dict[str, dict[str, Any]] = {}
    raw_parent_refs: dict[str, tuple[str, str | None]] = {}

    for page in pages:
        page_id = compact_id(page["id"])
        nodes[page_id] = {
            "id": page_id,
            "kind": "page",
            "title": title_from_properties(page.get("properties", {})),
            "url": page.get("url"),
            "last_edited_time": page.get("last_edited_time"),
            "parent": page.get("parent"),
        }
        raw_parent_refs[page_id] = parent_ref(page.get("parent"))

    for data_source in data_sources:
        data_source_id = compact_id(data_source["id"])
        nodes[data_source_id] = {
            "id": data_source_id,
            "kind": "data_source",
            "title": title_from_rich_text(data_source.get("title", [])),
            "url": data_source.get("url"),
            "last_edited_time": data_source.get("last_edited_time"),
            "parent": data_source.get("parent"),
            "database_parent": data_source.get("database_parent"),
        }
        raw_parent_refs[data_source_id] = parent_ref(data_source.get("database_parent") or data_source.get("parent"))

    block_parent_cache: dict[str, tuple[str, str | None]] = {}
    children: dict[str, list[str]] = defaultdict(list)
    normalized_parent_refs: dict[str, tuple[str, str | None]] = {}

    for node_id in sorted(nodes):
        parent_type, parent_id = raw_parent_refs[node_id]
        if args.resolve_block_parents and parent_type == "block" and parent_id:
            parent_type, parent_id = resolve_block_parent(client, parent_id, block_parent_cache)
        parent_key = parent_id if parent_type in {"page", "data_source", "database"} and parent_id in nodes else "workspace"
        if parent_type not in {"workspace", "page", "data_source", "database"}:
            parent_key = "unresolved"
        normalized_parent_refs[node_id] = (parent_type, parent_id)
        children[parent_key].append(node_id)

    return {
        "workspace": {
            "name": workspace_name,
            "id": bot.get("bot", {}).get("workspace_id"),
        },
        "nodes": list(nodes.values()),
        "parents": {node_id: {"type": ptype, "id": pid} for node_id, (ptype, pid) in normalized_parent_refs.items()},
        "children": dict(children),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Export an accessible Notion workspace page/data-source tree.")
    parser.add_argument("--input-json", type=Path, help="Regenerate Markdown from an existing workspace tree JSON.")
    parser.add_argument("--output-md", type=Path, default=Path("TREE.md"))
    parser.add_argument("--output-json", type=Path, default=Path("exports/workspace_tree.json"))
    parser.add_argument("--env-file", default=".env")
    parser.add_argument("--delay", type=float, default=0.34)
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument("--max-pages", type=int, default=None)
    parser.add_argument("--max-data-sources", type=int, default=None)
    parser.add_argument("--max-children", type=int, default=80)
    parser.add_argument("--max-roots", type=int, default=120)
    parser.add_argument("--progress", action="store_true")
    parser.add_argument(
        "--resolve-block-parents",
        action="store_true",
        help="Resolve page parents that Notion reports as block_id. Accurate but much slower for large workspaces.",
    )
    args = parser.parse_args()

    if args.input_json:
        tree = json.loads(args.input_json.read_text())
    else:
        tree = export_workspace_tree(args)
    nodes = {node["id"]: node for node in tree["nodes"]}
    markdown = render_tree_markdown(
        tree["workspace"]["name"],
        nodes,
        defaultdict(list, tree["children"]),
        args.max_children,
        args.max_roots,
    )

    if not args.input_json:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(json.dumps(tree, ensure_ascii=False, indent=2))
    args.output_md.write_text(markdown)
    print(
        f"Wrote {len(tree['nodes'])} nodes to {args.output_md} and {args.output_json}"
    )


if __name__ == "__main__":
    main()
