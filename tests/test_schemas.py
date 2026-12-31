"""Unit-test kiểm chứng toàn bộ Pydantic Contracts trong src/schemas.py."""

import math
import operator
from typing import get_args, get_type_hints

import pytest
from pydantic import ValidationError

from src.schemas import (
    AgentState,
    CurriculumRAGInput,
    CurriculumRAGOutput,
    KnowledgeCard,
    KnowledgeCardDataset,
    PrerequisiteConcept,
    RetrievedChunk,
    _has_balanced_latex_dollars,
)


def _sample_card(**overrides) -> dict:
    base = {
        "chunk_id": "kc_algebra_quadratic_formula_01",
        "skill_id": "algebra.quadratic_formula",
        "title": "Công thức nghiệm của phương trình bậc hai một ẩn",
        "grade": 9,
        "domain": "algebra",
        "card_type": "formula",
        "content": (
            "Cho phương trình bậc hai $ax^2 + bx + c = 0$ ($a \\neq 0$). "
            "Tính biệt thức $\\Delta = b^2 - 4ac$. Nếu $\\Delta > 0$, phương trình có hai nghiệm phân biệt "
            "$x_{1,2} = \\frac{-b \\pm \\sqrt{\\Delta}}{2a}$."
        ),
        "summary": "Tính $\\Delta = b^2 - 4ac$ để biện luận và tìm nghiệm của phương trình bậc hai $ax^2+bx+c=0$.",
        "curriculum_ref": "Toán 9 - Tập 2 - Chương VI: Phương trình bậc hai một ẩn (GDPT 2018)",
        "prerequisites": ["algebra.square_root_transform", "algebra.factoring_polynomials"],
        "keywords": ["phương trình bậc hai", "biệt thức delta", "công thức nghiệm"],
    }
    base.update(overrides)
    return base


def test_knowledge_card_valid():
    card = KnowledgeCard(**_sample_card())
    assert card.skill_id == "algebra.quadratic_formula"
    assert card.grade == 9
    assert len(card.prerequisites) == 2


def test_knowledge_card_deduplicates_prerequisites():
    card = KnowledgeCard(
        **_sample_card(
            prerequisites=["algebra.square_root_transform", "algebra.square_root_transform"]
        )
    )
    assert card.prerequisites == ["algebra.square_root_transform"]


def test_knowledge_card_rejects_invalid_identifiers():
    with pytest.raises(ValidationError):
        KnowledgeCard(**_sample_card(skill_id="Algebra.QuadraticFormula"))
    with pytest.raises(ValidationError):
        KnowledgeCard(**_sample_card(skill_id="quadratic_formula"))
    with pytest.raises(ValidationError):
        KnowledgeCard(**_sample_card(chunk_id="KC-Invalid!"))
    with pytest.raises(ValidationError):
        KnowledgeCard(**_sample_card(prerequisites=["BadPrereq"]))


def test_knowledge_card_rejects_domain_mismatch():
    with pytest.raises(ValidationError, match="không khớp với domain"):
        KnowledgeCard(**_sample_card(domain="geometry"))


def test_knowledge_card_rejects_self_prerequisite():
    with pytest.raises(ValidationError):
        KnowledgeCard(**_sample_card(prerequisites=["algebra.quadratic_formula"]))


def test_latex_dollar_scanner_edge_cases():
    assert _has_balanced_latex_dollars(r"Giá là \$100 và công thức $x^2 + 1 = 0$.")
    assert _has_balanced_latex_dollars(r"Dấu gạch chéo kép trước math \\$x + 1$ hợp lệ.")
    assert _has_balanced_latex_dollars("Display math $$\\Delta = b^2 - 4ac$$ hợp lệ.")
    assert not _has_balanced_latex_dollars("Thiếu dấu đóng $ax^2 + bx + c = 0.")
    assert not _has_balanced_latex_dollars("Ba dấu liên tiếp $$$x$$$ không hợp lệ.")
    assert not _has_balanced_latex_dollars("Lồng sai $$x$ + $y$$ không hợp lệ.")


