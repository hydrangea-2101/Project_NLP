"""Xây dựng, kiểm chứng và truy vấn Đồ thị Kiến thức Tiên quyết `data/vn_math_kg.graphml`.

Đồ thị là một DAG (Directed Acyclic Graph) biểu diễn quan hệ tiên quyết sư phạm
trong Chương trình Toán THCS (GDPT 2018):
- Mỗi nút là một `skill_id` (kèm thuộc tính `title`, `grade`, `domain`, `summary`,
  `curriculum_ref`, `chunk_ids`).
- Mỗi cạnh có hướng `(u -> v)` với `relation="PREREQUISITE_OF"` biểu thị
  kỹ năng `u` là kiến thức tiên quyết trực tiếp của kỹ năng `v` (`grade(u) <= grade(v)`).
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import deque
from pathlib import Path

import networkx as nx

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.schemas import KnowledgeCardDataset, PrerequisiteConcept  # noqa: E402

DEFAULT_CARDS_PATH = PROJECT_ROOT / "data" / "knowledge_cards.json"
DEFAULT_KG_PATH = PROJECT_ROOT / "data" / "vn_math_kg.graphml"


def load_knowledge_cards(cards_path: Path = DEFAULT_CARDS_PATH) -> KnowledgeCardDataset:
    """Đọc và xác thực `data/knowledge_cards.json` bằng Pydantic."""
    raw = json.loads(cards_path.read_text(encoding="utf-8"))
    return KnowledgeCardDataset.model_validate(raw)


def build_prerequisite_kg(dataset: KnowledgeCardDataset) -> nx.DiGraph:
    """Xây dựng NetworkX DiGraph (DAG) từ `KnowledgeCardDataset`."""
    graph = nx.DiGraph()

    # Gom nhóm thẻ theo skill_id; ưu tiên thẻ lý thuyết (khác worked_example) làm đại diện nút
    cards_by_skill: dict[str, list] = {}
    for card in dataset.cards:
        cards_by_skill.setdefault(card.skill_id, []).append(card)

    for skill_id, cards in sorted(cards_by_skill.items()):
        primary = next((c for c in cards if c.card_type != "worked_example"), cards[0])
        chunk_ids = ",".join(c.chunk_id for c in cards)
        graph.add_node(
            skill_id,
            skill_id=skill_id,
            title=primary.title,
            grade=int(primary.grade),
            domain=primary.domain,
            summary=primary.summary,
            curriculum_ref=primary.curriculum_ref,
            chunk_ids=chunk_ids,
            num_cards=len(cards),
        )

    # Thêm cạnh có hướng PREREQUISITE_OF (u -> v: u là tiên quyết của v)
    for skill_id, cards in sorted(cards_by_skill.items()):
        prereqs: set[str] = set()
        for c in cards:
            prereqs.update(c.prerequisites)
        for prereq in sorted(prereqs):
            if prereq not in graph:
                raise ValueError(
                    f"Kỹ năng '{skill_id}' tham chiếu tiên quyết không tồn tại trong KG: '{prereq}'."
                )
            graph.add_edge(prereq, skill_id, relation="PREREQUISITE_OF")

    validate_kg(graph)
    return graph


def validate_kg(graph: nx.DiGraph) -> dict[str, object]:
    """Kiểm chứng tính hợp lệ DAG và logic sư phạm của đồ thị tiên quyết."""
    if graph.number_of_nodes() == 0:
        raise ValueError("Đồ thị kiến thức rỗng.")

    if not nx.is_directed_acyclic_graph(graph):
        cycles = list(nx.simple_cycles(graph))
        raise ValueError(f"Đồ thị chứa chu trình (vi phạm DAG): {cycles[:3]}")

    # Kiểm tra không có self-loop và đúng thứ tự khối lớp
    for u, v, data in graph.edges(data=True):
        if u == v:
            raise ValueError(f"Phát hiện tự khuyên (self-loop) tại '{u}'.")
        if data.get("relation") != "PREREQUISITE_OF":
            raise ValueError(f"Cạnh ({u} -> {v}) thiếu nhãn relation='PREREQUISITE_OF'.")
        grade_u = int(graph.nodes[u]["grade"])
        grade_v = int(graph.nodes[v]["grade"])
        if grade_u > grade_v:
            raise ValueError(
                f"Vi phạm thứ tự sư phạm: '{u}' (Lớp {grade_u}) -> '{v}' (Lớp {grade_v})."
            )

    # Kiểm tra không có nút Lớp 8–9 bị cô lập (thiếu tiên quyết)
    isolated_upper = [
        n
        for n, d in graph.nodes(data=True)
        if int(d["grade"]) in (8, 9) and graph.in_degree(n) == 0
    ]
    if isolated_upper:
        raise ValueError(
            f"Các kỹ năng Lớp 8–9 không có kiến thức tiên quyết (cô lập): {isolated_upper}"
        )

    longest_path = nx.dag_longest_path(graph)
    grades_count: dict[int, int] = {}
    for _, d in graph.nodes(data=True):
        g = int(d["grade"])
        grades_count[g] = grades_count.get(g, 0) + 1

    return {
        "num_nodes": graph.number_of_nodes(),
        "num_edges": graph.number_of_edges(),
        "is_dag": True,
        "density": round(nx.density(graph), 4),
        "longest_path_len": len(longest_path),
        "longest_path_sample": longest_path,
        "nodes_by_grade": dict(sorted(grades_count.items())),
        "root_skills": sorted(n for n in graph.nodes if graph.in_degree(n) == 0),
        "terminal_skills": sorted(n for n in graph.nodes if graph.out_degree(n) == 0),
    }


def save_kg(graph: nx.DiGraph, output_path: Path = DEFAULT_KG_PATH) -> Path:
    """Lưu đồ thị NetworkX ra định dạng chuẩn GraphML."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    nx.write_graphml(graph, output_path, encoding="utf-8")
    return output_path


