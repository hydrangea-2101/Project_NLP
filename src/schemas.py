"""Pydantic contracts và AgentState cho dự án ĐT-08 (Hybrid Graph-RAG Toán THCS).

Tuân thủ:
- Hiến pháp Khởi tạo Dữ liệu Điều khoản I & II (GDPT 2018, mã skill_id dạng snake_case
  phân cấp `<lĩnh_vực>.<chủ_đề_nhỏ>`, công thức LaTeX `$...$`, quan hệ `PREREQUISITE_OF`).
- Đặc tả Tool `curriculum_rag_retriever` trong docs/Task.pdf.
"""

from __future__ import annotations

import re
from typing import Any, Literal, TypedDict

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

SKILL_ID_REGEX = re.compile(r"^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$")
CHUNK_ID_REGEX = re.compile(r"^[a-z0-9_]+$")

DomainType = Literal["number", "algebra", "geometry", "functions"]
CardType = Literal["definition", "theorem", "identity", "formula", "worked_example"]
RetrieverMode = Literal["remediate_step", "attempt_switch", "concept_lookup"]
TutorAction = Literal["remediate_step", "attempt_switch", "concept_lookup", "confirm_mastery"]


def _has_balanced_latex_dollars(text: str) -> bool:
    """Kiểm tra cặp dấu `$` (inline math) cân bằng, bỏ qua `\\$` đã escape."""
    cleaned = text.replace(r"\$", "")
    # Tạm thay $$ thành token riêng để kiểm tra cả display math và inline math
    if cleaned.count("$$") % 2 != 0:
        return False
    without_display = cleaned.replace("$$", "")
    return without_display.count("$") % 2 == 0


# ---------------------------------------------------------------------------
# 1. Schema cho Thẻ Tri thức Nguyên tử (data/knowledge_cards.json)
# ---------------------------------------------------------------------------


