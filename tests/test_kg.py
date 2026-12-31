"""Unit-test kiểm chứng `data/knowledge_cards.json` và `data/vn_math_kg.graphml`."""

from pathlib import Path

import networkx as nx
import pytest

from src.kg_builder import (
    DEFAULT_CARDS_PATH,
    DEFAULT_KG_PATH,
    build_prerequisite_kg,
    get_prerequisites_within_hops,
    load_kg,
    load_knowledge_cards,
    validate_kg,
)


def test_knowledge_cards_file_exists_and_valid():
    assert DEFAULT_CARDS_PATH.exists(), "Chưa tìm thấy data/knowledge_cards.json"
    dataset = load_knowledge_cards(DEFAULT_CARDS_PATH)
    assert len(dataset.cards) >= 80
    chunk_ids = [c.chunk_id for c in dataset.cards]
    assert len(chunk_ids) == len(set(chunk_ids)), "Trùng lặp chunk_id"

    grades = {c.grade for c in dataset.cards}
    assert grades == {6, 7, 8, 9}, f"Thiếu khối lớp trong bộ thẻ: {grades}"


def test_kg_graphml_is_valid_dag():
    assert DEFAULT_KG_PATH.exists(), "Chưa tìm thấy data/vn_math_kg.graphml"
    graph = load_kg(DEFAULT_KG_PATH)
    stats = validate_kg(graph)

    assert stats["is_dag"] is True
    assert stats["num_nodes"] >= 50
    assert stats["num_edges"] >= 70
    assert nx.is_directed_acyclic_graph(graph)
    assert list(nx.selfloop_edges(graph)) == []


def test_kg_pedagogical_grade_ordering():
    graph = load_kg(DEFAULT_KG_PATH)
    for u, v, data in graph.edges(data=True):
        assert data["relation"] == "PREREQUISITE_OF"
        grade_u = int(graph.nodes[u]["grade"])
        grade_v = int(graph.nodes[v]["grade"])
        assert grade_u <= grade_v, (
            f"Vi phạm logic sư phạm: {u} (Lớp {grade_u}) -> {v} (Lớp {grade_v})"
        )


def test_kg_grade_9_traces_back_to_grade_6_7():
    """Mọi kỹ năng Lớp 9 đều truy vết được về ít nhất 1 nền tảng Lớp 6–7."""
    graph = load_kg(DEFAULT_KG_PATH)
    grade_9_skills = [n for n, d in graph.nodes(data=True) if int(d["grade"]) == 9]
    assert len(grade_9_skills) >= 15

    for skill in grade_9_skills:
        ancestors = nx.ancestors(graph, skill)
        ancestor_grades = {int(graph.nodes[a]["grade"]) for a in ancestors}
        assert ancestor_grades & {6, 7}, (
            f"Kỹ năng Lớp 9 '{skill}' không truy vết được về nền tảng Lớp 6–7."
        )


def test_kg_traversal_1_to_2_hops():
    graph = load_kg(DEFAULT_KG_PATH)
    prereqs_1 = get_prerequisites_within_hops(graph, "algebra.quadratic_formula", max_hops=1)
    prereqs_2 = get_prerequisites_within_hops(graph, "algebra.quadratic_formula", max_hops=2)

    ids_1 = [p.skill_id for p in prereqs_1]
    ids_2 = [p.skill_id for p in prereqs_2]

    assert "algebra.square_root_transform" in ids_1
    assert "algebra.factoring_polynomials" in ids_1
    assert len(ids_2) > len(ids_1)
    assert "algebra.quadratic_formula" not in ids_2
    assert len(ids_2) == len(set(ids_2))
    assert all(p.title and p.summary for p in prereqs_2)


def test_kg_traversal_unknown_skill_returns_empty():
    graph = load_kg(DEFAULT_KG_PATH)
    assert get_prerequisites_within_hops(graph, "unknown.nonexistent_skill", max_hops=2) == []


def test_validate_kg_detects_cycle():
    bad_graph = nx.DiGraph()
    bad_graph.add_node("algebra.a", grade=8)
    bad_graph.add_node("algebra.b", grade=8)
    bad_graph.add_edge("algebra.a", "algebra.b", relation="PREREQUISITE_OF")
    bad_graph.add_edge("algebra.b", "algebra.a", relation="PREREQUISITE_OF")

    with pytest.raises(ValueError, match="chu trình"):
        validate_kg(bad_graph)


def test_build_kg_matches_saved_graphml(tmp_path: Path):
    dataset = load_knowledge_cards(DEFAULT_CARDS_PATH)
    rebuilt = build_prerequisite_kg(dataset)
    saved = load_kg(DEFAULT_KG_PATH)
    assert set(rebuilt.nodes()) == set(saved.nodes())
    assert set(rebuilt.edges()) == set(saved.edges())
