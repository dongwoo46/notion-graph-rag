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


class NotionExport(BaseModel):
    pages: list[NotionPage] = Field(default_factory=list)