class KnowledgeCard(BaseModel):
    """Một Thẻ Tri thức Nguyên tử trong kho tri thức Toán THCS (GDPT 2018)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    chunk_id: str = Field(
        ...,
        min_length=3,
        description="Định danh duy nhất của thẻ tri thức (VD: kc_algebra_quadratic_formula_01).",
    )
    skill_id: str = Field(
        ...,
        description="Mã kỹ năng chuẩn snake_case phân cấp `<lĩnh_vực>.<chủ_đề_nhỏ>`.",
    )
    title: str = Field(
        ...,
        min_length=3,
        description="Tiêu đề ngắn gọn bằng tiếng Việt của thẻ tri thức.",
    )
    grade: int = Field(
        ...,
        ge=6,
        le=9,
        description="Khối lớp theo chương trình GDPT 2018 (6, 7, 8 hoặc 9).",
    )
    domain: DomainType = Field(
        ...,
        description="Lĩnh vực kiến thức: number, algebra, geometry hoặc functions.",
    )
    card_type: CardType = Field(
        ...,
        description="Loại thẻ: definition, theorem, identity, formula hoặc worked_example.",
    )
    content: str = Field(
        ...,
        min_length=20,
        description="Nội dung chi tiết bằng tiếng Việt, công thức toán chuẩn LaTeX `$...$`.",
    )
    summary: str = Field(
        ...,
        min_length=10,
        description="Tóm tắt súc tích 1–2 câu phục vụ trường `summary` của PrerequisiteConcept.",
    )
    curriculum_ref: str = Field(
        ...,
        min_length=5,
        description="Tham chiếu chương/bài SGK Toán THCS (GDPT 2018).",
    )
    prerequisites: list[str] = Field(
        default_factory=list,
        description="Danh sách mã `skill_id` tiên quyết trực tiếp (`prereq PREREQUISITE_OF self`).",
    )
    keywords: list[str] = Field(
        default_factory=list,
        description="Từ khóa/thuật ngữ tiếng Việt hỗ trợ tìm kiếm BM25.",
    )

    @field_validator("chunk_id")
    @classmethod
    def validate_chunk_id(cls, value: str) -> str:
        if not CHUNK_ID_REGEX.match(value):
            raise ValueError(
                f"chunk_id '{value}' chỉ được chứa chữ thường, số và dấu gạch dưới."
            )
        return value

    @field_validator("skill_id")
    @classmethod
    def validate_skill_id(cls, value: str) -> str:
        if not SKILL_ID_REGEX.match(value):
            raise ValueError(
                f"skill_id '{value}' phải theo chuẩn `<lĩnh_vực>.<chủ_đề_nhỏ>` dạng snake_case."
            )
        return value

    @field_validator("prerequisites")
    @classmethod
    def validate_prerequisites(cls, values: list[str]) -> list[str]:
        seen: set[str] = set()
        normalized: list[str] = []
        for prereq in values:
            item = prereq.strip()
            if not SKILL_ID_REGEX.match(item):
                raise ValueError(
                    f"Mã tiên quyết '{item}' không đúng chuẩn `<lĩnh_vực>.<chủ_đề_nhỏ>`."
                )
            if item not in seen:
                seen.add(item)
                normalized.append(item)
        return normalized

    @field_validator("content", "summary")
    @classmethod
    def validate_latex_delimiters(cls, value: str) -> str:
        if not _has_balanced_latex_dollars(value):
            raise ValueError("Công thức LaTeX có dấu `$` không cân bằng.")
        return value

    @model_validator(mode="after")
    def validate_no_self_prerequisite(self) -> KnowledgeCard:
        if self.skill_id in self.prerequisites:
            raise ValueError(
                f"Thẻ '{self.chunk_id}' không được tự khai báo chính '{self.skill_id}' là tiên quyết."
            )
        return self


class KnowledgeCardDataset(BaseModel):
    """Cấu trúc tệp gốc `data/knowledge_cards.json`."""

    version: str = Field(default="1.0.0")
    curriculum: str = Field(
        default="Chương trình Giáo dục Phổ thông 2018 — Toán THCS (Lớp 6–9)"
    )
    generated_by: str = Field(default="gemini-3.5-flash-lite")
    cards: list[KnowledgeCard] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# 2. Input / Output Contract cho Tool `curriculum_rag_retriever` (Task.pdf)
# ---------------------------------------------------------------------------


class CurriculumRAGInput(BaseModel):
    """Input Contract bắt buộc của Tool `curriculum_rag_retriever`."""

    model_config = ConfigDict(str_strip_whitespace=True)

    query: str = Field(..., min_length=1, description="Câu truy vấn hoặc lỗi của học sinh.")
    skill_id: str = Field(
        ...,
        min_length=1,
        description="Mã kỹ năng hiện tại của bài toán (VD: algebra.quadratic_formula).",
    )
    mode: RetrieverMode = Field(
        ...,
        description="Chế độ truy xuất gắn với nhánh LangGraph: remediate_step, attempt_switch, concept_lookup.",
    )
    include_prerequisites: bool = Field(
        default=True,
        description="Có mở rộng truy xuất kiến thức tiên quyết 1–2 bước từ KG hay không.",
    )


class RetrievedChunk(BaseModel):
    """Một đoạn tri thức được truy xuất trong `CurriculumRAGOutput`."""

    chunk_id: str
    title: str
    content: str
    curriculum_ref: str
    relevance_score: float = Field(..., ge=0.0)


class PrerequisiteConcept(BaseModel):
    """Một khái niệm tiên quyết được suy diễn từ đồ thị `vn_math_kg.graphml`."""

    skill_id: str
    title: str
    summary: str


class CurriculumRAGOutput(BaseModel):
    """Output Contract bắt buộc của Tool `curriculum_rag_retriever`."""

    retrieved_chunks: list[RetrievedChunk] = Field(default_factory=list)
    prerequisite_concepts: list[PrerequisiteConcept] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# 3. AgentState cho LangGraph Tutor Orchestrator (src/turn_graph.py)
# ---------------------------------------------------------------------------


class AgentState(TypedDict, total=False):
    """Trạng thái luồng hội thoại của Tutor Orchestrator trong `turn_graph.py`."""

    student_query: str
    current_skill_id: str
    student_error_type: str
    attempt_count: int
    tutor_action: TutorAction
    include_prerequisites: bool
    rag_input: dict[str, Any] | None
    rag_output: dict[str, Any] | None
    tutor_response: str
    trace: list[str]
