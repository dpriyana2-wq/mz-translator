from typing import Literal
from pydantic import BaseModel, Field

class TextBlock(BaseModel):
    type: Literal["paragraph", "heading", "note", "stamp", "signature", "image_label"]
    text: str = ""
    alignment: Literal["left", "center", "right", "justify"] = "left"
    bold: bool = False
    italic: bool = False
    font_size_pt: float | None = None

class TableCell(BaseModel):
    text: str = ""
    row_span: int = 1
    col_span: int = 1
    bold: bool = False
    alignment: Literal["left", "center", "right"] = "left"

class TableBlock(BaseModel):
    type: Literal["table"] = "table"
    rows: list[list[TableCell]] = Field(default_factory=list)
    has_borders: bool = True

class PageTranslation(BaseModel):
    page_number: int
    source_language: Literal["Chinese", "English", "Mixed", "Unknown"]
    orientation: Literal["portrait", "landscape"]
    page_width_pt: float
    page_height_pt: float
    blocks: list[TextBlock | TableBlock]
    unreadable_count: int = 0
    warnings: list[str] = Field(default_factory=list)
    completeness_score: int = Field(ge=0, le=100, default=100)

class JobSummary(BaseModel):
    id: str
    filename: str
    status: str
    total_pages: int
    completed_pages: int
    failed_pages: int
    created_at: str
    error: str | None = None