def load_kg(kg_path: Path = DEFAULT_KG_PATH) -> nx.DiGraph:
    """Đọc đồ thị từ tệp GraphML và ép kiểu thuộc tính `grade` về `int`."""
    graph = nx.read_graphml(kg_path)
    for _, data in graph.nodes(data=True):
        if "grade" in data:
            data["grade"] = int(data["grade"])
        if "num_cards" in data:
            data["num_cards"] = int(data["num_cards"])
    return graph


def get_prerequisites_within_hops(
    graph: nx.DiGraph,
    skill_id: str,
    max_hops: int = 2,
) -> list[PrerequisiteConcept]:
    """Duyệt ngược BFS tìm các kiến thức tiên quyết trong phạm vi `max_hops` bước (1–2 bước).

    Trả về danh sách `PrerequisiteConcept` sắp xếp theo khoảng cách bước (1 bước trước,
    rồi 2 bước) và ưu tiên khối lớp gần nhất trước, không trùng lặp và không gồm chính `skill_id`.
    """
    if skill_id not in graph or max_hops <= 0:
        return []

    visited: dict[str, int] = {skill_id: 0}
    queue: deque[tuple[str, int]] = deque([(skill_id, 0)])
    discovered: list[tuple[int, int, str]] = []

    while queue:
        current, dist = queue.popleft()
        if dist >= max_hops:
            continue
        for prereq in sorted(graph.predecessors(current)):
            if prereq not in visited:
                next_dist = dist + 1
                visited[prereq] = next_dist
                grade = int(graph.nodes[prereq].get("grade", 0))
                discovered.append((next_dist, -grade, prereq))
                queue.append((prereq, next_dist))

    discovered.sort()
    results: list[PrerequisiteConcept] = []
    for _, _, pid in discovered:
        node = graph.nodes[pid]
        results.append(
            PrerequisiteConcept(
                skill_id=pid,
                title=str(node.get("title", pid)),
                summary=str(node.get("summary", "")),
            )
        )
    return results


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Xây dựng và kiểm chứng Đồ thị Kiến thức Tiên quyết vn_math_kg.graphml."
    )
    parser.add_argument(
        "--cards",
        type=Path,
        default=DEFAULT_CARDS_PATH,
        help="Đường dẫn tới data/knowledge_cards.json.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_KG_PATH,
        help="Đường dẫn xuất data/vn_math_kg.graphml.",
    )
    args = parser.parse_args()

    dataset = load_knowledge_cards(args.cards)
    graph = build_prerequisite_kg(dataset)
    stats = validate_kg(graph)
    save_kg(graph, args.output)

    print(f"[THÀNH CÔNG] Đã xây dựng và lưu đồ thị DAG: {args.output}")
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
