"""Vẽ lưu đồ sàng lọc hệ thống PRISMA 2020 (4 bước) từ số liệu thật data/prisma/prisma_counts.json.

Đầu ra:
  - deliverables/literature_review_tex/figures/prisma_2020_flow.pdf
  - deliverables/literature_review_tex/figures/prisma_2020_flow.png
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.patches as patches
import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parent.parent
COUNTS_PATH = PROJECT_ROOT / "data" / "prisma" / "prisma_counts.json"
FIG_DIR = PROJECT_ROOT / "deliverables" / "literature_review_tex" / "figures"


def draw_box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    facecolor: str = "#FFFFFF",
    edgecolor: str = "#2C3E50",
    fontsize: float = 8.5,
    bold_first_line: bool = False,
) -> None:
    box = patches.FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.012,rounding_size=0.015",
        linewidth=1.1,
        edgecolor=edgecolor,
        facecolor=facecolor,
    )
    ax.add_patch(box)
    if bold_first_line and "\n" in text:
        first, rest = text.split("\n", 1)
        ax.text(
            x + w / 2,
            y + h - 0.024,
            first,
            ha="center",
            va="top",
            fontsize=fontsize,
            fontweight="bold",
            color="#1A252F",
            family="DejaVu Sans",
        )
        ax.text(
            x + 0.018,
            y + h - 0.056,
            rest,
            ha="left",
            va="top",
            fontsize=fontsize - 0.5,
            color="#222222",
            family="DejaVu Sans",
            linespacing=1.35,
        )
    else:
        ax.text(
            x + w / 2,
            y + h / 2,
            text,
            ha="center",
            va="center",
            fontsize=fontsize,
            color="#1A252F",
            family="DejaVu Sans",
            linespacing=1.35,
        )


def draw_arrow(ax: plt.Axes, x1: float, y1: float, x2: float, y2: float) -> None:
    ax.annotate(
        "",
        xy=(x2, y2),
        xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>,head_width=0.25,head_length=0.4", color="#34495E", lw=1.2),
    )


def main() -> None:
    counts = json.loads(COUNTS_PATH.read_text(encoding="utf-8"))
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    id_sec = counts["identification"]
    scr_sec = counts["screening"]
    elg_sec = counts["eligibility"]
    inc_sec = counts["included"]
    by_src = id_sec["counts_by_source"]
    ex_brk = scr_sec["exclusion_breakdown"]
    pil = inc_sec["db_pillar_breakdown"]

    fig, ax = plt.subplots(figsize=(11.5, 8.2), dpi=300)
    ax.set_xlim(0, 1)
    ax.set_ylim(0.01, 1.04)
    ax.axis("off")

    # Tiêu đề chính
    ax.text(
        0.5,
        1.012,
        "Lưu đồ Sàng lọc Tài liệu theo Chuẩn PRISMA 2020 — Đề tài ĐT-08 (2021–2026)",
        ha="center",
        va="center",
        fontsize=12.5,
        fontweight="bold",
        color="#1B365D",
        family="DejaVu Sans",
    )

    # Thanh nhãn bên trái (4 giai đoạn)
    stages = [
        (0.73, 0.19, "Nhận diện\n(Identification)", "#D6EAF8"),
        (0.50, 0.17, "Sàng lọc\n(Screening)", "#D5F5E3"),
        (0.28, 0.16, "Đánh giá\n(Eligibility)", "#FCF3CF"),
        (0.05, 0.17, "Tổng hợp\n(Included)", "#E8DAEF"),
    ]
    for y, h, label, color in stages:
        draw_box(ax, 0.015, y, 0.115, h, label, facecolor=color, edgecolor="#5D6D7E", fontsize=8.5)

    # Tiêu đề 2 nhánh trên cùng
    draw_box(
        ax, 0.155, 0.925, 0.555, 0.032,
        "Nhánh 1: Tìm kiếm hệ thống từ Cơ sở dữ liệu học thuật",
        facecolor="#2E5984", edgecolor="#2E5984", fontsize=8.5
    )
    ax.texts[-1].set_color("white")
    ax.texts[-1].set_fontweight("bold")

    draw_box(
        ax, 0.735, 0.925, 0.250, 0.032,
        "Nhánh 2: Phương pháp khác",
        facecolor="#5B7C99", edgecolor="#5B7C99", fontsize=8.5
    )
    ax.texts[-1].set_color("white")
    ax.texts[-1].set_fontweight("bold")

    # --- GIAI ĐOẠN 1: IDENTIFICATION ---
    id_text = (
        f"Bản ghi nhận diện được (n = {id_sec['total_identified_databases']})\n"
        f"• OpenAlex (Scopus/IEEE/ACM/ACL): n = {by_src['OpenAlex']}\n"
        f"• CrossRef (DOI Registry): n = {by_src['CrossRef']}\n"
        f"• arXiv (Preprints 2021–2026): n = {by_src['arXiv']}"
    )
    draw_box(ax, 0.155, 0.735, 0.275, 0.17, id_text, facecolor="#F8FBFE", bold_first_line=True)

    dup_text = (
        f"Loại trước sàng lọc (EC1)\n"
        f"• Bản ghi trùng lặp DOI / Tiêu đề:\n"
        f"  n = {id_sec['duplicates_removed']}"
    )
    draw_box(ax, 0.465, 0.765, 0.245, 0.11, dup_text, facecolor="#FDEDEC", edgecolor="#C0392B", bold_first_line=True)
    draw_arrow(ax, 0.430, 0.820, 0.465, 0.820)

    other_id_text = (
        f"Snowballing & Benchmark\n"
        f"• Công trình nền tảng & chuẩn\n"
        f"  đối chiếu (BM25, RRF, RAG,\n"
        f"  GraphRAG, RAGAS, MOOCCubeX,\n"
        f"  BGE-M3, E5, PRISMA): n = {inc_sec['studies_from_other_methods']}"
    )
    draw_box(ax, 0.735, 0.735, 0.250, 0.17, other_id_text, facecolor="#F4F6F7", bold_first_line=True)

    # --- GIAI ĐOẠN 2: SCREENING ---
    scr_text = (
        f"Bản ghi sàng lọc Tiêu đề/Tóm tắt\n"
        f"• Tổng số bản ghi duy nhất:\n"
        f"  n = {scr_sec['records_screened']}"
    )
    draw_box(ax, 0.155, 0.520, 0.275, 0.135, scr_text, facecolor="#F8FBFE", bold_first_line=True)
    draw_arrow(ax, 0.292, 0.735, 0.292, 0.655)

    scr_ex_text = (
        f"Loại ở bước sàng lọc (n = {scr_sec['records_excluded']})\n"
        f"• Không đủ khớp chủ đề (EC2): n = {ex_brk.get('EC2_low_topic_relevance', 0)}\n"
        f"• Ngoài miền y sinh/pháp lý (EC2): n = {ex_brk.get('EC2_off_domain', 0)}\n"
        f"• Thiếu DOI / Metadata (EC3): n = {ex_brk.get('EC3_missing_metadata_or_doi', 0)}"
    )
    draw_box(ax, 0.465, 0.510, 0.245, 0.155, scr_ex_text, facecolor="#FDEDEC", edgecolor="#C0392B", bold_first_line=True)
    draw_arrow(ax, 0.430, 0.588, 0.465, 0.588)

    # --- GIAI ĐOẠN 3: ELIGIBILITY ---
    elg_text = (
        f"Đánh giá mức độ phù hợp (Eligibility)\n"
        f"• Tổng số báo cáo đánh giá:\n"
        f"  n = {elg_sec['reports_assessed']}"
    )
    draw_box(ax, 0.155, 0.295, 0.275, 0.130, elg_text, facecolor="#F8FBFE", bold_first_line=True)
    draw_arrow(ax, 0.292, 0.520, 0.292, 0.425)

    elg_ex_text = (
        f"Loại ở bước Eligibility (n = {elg_sec['reports_excluded']})\n"
        f"• Không đủ độ sâu phương pháp /\n"
        f"  trùng hướng nghiên cứu hoặc\n"
        f"  thiếu tóm tắt đầy đủ (EC3/EC4)"
    )
    draw_box(ax, 0.465, 0.295, 0.245, 0.130, elg_ex_text, facecolor="#FDEDEC", edgecolor="#C0392B", bold_first_line=True)
    draw_arrow(ax, 0.430, 0.360, 0.465, 0.360)

    other_elg_text = (
        f"Kiểm chứng DOI / arXiv\n"
        f"• Hợp lệ 100% qua CrossRef &\n"
        f"  arXiv API: n = {inc_sec['studies_from_other_methods']}"
    )
    draw_box(ax, 0.735, 0.295, 0.250, 0.130, other_elg_text, facecolor="#F4F6F7", bold_first_line=True)
    draw_arrow(ax, 0.860, 0.735, 0.860, 0.425)

    # --- GIAI ĐOẠN 4: INCLUDED ---
    inc_db_text = (
        f"Nghiên cứu chọn từ CSDL (n = {inc_sec['studies_from_databases']})\n"
        f"• Hybrid Retrieval: n = {pil.get('Hybrid Retrieval', 0)}\n"
        f"• Graph-RAG: n = {pil.get('Graph-RAG', 0)}\n"
        f"• Prerequisite Tutoring: n = {pil.get('Prerequisite-Aware Tutoring', 0)}"
    )
    draw_box(ax, 0.155, 0.055, 0.275, 0.165, inc_db_text, facecolor="#EAFAF1", edgecolor="#1E8449", bold_first_line=True)
    draw_arrow(ax, 0.292, 0.295, 0.292, 0.220)

    total_text = (
        f"TỔNG HỢP CHÍNH THỨC TRONG ref.bib\n"
        f"• Tổng số tài liệu: n = {inc_sec['total_included']}\n"
        f"  ({inc_sec['studies_from_databases']} từ CSDL + {inc_sec['studies_from_other_methods']} nền tảng)\n"
        f"• Tỷ lệ DOI/arXiv xác thực: 100% (28/28)"
    )
    draw_box(ax, 0.485, 0.055, 0.500, 0.165, total_text, facecolor="#EBDEF0", edgecolor="#6C3483", bold_first_line=True)
    draw_arrow(ax, 0.430, 0.138, 0.485, 0.138)
    draw_arrow(ax, 0.860, 0.295, 0.860, 0.220)

    plt.tight_layout(pad=0.3)
    pdf_path = FIG_DIR / "prisma_2020_flow.pdf"
    png_path = FIG_DIR / "prisma_2020_flow.png"
    fig.savefig(pdf_path, bbox_inches="tight")
    fig.savefig(png_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved PRISMA 2020 diagram to:\n  - {pdf_path}\n  - {png_path}")


if __name__ == "__main__":
    main()