def test_knowledge_card_rejects_unbalanced_latex_in_title_content_summary():
    with pytest.raises(ValidationError):
        KnowledgeCard(**_sample_card(content="Thiếu dấu đóng $ax^2 + bx + c = 0."))
    with pytest.raises(ValidationError):
        KnowledgeCard(**_sample_card(summary="Tóm tắt lỗi LaTeX $x + 1."))
    with pytest.raises(ValidationError):
        KnowledgeCard(**_sample_card(title="Tiêu đề lỗi $a+b"))


def test_knowledge_card_rejects_out_of_range_grade():
    with pytest.raises(ValidationError):
        KnowledgeCard(**_sample_card(grade=5))
    with pytest.raises(ValidationError):
        KnowledgeCard(**_sample_card(grade=10))


def test_knowledge_card_dataset_checks_duplicates_and_grade_consistency():
    c1 = KnowledgeCard(**_sample_card())
    ds = KnowledgeCardDataset(cards=[c1])
    assert len(ds.cards) == 1
    assert "2018" in ds.curriculum

    # Trùng chunk_id
    with pytest.raises(ValidationError, match="Trùng lặp chunk_id"):
        KnowledgeCardDataset(cards=[c1, KnowledgeCard(**_sample_card())])

    # Cùng skill_id nhưng khác grade
    c2 = KnowledgeCard(**_sample_card(chunk_id="kc_algebra_quadratic_formula_02", grade=8))
    with pytest.raises(ValidationError, match="không nhất quán"):
        KnowledgeCardDataset(cards=[c1, c2])


def test_curriculum_rag_contracts_and_forbid_extra():
    inp = CurriculumRAGInput(
        query="Em quên cách tính Delta khi giải phương trình bậc hai",
        skill_id="algebra.quadratic_formula",
        mode="remediate_step",
    )
    assert inp.include_prerequisites is True

    # Chặn tham số gõ sai tên (extra="forbid")
    with pytest.raises(ValidationError):
        CurriculumRAGInput(
            query="Hỏi công thức",
            skill_id="algebra.quadratic_formula",
            mode="concept_lookup",
            include_prereqs=False,  # type: ignore[call-arg]
        )

    # Chặn query toàn khoảng trắng
    with pytest.raises(ValidationError):
        CurriculumRAGInput(
            query="   ",
            skill_id="algebra.quadratic_formula",
            mode="concept_lookup",
        )

    out = CurriculumRAGOutput(
        retrieved_chunks=[
            RetrievedChunk(
                chunk_id="kc_algebra_quadratic_formula_01",
                title="Công thức nghiệm phương trình bậc hai",
                content="Biệt thức $\\Delta = b^2 - 4ac$.",
                curriculum_ref="Toán 9 - Tập 2",
                relevance_score=0.92,
            )
        ],
        prerequisite_concepts=[
            PrerequisiteConcept(
                skill_id="algebra.square_root_transform",
                title="Biến đổi đơn giản biểu thức chứa căn bậc hai",
                summary="Đưa thừa số ra ngoài dấu căn và rút gọn căn thức.",
            )
        ],
    )
    assert len(out.retrieved_chunks) == 1
    assert len(out.prerequisite_concepts) == 1


def test_retrieved_chunk_rejects_negative_nan_inf_and_empty_strings():
    base = dict(
        chunk_id="kc_test_01",
        title="Tiêu đề",
        content="Nội dung",
        curriculum_ref="Toán 9",
    )
    with pytest.raises(ValidationError):
        RetrievedChunk(**base, relevance_score=-0.1)
    with pytest.raises(ValidationError):
        RetrievedChunk(**base, relevance_score=math.nan)
    with pytest.raises(ValidationError):
        RetrievedChunk(**base, relevance_score=math.inf)
    with pytest.raises(ValidationError):
        RetrievedChunk(**{**base, "title": "   "}, relevance_score=0.5)


def test_curriculum_rag_input_rejects_invalid_mode():
    with pytest.raises(ValidationError):
        CurriculumRAGInput(
            query="Hỏi công thức",
            skill_id="algebra.quadratic_formula",
            mode="invalid_mode",  # type: ignore[arg-type]
        )


def test_agent_state_has_langgraph_trace_reducer():
    hints = get_type_hints(AgentState, include_extras=True)
    trace_args = get_args(hints["trace"])
    assert trace_args[0] == list[str]
    assert trace_args[1] is operator.add
