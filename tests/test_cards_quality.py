"""Unit-test hậu kiểm chất lượng dữ liệu Toán THCS trong data/knowledge_cards.json."""

import re

from scripts.generate_cards import (
    LATEX_INLINE_RE,
    LATEX_TEXT_CMD_RE,
    PLAIN_SQRT_RE,
    VIETNAMESE_DIACRITICS_RE,
    post_validate_dataset,
)
from src.kg_builder import DEFAULT_CARDS_PATH, load_knowledge_cards


def test_dataset_passes_strict_post_validation():
    dataset = load_knowledge_cards(DEFAULT_CARDS_PATH)
    stats = post_validate_dataset(dataset)
    assert stats["total_cards"] == 96
    assert stats["is_dag"] is True


def test_no_raw_vietnamese_diacritics_inside_latex_math():
    dataset = load_knowledge_cards(DEFAULT_CARDS_PATH)
    offenders = []
    for c in dataset.cards:
        for field_name, text in (("title", c.title), ("summary", c.summary), ("content", c.content)):
            for expr in LATEX_INLINE_RE.findall(text):
                without_text_cmd = LATEX_TEXT_CMD_RE.sub("", expr)
                if VIETNAMESE_DIACRITICS_RE.search(without_text_cmd):
                    offenders.append((c.chunk_id, field_name, expr))
    assert offenders == [], f"Tiếng Việt có dấu trần trong LaTeX math mode: {offenders}"


def test_no_english_keywords_or_plain_sqrt_outside_latex():
    dataset = load_knowledge_cards(DEFAULT_CARDS_PATH)
    for c in dataset.cards:
        lowered_kws = [kw.strip().lower() for kw in c.keywords]
        assert "worked example" not in lowered_kws, f"{c.chunk_id} còn từ khóa tiếng Anh"
        for text in (c.title, c.summary, c.content):
            outside = LATEX_INLINE_RE.sub("", text)
            assert not PLAIN_SQRT_RE.search(outside), f"{c.chunk_id} còn plain-text sqrt("
            assert "`" not in text, f"{c.chunk_id} còn dấu backtick thừa"


def test_known_audited_math_errors_are_fixed():
    dataset = load_knowledge_cards(DEFAULT_CARDS_PATH)
    by_id = {c.chunk_id: c for c in dataset.cards}

    assert "giữ nguyên mẫu thức" in by_id["kc_algebra_rational_operations_01"].content
    assert "giữ nguyên tử" not in by_id["kc_algebra_rational_operations_01"].content

    assert "bình phương thiếu" in by_id["kc_algebra_identities_cubes_01"].content
    assert "không phải là bình phương thiếu" not in by_id["kc_algebra_identities_cubes_01"].content

    assert "biểu thức liên hợp" in by_id["kc_algebra_square_root_transform_01"].content
    assert "liên lượng" not in by_id["kc_algebra_square_root_transform_01"].content

    assert "tỉ số lượng giác" not in by_id["kc_geometry_right_triangle_similarity_01"].content
    assert "cạnh huyền" in by_id["kc_geometry_right_triangle_similarity_01"].content

    assert "bên trong đường tròn" not in by_id["kc_geometry_central_inscribed_angles_02"].content
    assert r"\perp" in by_id["kc_geometry_circle_chords_symmetry_02"].content
    assert r"\sqrt{A^2}" in by_id["kc_algebra_square_root_rules_01"].title
    assert "gócchưa" not in by_id["kc_geometry_triangle_angle_sum_01"].content
    assert not re.search(r"song song hoặc cắt trục hoành", by_id["kc_functions_linear_graph_slope_01"].content)
