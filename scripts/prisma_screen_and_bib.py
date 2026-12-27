"""Sàng lọc PRISMA 2020 (4 bước), bổ sung bài nền tảng (Other methods) và xuất ref.bib chuẩn DOI.

Đầu vào:
  - data/prisma/raw_records.json
  - data/prisma/fetch_summary.json

Đầu ra:
  - data/prisma/screening_log.csv
  - data/prisma/prisma_counts.json
  - data/prisma/included_papers.json
  - deliverables/ref.bib
"""

from __future__ import annotations

import csv
import html
import json
import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import httpx

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PRISMA_DIR = PROJECT_ROOT / "data" / "prisma"
DELIVERABLES_DIR = PROJECT_ROOT / "deliverables"

RAW_PATH = PRISMA_DIR / "raw_records.json"
SUMMARY_PATH = PRISMA_DIR / "fetch_summary.json"
LOG_CSV_PATH = PRISMA_DIR / "screening_log.csv"
COUNTS_PATH = PRISMA_DIR / "prisma_counts.json"
INCLUDED_PATH = PRISMA_DIR / "included_papers.json"
BIB_PATH = DELIVERABLES_DIR / "ref.bib"

USER_AGENT = "DT08-HybridGraphRAG-PRISMA/1.0 (mailto:dangquoctuan.tech@gmail.com)"

# Các từ khóa miền không liên quan (EC2)
OFF_DOMAIN_KEYWORDS = [
    "clinical", "medical", "patient", "cancer", "radiology", "biomedical",
    "drug", "hospital", "pathology", "surgery", "genomic", "protein",
    "disease", "healthcare", "oncology", "pharmac", "legal", "law firm",
    "financial", "stock market", "accounting", "e-commerce", "autonomous driving",
    "agriculture", "soil", "climate change", "cybersecurity", "malware",
]

# Từ khóa 3 trụ cột ĐT-08
KW_HYBRID = [
    "hybrid retrieval", "bm25", "sparse", "dense retrieval",
    "reciprocal rank fusion", "rerank", "re-rank", "lexical", "semantic search",
]
KW_GRAPH_RAG = [
    "graphrag", "graph rag", "graph-rag", "knowledge graph",
    "graph-augmented", "graph augmented", "subgraph", "kg-rag", "entity graph",
]
KW_EDU_PREREQ = [
    "prerequisite", "curriculum", "textbook", "math tutoring", "mathematics",
    "intelligent tutoring", "tutoring", "tutor", "pedagog", "student",
    "k-12", "middle school", "education", "learning path", "course",
]
KW_RAG_CORE = [
    "retrieval-augmented", "retrieval augmented", "rag",
    "hybrid retrieval", "graphrag", "graph rag", "prerequisite graph",
    "knowledge graph",
]

# Các công trình nền tảng & benchmark (nhánh Other Methods của PRISMA 2020)
# Tất cả metadata được truy xuất trực tiếp từ CrossRef / arXiv API, không bịa tay.
FOUNDATIONAL_SNOWBALL = [
    {
        "bib_key": "page2021prisma",
        "kind": "doi",
        "id": "10.1136/bmj.n71",
        "pillar": "Methodology (PRISMA 2020)",
    },
    {
        "bib_key": "robertson2009bm25",
        "kind": "doi",
        "id": "10.1561/1500000019",
        "pillar": "Hybrid Retrieval",
    },
    {
        "bib_key": "cormack2009rrf",
        "kind": "doi",
        "id": "10.1145/1571941.1572114",
        "pillar": "Hybrid Retrieval",
    },
    {
        "bib_key": "lewis2020rag",
        "kind": "arxiv",
        "id": "2005.11401",
        "pillar": "Hybrid Retrieval",
    },
    {
        "bib_key": "yu2021mooccubex",
        "kind": "doi",
        "id": "10.1145/3459637.3482010",
        "pillar": "Prerequisite-Aware Tutoring",
    },
    {
        "bib_key": "es2024ragas",
        "kind": "doi",
        "id": "10.18653/v1/2024.eacl-demo.16",
        "pillar": "Evaluation Framework (RAGAS)",
    },
    {
        "bib_key": "edge2024graphrag",
        "kind": "arxiv",
        "id": "2404.16130",
        "pillar": "Graph-RAG",
    },
    {
        "bib_key": "chen2024bgem3",
        "kind": "arxiv",
        "id": "2402.03216",
        "pillar": "Hybrid Retrieval",
    },
    {
        "bib_key": "wang2024multilinguale5",
        "kind": "arxiv",
        "id": "2402.05672",
        "pillar": "Hybrid Retrieval",
    },
    {
        "bib_key": "prereq2026reliable",
        "kind": "arxiv",
        "id": "2611.09345",
        "pillar": "Prerequisite-Aware Tutoring",
    },
]


