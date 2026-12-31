"""Unit-test kiểm chứng toàn bộ Pydantic Contracts trong src/schemas.py."""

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


def test_knowledge_card_rejects_invalid_skill_id():
    with pytest.raises(ValidationError):
        KnowledgeCard(**_sample_card(skill_id="Algebra.QuadraticFormula"))
    with pytest.raises(ValidationError):
        KnowledgeCard(**_sample_card(skill_id="quadratic_formula"))


def test_knowledge_card_rejects_self_prerequisite():
    with pytest.raises(ValidationError):
        KnowledgeCard(**_sample_card(prerequisites=["algebra.quadratic_formula"]))


def test_knowledge_card_rejects_unbalanced_latex():
    with pytest.raises(ValidationError):
        KnowledgeCard(
            **_sample_card(content="Công thức bị thiếu dấu đóng LaTeX $ax^2 + bx + c = 0.")
        )


def test_knowledge_card_rejects_out_of_range_grade():
    with pytest.raises(ValidationError):
        KnowledgeCard(**_sample_card(grade=10))


def test_knowledge_card_dataset():
    ds = KnowledgeCardDataset(cards=[KnowledgeCard(**_sample_card())])
    assert len(ds.cards) == 1
    assert "2018" in ds.curriculum


def test_curriculum_rag_contracts():
    inp = CurriculumRAGInput(
        query="Em quên cách tính Delta khi giải phương trình bậc hai",
        skill_id="algebra.quadratic_formula",
        mode="remediate_step",
    )
    assert inp.include_prerequisites is True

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


def test_curriculum_rag_input_rejects_invalid_mode():
    with pytest.raises(ValidationError):
        CurriculumRAGInput(
            query="Hỏi công thức",
            skill_id="algebra.quadratic_formula",
            mode="invalid_mode",  # type: ignore[arg-type]
        )


def test_agent_state_dict_shape():
    state: AgentState = {
        "student_query": "Sao em rút gọn phân thức này lại sai dấu?",
        "current_skill_id": "algebra.rational_expressions",
        "attempt_count": 2,
        "tutor_action": "remediate_step",
        "include_prerequisites": True,
        "trace": ["router->remediate_step"],
    }
    assert state["tutor_action"] == "remediate_step"
