"""Unit-test kiểm chứng `data/knowledge_cards.json` và `data/vn_math_kg.graphml`."""

from pathlib import Path

import networkx as nx
import pytest

from src.kg_builder import (
    DEFAULT_CARDS_PATH,
    DEFAULT_KG_PATH,
    build_prerequisite_kg,
    get_prerequisites_within_hops,
    get_skill_chunk_ids,
    load_kg,
    load_knowledge_cards,
    save_kg,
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


def test_kg_pedagogical_grade_ordering_and_grade6_order():
    graph = load_kg(DEFAULT_KG_PATH)
    for u, v, data in graph.edges(data=True):
        assert data["relation"] == "PREREQUISITE_OF"
        grade_u = int(graph.nodes[u]["grade"])
        grade_v = int(graph.nodes[v]["grade"])
        assert grade_u <= grade_v, (
            f"Vi phạm logic sư phạm: {u} (Lớp {grade_u}) -> {v} (Lớp {grade_v})"
        )

    # Kiểm tra các cạnh sư phạm đã hiệu chỉnh theo GDPT 2018
    assert graph.in_degree("number.power_rules") == 0
    assert graph.in_degree("number.divisibility_gcd_lcm") == 0
    assert graph.has_edge("number.divisibility_gcd_lcm", "number.fraction_operations")
    assert graph.has_edge("algebra.linear_inequality", "algebra.square_root_rules")
    assert graph.has_edge("geometry.triangle_inequality_lines", "geometry.inscribed_quadrilateral")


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


def test_kg_traversal_ordering_and_max_results():
    graph = load_kg(DEFAULT_KG_PATH)
    prereqs_1 = get_prerequisites_within_hops(graph, "algebra.quadratic_formula", max_hops=1)
    prereqs_2 = get_prerequisites_within_hops(graph, "algebra.quadratic_formula", max_hops=2)
    prereqs_capped = get_prerequisites_within_hops(
        graph, "  algebra.quadratic_formula  ", max_hops=2, max_results=4
    )

    ids_1 = [p.skill_id for p in prereqs_1]
    ids_2 = [p.skill_id for p in prereqs_2]

    assert "algebra.square_root_transform" in ids_1
    assert "algebra.factoring_polynomials" in ids_1
    # Toàn bộ 1-hop phải đứng trước 2-hop
    assert ids_2[: len(ids_1)] == ids_1
    assert len(ids_2) > len(ids_1)
    assert "algebra.quadratic_formula" not in ids_2
    assert len(ids_2) == len(set(ids_2))
    assert len(prereqs_capped) == 4
    assert [p.skill_id for p in prereqs_capped[: len(ids_1)]] == ids_1
    assert all(p.title and p.summary for p in prereqs_2)


def test_kg_traversal_edge_cases():
    graph = load_kg(DEFAULT_KG_PATH)
    assert get_prerequisites_within_hops(graph, "unknown.nonexistent_skill", max_hops=2) == []
    assert get_prerequisites_within_hops(graph, "algebra.quadratic_formula", max_hops=0) == []
    assert get_prerequisites_within_hops(graph, "algebra.quadratic_formula", max_hops=-1) == []
    assert get_prerequisites_within_hops(graph, "algebra.quadratic_formula", max_hops=2, max_results=0) == []
    # Nút gốc Lớp 6 không có tiên quyết
    assert get_prerequisites_within_hops(graph, "number.power_rules", max_hops=2) == []


def test_get_skill_chunk_ids():
    graph = load_kg(DEFAULT_KG_PATH)
    cids = get_skill_chunk_ids(graph, "algebra.quadratic_formula")
    assert len(cids) == 2
    assert "kc_algebra_quadratic_formula_01" in cids
    assert "kc_algebra_quadratic_formula_02" in cids
    assert get_skill_chunk_ids(graph, "unknown.skill") == []


def test_validate_kg_negative_cases():
    # Đồ thị rỗng
    with pytest.raises(ValueError, match="rỗng"):
        validate_kg(nx.DiGraph())

    # Chu trình
    cyc = nx.DiGraph()
    cyc.add_node("algebra.a", grade=8)
    cyc.add_node("algebra.b", grade=8)
    cyc.add_edge("algebra.a", "algebra.b", relation="PREREQUISITE_OF")
    cyc.add_edge("algebra.b", "algebra.a", relation="PREREQUISITE_OF")
    with pytest.raises(ValueError, match="chu trình"):
        validate_kg(cyc)

    # Vi phạm grade_u > grade_v
    inv = nx.DiGraph()
    inv.add_node("algebra.a", grade=9)
    inv.add_node("algebra.b", grade=8)
    inv.add_edge("algebra.a", "algebra.b", relation="PREREQUISITE_OF")
    with pytest.raises(ValueError, match="thứ tự sư phạm"):
        validate_kg(inv)

    # Thiếu relation PREREQUISITE_OF
    bad_rel = nx.DiGraph()
    bad_rel.add_node("number.a", grade=6)
    bad_rel.add_node("algebra.b", grade=8)
    bad_rel.add_edge("number.a", "algebra.b", relation="RELATED_TO")
    with pytest.raises(ValueError, match="PREREQUISITE_OF"):
        validate_kg(bad_rel)

    # Nút Lớp 8 cô lập
    iso = nx.DiGraph()
    iso.add_node("algebra.isolated", grade=8)
    with pytest.raises(ValueError, match="cô lập"):
        validate_kg(iso)

    # Nút nền tảng Lớp 7 ngõ cụt (out_degree == 0)
    dead_end = nx.DiGraph()
    dead_end.add_node("number.a", grade=6)
    dead_end.add_node("algebra.b", grade=8)
    dead_end.add_node("geometry.unused", grade=7)
    dead_end.add_edge("number.a", "algebra.b", relation="PREREQUISITE_OF")
    with pytest.raises(ValueError, match="ngõ cụt"):
        validate_kg(dead_end)


def test_save_and_load_kg_roundtrip_and_matches_saved(tmp_path: Path):
    dataset = load_knowledge_cards(DEFAULT_CARDS_PATH)
    rebuilt = build_prerequisite_kg(dataset)

    temp_graphml = tmp_path / "roundtrip.graphml"
    save_kg(rebuilt, temp_graphml)
    reloaded = load_kg(temp_graphml)

    assert set(rebuilt.nodes()) == set(reloaded.nodes())
    assert set(rebuilt.edges()) == set(reloaded.edges())
    for n in rebuilt.nodes():
        assert reloaded.nodes[n]["grade"] == rebuilt.nodes[n]["grade"]
        assert isinstance(reloaded.nodes[n]["grade"], int)
        assert reloaded.nodes[n]["chunk_ids"] == rebuilt.nodes[n]["chunk_ids"]
        assert reloaded.nodes[n]["title"] == rebuilt.nodes[n]["title"]

    saved = load_kg(DEFAULT_KG_PATH)
    assert set(rebuilt.nodes()) == set(saved.nodes())
    assert set(rebuilt.edges()) == set(saved.edges())