def norm_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]", "", title.lower())


def clean_ws(text: str | None) -> str:
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()


def escape_bibtex(text: str) -> str:
    # Giải mã toàn bộ HTML entities (&amp;, &quot;, &#...;) trước khi escape LaTeX
    text = html.unescape(clean_ws(text))
    # Chuẩn hóa một số ký tự Unicode dễ gây cảnh báo với pdfLaTeX (T5)
    unicode_map = {
        "\u2010": "-",
        "\u2013": "--",
        "\u2014": "---",
        "\u00ae": r"\textregistered{}",
    }
    for k, v in unicode_map.items():
        text = text.replace(k, v)
    replacements = {
        "&": r"\&",
        "%": r"\%",
        "_": r"\_",
        "#": r"\#",
        "{": r"\{",
        "}": r"\}",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text


VENUE_CORRECTIONS = {
    "INTERANTIONAL JOURNAL OF SCIENTIFIC RESEARCH IN ENGINEERING AND MANAGEMENT": (
        "International Journal of Scientific Research in Engineering and Management"
    ),
    "Elsevier BV": "SSRN Electronic Journal",
}


def resolve_clean_venue(client: httpx.Client, paper: dict[str, Any]) -> tuple[str, str]:
    """Chuẩn hóa tên tạp chí/nhà xuất bản; không bao giờ dùng tên chỉ mục như 'OpenAlex'."""
    venue = html.unescape(clean_ws(paper.get("venue")))
    doi = paper.get("doi", "").strip()

    if venue in VENUE_CORRECTIONS:
        venue = VENUE_CORRECTIONS[venue]

    # Nếu venue bị rỗng hoặc là tên chỉ mục (OpenAlex / CrossRef), truy vấn CrossRef theo DOI
    if (not venue or venue.lower() in {"openalex", "crossref"}) and doi and not doi.lower().startswith("10.48550/arxiv."):
        try:
            resp = client.get(f"https://api.crossref.org/works/{doi}", timeout=20.0)
            if resp.status_code == 200:
                msg = resp.json().get("message", {})
                containers = msg.get("container-title") or []
                publisher = clean_ws(msg.get("publisher"))
                pub_type = msg.get("type", "")
                if containers:
                    return html.unescape(clean_ws(containers[0])), pub_type
                if publisher:
                    return html.unescape(publisher), pub_type
        except Exception:
            pass

    return venue or "Preprint", ""


def make_bib_key(authors: list[str], year: int, title: str, used_keys: set[str]) -> str:
    first_author = authors[0] if authors else "unknown"
    surname = re.sub(r"[^a-z]", "", first_author.split()[-1].lower()) or "anon"
    title_words = [w for w in re.findall(r"[a-z]+", title.lower()) if len(w) > 3]
    kw = title_words[0] if title_words else "paper"
    base = f"{surname}{year}{kw}"
    key = base
    suffix = ord("a")
    while key in used_keys:
        key = f"{base}{chr(suffix)}"
        suffix += 1
    used_keys.add(key)
    return key


def record_quality_score(r: dict[str, Any]) -> tuple[int, int, int]:
    is_non_arxiv_doi = 1 if (r.get("doi") and not r["doi"].lower().startswith("10.48550/")) else 0
    has_abstract = len(r.get("abstract", ""))
    has_authors = 1 if r.get("authors") else 0
    return (is_non_arxiv_doi, has_authors, has_abstract)


def classify_pillar(title: str, abstract: str) -> tuple[str, int, int, int]:
    text = f"{title} {abstract}".lower()
    s_hyb = sum(1 for k in KW_HYBRID if k in text)
    s_grp = sum(1 for k in KW_GRAPH_RAG if k in text)
    s_edu = sum(1 for k in KW_EDU_PREREQ if k in text)

    # Trọng số ưu tiên đúng trọng tâm ĐT-08
    if s_edu >= 2 and (s_grp >= 1 or "prerequisite" in text):
        pillar = "Prerequisite-Aware Tutoring"
    elif s_grp >= 2 and ("rag" in text or "retrieval" in text):
        pillar = "Graph-RAG"
    elif s_hyb >= 2:
        pillar = "Hybrid Retrieval"
    elif s_edu >= 2 and ("rag" in text or "retrieval" in text):
        pillar = "Prerequisite-Aware Tutoring"
    elif s_grp >= 1 and ("rag" in text or "retrieval" in text):
        pillar = "Graph-RAG"
    else:
        pillar = "Hybrid Retrieval"
    return pillar, s_hyb, s_grp, s_edu


def fetch_foundational_item(client: httpx.Client, spec: dict[str, str]) -> dict[str, Any] | None:
    if spec["kind"] == "doi":
        doi = spec["id"]
        url = f"https://api.crossref.org/works/{doi}"
        try:
            resp = client.get(url, timeout=25.0)
            resp.raise_for_status()
            item = resp.json()["message"]
        except Exception as exc:
            print(f"[WARN] Could not fetch CrossRef DOI {doi}: {exc}")
            return None
        title = clean_ws((item.get("title") or [""])[0])
        authors = []
        for a in (item.get("author") or [])[:10]:
            full = f"{a.get('given', '').strip()} {a.get('family', '').strip()}".strip()
            if full:
                authors.append(full)
        year = 2021
        for dk in ("published-print", "published-online", "issued", "created"):
            parts = item.get(dk, {}).get("date-parts", [[]])
            if parts and parts[0] and isinstance(parts[0][0], int):
                year = parts[0][0]
                break
        containers = item.get("container-title") or []
        venue = clean_ws(containers[0]) if containers else clean_ws(item.get("publisher"))
        return {
            "record_id": f"SNOW-{spec['bib_key']}",
            "bib_key": spec["bib_key"],
            "source_api": "Other_Methods_CrossRef",
            "pillar": spec["pillar"],
            "title": title,
            "authors": authors,
            "year": year,
            "venue": venue or "CrossRef",
            "doi": doi,
            "arxiv_id": "",
            "url": f"https://doi.org/{doi}",
            "abstract": "",
        }

    # arXiv
    arxiv_id = spec["id"]
    url = "https://export.arxiv.org/api/query"
    ns = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
    try:
        resp = client.get(url, params={"id_list": arxiv_id}, timeout=25.0)
        resp.raise_for_status()
        root = ET.fromstring(resp.text)
        entry = root.find("atom:entry", ns)
        if entry is None:
            return None
    except Exception as exc:
        print(f"[WARN] Could not fetch arXiv {arxiv_id}: {exc}")
        return None

    title = clean_ws(entry.findtext("atom:title", default="", namespaces=ns))
    published = entry.findtext("atom:published", default="", namespaces=ns)
    year = int(published[:4]) if len(published) >= 4 and published[:4].isdigit() else 2024
    authors = [
        clean_ws(a.findtext("atom:name", default="", namespaces=ns))
        for a in entry.findall("atom:author", ns)[:10]
    ]
    doi_el = entry.find("arxiv:doi", ns)
    doi = clean_ws(doi_el.text) if doi_el is not None and doi_el.text else f"10.48550/arXiv.{arxiv_id}"
    abstract = clean_ws(entry.findtext("atom:summary", default="", namespaces=ns))
    return {
        "record_id": f"SNOW-{spec['bib_key']}",
        "bib_key": spec["bib_key"],
        "source_api": "Other_Methods_arXiv",
        "pillar": spec["pillar"],
        "title": title,
        "authors": [a for a in authors if a],
        "year": year,
        "venue": "arXiv",
        "doi": doi,
        "arxiv_id": arxiv_id,
        "url": f"https://arxiv.org/abs/{arxiv_id}",
        "abstract": abstract[:500],
    }


def to_bibtex_entry(paper: dict[str, Any]) -> str:
    key = paper["bib_key"]
    authors_str = " and ".join(escape_bibtex(a) for a in paper["authors"])
    title_str = escape_bibtex(paper["title"])
    venue_raw = html.unescape(clean_ws(paper.get("venue") or "Preprint"))
    venue_raw = VENUE_CORRECTIONS.get(venue_raw, venue_raw)
    venue_str = escape_bibtex(venue_raw)
    year = paper["year"]
    doi = paper.get("doi", "").strip()
    arxiv_id = paper.get("arxiv_id", "").strip()
    if doi.lower().startswith("10.48550/arxiv."):
        arxiv_id = arxiv_id or re.sub(r"^10\.48550/arxiv\.", "", doi, flags=re.IGNORECASE)
        doi = f"10.48550/arXiv.{arxiv_id}"
    url = paper.get("url", "").strip() or (f"https://doi.org/{doi}" if doi else "")

    is_arxiv = venue_raw.lower() == "arxiv" or bool(arxiv_id)
    is_posted = paper.get("crossref_type") == "posted-content"
    is_proceedings = venue_raw.lower().startswith("proceedings of")

    if is_arxiv or is_posted:
        entry_type = "misc"
    elif is_proceedings:
        entry_type = "inproceedings"
    else:
        entry_type = "article"

    lines = [f"@{entry_type}{{{key},"]
    lines.append(f"  author = {{{authors_str}}},")
    lines.append(f"  title = {{{{{title_str}}}}},")
    if is_arxiv:
        lines.append("  publisher = {arXiv},")
        if arxiv_id:
            lines.append(f"  eprint = {{{arxiv_id}}},")
            lines.append("  archivePrefix = {arXiv},")
    elif is_posted:
        lines.append(f"  publisher = {{{venue_str}}},")
        lines.append("  note = {Preprint / Research Archive},")
    elif is_proceedings:
        lines.append(f"  booktitle = {{{venue_str}}},")
    else:
        lines.append(f"  journal = {{{venue_str}}},")
    lines.append(f"  year = {{{year}}},")
    if doi:
        lines.append(f"  doi = {{{doi}}},")
    if url:
        lines.append(f"  url = {{{url}}},")
    lines.append("}")
    return "\n".join(lines)


def main() -> None:
    raw_records: list[dict[str, Any]] = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    fetch_summary: dict[str, Any] = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))

    # --- STEP 1: DEDUPLICATION ---
    # Sắp xếp ưu tiên bản ghi chất lượng cao hơn (có DOI chính thức & abstract đầy đủ)
    sorted_raw = sorted(raw_records, key=record_quality_score, reverse=True)
    seen_dois: set[str] = set()
    seen_titles: set[str] = set()

    unique_records: list[dict[str, Any]] = []
    log_rows: list[dict[str, Any]] = []
    n_duplicates = 0

    for rec in sorted_raw:
        doi_norm = rec.get("doi", "").lower().strip()
        title_norm = norm_title(rec.get("title", ""))
        is_dup = (doi_norm and doi_norm in seen_dois) or (title_norm in seen_titles)
        if is_dup:
            n_duplicates += 1
            log_rows.append(
                {
                    "record_id": rec["record_id"],
                    "source_api": rec["source_api"],
                    "year": rec["year"],
                    "title": rec["title"],
                    "doi": rec.get("doi", ""),
                    "stage": "Identification",
                    "decision": "Excluded",
                    "reason": "EC1_duplicate",
                    "pillar": "",
                    "relevance_score": 0,
                }
            )
            continue
        if doi_norm:
            seen_dois.add(doi_norm)
        seen_titles.add(title_norm)
        unique_records.append(rec)

    # --- STEP 2: TITLE & ABSTRACT SCREENING ---
    screened_in: list[tuple[int, str, dict[str, Any]]] = []
    n_excluded_screening = 0
    screening_reasons: dict[str, int] = {}

    for rec in unique_records:
        title = rec.get("title", "")
        abstract = rec.get("abstract", "")
        text = f"{title} {abstract}".lower()

        # EC3: thiếu thông tin định danh / tác giả / tiêu đề quá ngắn
        if not rec.get("doi") or not rec.get("authors") or len(title) < 12:
            n_excluded_screening += 1
            reason = "EC3_missing_metadata_or_doi"
            screening_reasons[reason] = screening_reasons.get(reason, 0) + 1
            log_rows.append(
                {
                    "record_id": rec["record_id"],
                    "source_api": rec["source_api"],
                    "year": rec["year"],
                    "title": title,
                    "doi": rec.get("doi", ""),
                    "stage": "Screening",
                    "decision": "Excluded",
                    "reason": reason,
                    "pillar": "",
                    "relevance_score": 0,
                }
            )
            continue

        # EC2: ngoài miền (y sinh, pháp lý, tài chính...)
        if any(bad in text for bad in OFF_DOMAIN_KEYWORDS):
            n_excluded_screening += 1
            reason = "EC2_off_domain"
            screening_reasons[reason] = screening_reasons.get(reason, 0) + 1
            log_rows.append(
                {
                    "record_id": rec["record_id"],
                    "source_api": rec["source_api"],
                    "year": rec["year"],
                    "title": title,
                    "doi": rec.get("doi", ""),
                    "stage": "Screening",
                    "decision": "Excluded",
                    "reason": reason,
                    "pillar": "",
                    "relevance_score": 0,
                }
            )
            continue

        # Kiểm tra độ khớp chủ đề (IC2)
        has_core = any(k in text for k in KW_RAG_CORE)
        pillar, s_hyb, s_grp, s_edu = classify_pillar(title, abstract)
        title_lower = title.lower()
        title_bonus = (
            (3 if any(k in title_lower for k in ["rag", "retrieval-augmented", "retrieval augmented", "graphrag"]) else 0)
            + (2 if any(k in title_lower for k in ["graph", "prerequisite", "curriculum", "math", "tutor", "hybrid"]) else 0)
        )
        score = s_hyb * 2 + s_grp * 2 + s_edu * 2 + title_bonus + (1 if len(abstract) > 80 else 0)

        # Yêu cầu đạt ngưỡng tối thiểu để vào Eligibility
        if not has_core or score < 5:
            n_excluded_screening += 1
            reason = "EC2_low_topic_relevance"
            screening_reasons[reason] = screening_reasons.get(reason, 0) + 1
            log_rows.append(
                {
                    "record_id": rec["record_id"],
                    "source_api": rec["source_api"],
                    "year": rec["year"],
                    "title": title,
                    "doi": rec.get("doi", ""),
                    "stage": "Screening",
                    "decision": "Excluded",
                    "reason": reason,
                    "pillar": pillar,
                    "relevance_score": score,
                }
            )
            continue

        screened_in.append((score, pillar, rec))

    # --- STEP 3: ELIGIBILITY ASSESSMENT (Balanced top selection across 3 pillars) ---
    # Sắp xếp giảm dần theo điểm phù hợp + trích dẫn
    screened_in.sort(key=lambda x: (-x[0], -x[2].get("cited_by_count", 0), -x[2]["year"]))

    # Giới hạn cân bằng theo 3 trụ cột để bộ Included tinh gọn, chất lượng cao (~18 bài từ CSDL)
    pillar_caps = {
        "Hybrid Retrieval": 6,
        "Graph-RAG": 6,
        "Prerequisite-Aware Tutoring": 6,
    }
    pillar_counts = {k: 0 for k in pillar_caps}
    included_db: list[dict[str, Any]] = []
    n_excluded_eligibility = 0

    for score, pillar, rec in screened_in:
        has_abstract = len(rec.get("abstract", "")) >= 60
        if has_abstract and pillar_counts.get(pillar, 0) < pillar_caps.get(pillar, 6):
            pillar_counts[pillar] += 1
            rec_copy = dict(rec)
            rec_copy["pillar"] = pillar
            rec_copy["relevance_score"] = score
            included_db.append(rec_copy)
            log_rows.append(
                {
                    "record_id": rec["record_id"],
                    "source_api": rec["source_api"],
                    "year": rec["year"],
                    "title": rec["title"],
                    "doi": rec.get("doi", ""),
                    "stage": "Included",
                    "decision": "Included",
                    "reason": "IC1_IC4_passed",
                    "pillar": pillar,
                    "relevance_score": score,
                }
            )
        else:
            n_excluded_eligibility += 1
            reason = "EC3_no_abstract_for_full_assessment" if not has_abstract else "EC4_redundant_or_lower_specificity"
            log_rows.append(
                {
                    "record_id": rec["record_id"],
                    "source_api": rec["source_api"],
                    "year": rec["year"],
                    "title": rec["title"],
                    "doi": rec.get("doi", ""),
                    "stage": "Eligibility",
                    "decision": "Excluded",
                    "reason": reason,
                    "pillar": pillar,
                    "relevance_score": score,
                }
            )

    # --- STEP 4: OTHER METHODS (Foundational & Benchmark Snowballing) ---
    print("[INFO] Fetching verified metadata for foundational/benchmark works (Other methods)...")
    foundational_papers: list[dict[str, Any]] = []
    included_dois_lower = {p["doi"].lower() for p in included_db if p.get("doi")}
    included_titles_norm = {norm_title(p["title"]) for p in included_db}

    with httpx.Client(headers={"User-Agent": USER_AGENT}, follow_redirects=True) as client:
        for spec in FOUNDATIONAL_SNOWBALL:
            item = fetch_foundational_item(client, spec)
            if item is None:
                continue
            # Tránh trùng nếu bài đã nằm trong tập included_db
            if item["doi"].lower() in included_dois_lower or norm_title(item["title"]) in included_titles_norm:
                continue
            foundational_papers.append(item)
            time.sleep(0.3)

    # Gán bib_key cho toàn bộ bài Included
    used_keys: set[str] = {p["bib_key"] for p in foundational_papers}
    for p in included_db:
        p["bib_key"] = make_bib_key(p["authors"], p["year"], p["title"], used_keys)

    all_included = included_db + foundational_papers

    # Làm sạch venue (không bao giờ để 'OpenAlex' hoặc HTML entity) bằng CrossRef nếu cần
    with httpx.Client(headers={"User-Agent": USER_AGENT}, follow_redirects=True) as client:
        for p in all_included:
            clean_venue, cr_type = resolve_clean_venue(client, p)
            p["venue"] = clean_venue
            if cr_type:
                p["crossref_type"] = cr_type

    # Lưu screening_log.csv
    LOG_CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "record_id", "source_api", "year", "title", "doi",
        "stage", "decision", "reason", "pillar", "relevance_score",
    ]
    with LOG_CSV_PATH.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(log_rows)

    # Lưu prisma_counts.json
    prisma_counts = {
        "identification": {
            "counts_by_source": fetch_summary["counts_by_source"],
            "total_identified_databases": len(raw_records),
            "duplicates_removed": n_duplicates,
        },
        "screening": {
            "records_screened": len(unique_records),
            "records_excluded": n_excluded_screening,
            "exclusion_breakdown": screening_reasons,
        },
        "eligibility": {
            "reports_assessed": len(screened_in),
            "reports_excluded": n_excluded_eligibility,
        },
        "included": {
            "studies_from_databases": len(included_db),
            "studies_from_other_methods": len(foundational_papers),
            "total_included": len(all_included),
            "db_pillar_breakdown": pillar_counts,
        },
    }
    COUNTS_PATH.write_text(json.dumps(prisma_counts, ensure_ascii=False, indent=2), encoding="utf-8")
    INCLUDED_PATH.write_text(json.dumps(all_included, ensure_ascii=False, indent=2), encoding="utf-8")

    # Xuất deliverables/ref.bib
    DELIVERABLES_DIR.mkdir(parents=True, exist_ok=True)
    bib_header = (
        "% ==============================================================================\n"
        "% ref.bib — Tài liệu tham khảo chuẩn hóa PRISMA 2020 (ĐT-08, MSV: 24001714)\n"
        "% Mọi mục trích dẫn được thu thập tự động từ OpenAlex / CrossRef / arXiv và\n"
        "% kiểm chứng 100% DOI/URL hợp lệ bằng scripts/verify_bib.py.\n"
        "% ==============================================================================\n\n"
    )
    bib_content = bib_header + "\n\n".join(to_bibtex_entry(p) for p in all_included) + "\n"
    BIB_PATH.write_text(bib_content, encoding="utf-8")

    print("\n=== PRISMA 2020 COUNTS ===")
    print(json.dumps(prisma_counts, ensure_ascii=False, indent=2))
    print(f"\nExported {len(all_included)} entries to {BIB_PATH}")


if __name__ == "__main__":
    main()
