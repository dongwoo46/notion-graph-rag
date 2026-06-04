from langchain_core.documents import Document


def format_context(
    question: str,
    docs: list[Document],
    graph_context: list[dict] | None = None,
) -> str:
    sections = [f"QUESTION:\n{question}", "CONTEXT:"]
    graph_by_chunk_id = {
        item["chunk_id"]: item for item in graph_context or [] if item.get("chunk_id")
    }
    for index, doc in enumerate(docs, start=1):
        chunk_id = doc.metadata.get("id")
        source = doc.metadata.get("page_id") or doc.metadata.get("source") or "unknown"
        graph = graph_by_chunk_id.get(chunk_id, {})
        page_title = graph.get("page_title") or "unknown"
        tags = ", ".join(graph.get("tags") or [])
        linked_pages = ", ".join(
            page["title"] or page["id"]
            for page in graph.get("linked_pages") or []
            if page.get("id") or page.get("title")
        )
        metadata_lines = [
            f"source={source}",
            f"page={page_title}",
        ]
        if tags:
            metadata_lines.append(f"tags={tags}")
        if linked_pages:
            metadata_lines.append(f"linked_pages={linked_pages}")
        page_blocks = [
            block
            for block in graph.get("page_blocks") or []
            if block and block != doc.page_content
        ][:40]
        page_context = ""
        if page_blocks:
            page_context = "\n\nRelated page blocks:\n" + "\n".join(
                f"- {block}" for block in page_blocks
            )
        sections.append(
            f"[{index}] {'; '.join(metadata_lines)}\n"
            f"{doc.page_content}"
            f"{page_context}"
        )
    sections.append(
        "INSTRUCTION:\n"
        "Answer using only the context above. Say what is missing if needed."
    )
    return "\n\n".join(sections)
