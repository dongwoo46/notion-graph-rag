from pydantic import BaseModel, Field


class NotionBlock(BaseModel):
    id: str
    type: str = "unknown"
    text: str = ""
    parent_page_id: str | None = None


class NotionPage(BaseModel):
    id: str
    title: str
    url: str | None = None
    last_edited_time: str | None = None
    blocks: list[NotionBlock] = Field(default_factory=list)
    links_to: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class NotionExportMeta(BaseModel):
    root_page_id: str | None = None
    exported_at: str | None = None


class NotionExport(BaseModel):
    meta: NotionExportMeta = Field(default_factory=NotionExportMeta)
    pages: list[NotionPage] = Field(default_factory=list)
