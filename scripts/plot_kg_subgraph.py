"""Vẽ hình minh họa một nhánh Đồ thị Kiến thức Tiên quyết (Lớp 6–7 -> Lớp 8 -> Lớp 9).

Xuất hình sắc nét (PDF + PNG) vào `deliverables/figures/` để nhúng vào
Báo cáo Tổng kết 6 chương và Slide bảo vệ ĐT-08.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import networkx as nx

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.kg_builder import DEFAULT_KG_PATH, load_kg  # noqa: E402

# Nhánh Đại số liền mạch (không nút Lớp 8-9 nào bị mất cạnh cha trên hình)
FEATURED_NODES: dict[str, tuple[str, tuple[float, float]]] = {
    # Lớp 6–7 (nền tảng tiên quyết)
    "number.integer_operations": ("Số nguyên &\nquy tắc dấu ngoặc", (0.0, 1.45)),
    "number.power_rules": ("Quy tắc\nlũy thừa", (0.0, -0.15)),
    "number.fraction_operations": ("Phép tính\nphân số", (2.0, 1.45)),
    "number.rational_numbers": ("Số hữu tỉ &\nlũy thừa hữu tỉ", (4.0, 0.75)),
    "number.real_numbers_sqrt_intro": ("Căn bậc hai\nsố học", (5.9, 1.75)),
    "algebra.single_var_polynomial": ("Đa thức\nmột biến", (5.9, -0.25)),
    # Lớp 8 (trọng tâm 1)
    "algebra.multivar_polynomial": ("Đa thức\nnhiều biến", (7.9, -0.25)),
    "algebra.identities_squares": ("Hằng đẳng thức\nbình phương", (9.8, 1.15)),
    "algebra.factoring_polynomials": ("Phân tích đa thức\nthành nhân tử", (11.7, -0.35)),
    "algebra.rational_expressions": ("Phân thức đại số\n& rút gọn", (11.7, 0.50)),
    "algebra.rational_operations": ("Phép tính\nphân thức", (13.6, 0.50)),
    # Lớp 9 (trọng tâm 2)
    "algebra.square_root_rules": ("Căn thức bậc hai\n√(A²) = |A|", (15.6, 1.75)),
    "algebra.square_root_transform": ("Biến đổi &\nrút gọn căn thức", (17.5, 1.05)),
    "algebra.quadratic_formula": ("Phương trình bậc hai\n& Công thức Δ", (19.5, 0.30)),
    "algebra.vieta_formulas": ("Định lý Vi-ét\n& Ứng dụng", (21.9, 0.30)),
}

GRADE_COLORS: dict[int, tuple[str, str]] = {
    6: ("#E0F2FE", "#0284C7"),
    7: ("#CCFBF1", "#0D9488"),
    8: ("#FEF3C7", "#D97706"),
    9: ("#FCE7F3", "#DB2777"),
}


def plot_algebra_subgraph(
    kg_path: Path = DEFAULT_KG_PATH,
    out_dir: Path = PROJECT_ROOT / "deliverables" / "figures",
) -> tuple[Path, Path]:
    graph = load_kg(kg_path)
    missing = [n for n in FEATURED_NODES if n not in graph]
    if missing:
        raise KeyError(f"Các nút trong FEATURED_NODES không tồn tại trong KG: {missing}")

    selected = list(FEATURED_NODES.keys())
    sub: nx.DiGraph = graph.subgraph(selected).copy()

    # Đảm bảo không có nút Lớp 8-9 nào bị cô lập trên hình vẽ
    orphan_upper = [
        n for n in selected if int(sub.nodes[n]["grade"]) in (8, 9) and sub.in_degree(n) == 0
    ]
    if orphan_upper:
        raise ValueError(f"Nút Lớp 8–9 bị mất cạnh cha trên subgraph minh họa: {orphan_upper}")

    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "Segoe UI"]
    plt.rcParams["axes.unicode_minus"] = False

    fig, ax = plt.subplots(figsize=(17.2, 6.0), dpi=220)
    ax.set_facecolor("#FFFFFF")
    fig.patch.set_facecolor("#FFFFFF")

    bands = [
        (-0.90, 6.75, "#F0FDFA", "NỀN TẢNG TIÊN QUYẾT (LỚP 6–7)"),
        (7.00, 14.50, "#FFFBEB", "TRỌNG TÂM LỚP 8"),
        (14.75, 22.95, "#FDF2F8", "TRỌNG TÂM LỚP 9"),
    ]
    for x0, x1, color, label in bands:
        rect = mpatches.FancyBboxPatch(
            (x0, -0.95),
            x1 - x0,
            3.42,
            boxstyle="round,pad=0.05,rounding_size=0.18",
            facecolor=color,
            edgecolor="#CBD5E1",
            linewidth=0.9,
            linestyle="--",
            zorder=0,
        )
        ax.add_patch(rect)
        ax.text(
            (x0 + x1) / 2,
            2.28,
            label,
            ha="center",
            va="center",
            fontsize=9.5,
            fontweight="bold",
            color="#334155",
            zorder=1,
        )

    pos = {n: FEATURED_NODES[n][1] for n in selected}

    for u, v in sub.edges():
        x1, y1 = pos[u]
        x2, y2 = pos[v]
        # Cạnh dài ở làn trên cùng cong nhẹ lên trên để không cắt qua nút lớp 8
        if u == "number.real_numbers_sqrt_intro" and v == "algebra.square_root_rules":
            rad = -0.07
        elif u == "number.fraction_operations" and v == "algebra.rational_expressions":
            rad = -0.09
        else:
            rad = 0.0
        arrow = mpatches.FancyArrowPatch(
            (x1, y1),
            (x2, y2),
            connectionstyle=f"arc3,rad={rad}",
            arrowstyle="-|>,head_length=6.5,head_width=3.6",
            color="#475569",
            linewidth=1.35,
            shrinkA=38,
            shrinkB=38,
            zorder=2,
        )
        ax.add_patch(arrow)

    for n in selected:
        x, y = pos[n]
        grade = int(sub.nodes[n]["grade"])
        fill_color, edge_color = GRADE_COLORS[grade]
        label = f"{FEATURED_NODES[n][0]}\n(Lớp {grade})"
        is_target = n == "algebra.quadratic_formula"

        ax.text(
            x,
            y,
            label,
            ha="center",
            va="center",
            fontsize=8.1,
            fontweight="bold" if is_target else "normal",
            color="#0F172A",
            zorder=4,
            bbox=dict(
                boxstyle="round,pad=0.45,rounding_size=0.22",
                facecolor=fill_color,
                edgecolor=edge_color,
                linewidth=2.3 if is_target else 1.4,
            ),
        )

    legend_handles = [
        mpatches.Patch(facecolor=GRADE_COLORS[6][0], edgecolor=GRADE_COLORS[6][1], label="Lớp 6 (Nền tảng)"),
        mpatches.Patch(facecolor=GRADE_COLORS[7][0], edgecolor=GRADE_COLORS[7][1], label="Lớp 7 (Nền tảng)"),
        mpatches.Patch(facecolor=GRADE_COLORS[8][0], edgecolor=GRADE_COLORS[8][1], label="Lớp 8 (Trọng tâm)"),
        mpatches.Patch(facecolor=GRADE_COLORS[9][0], edgecolor=GRADE_COLORS[9][1], label="Lớp 9 (Trọng tâm)"),
    ]
    ax.legend(
        handles=legend_handles,
        loc="lower center",
        bbox_to_anchor=(0.5, -0.06),
        ncol=4,
        frameon=False,
        fontsize=9,
    )

    ax.set_title(
        "Trích đoạn Đồ thị Kiến thức Tiên quyết (vn_math_kg.graphml) — Nhánh Đại số dẫn tới Phương trình bậc hai & Vi-ét",
        fontsize=11.5,
        fontweight="bold",
        color="#0F172A",
        pad=12,
    )
    ax.set_xlim(-1.10, 23.15)
    ax.set_ylim(-1.12, 2.65)
    ax.axis("off")

    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = out_dir / "kg_subgraph.pdf"
    png_path = out_dir / "kg_subgraph.png"
    fig.tight_layout()
    fig.savefig(pdf_path, format="pdf", bbox_inches="tight")
    fig.savefig(png_path, format="png", dpi=220, bbox_inches="tight")
    plt.close(fig)

    print(f"[THÀNH CÔNG] Đã xuất hình đồ thị tiên quyết: {pdf_path} & {png_path}")
    return pdf_path, png_path


if __name__ == "__main__":
    plot_algebra_subgraph()
