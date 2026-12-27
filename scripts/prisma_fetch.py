"""Thu thập bản ghi học thuật thật cho quy trình PRISMA 2020 (ĐT-08).

Truy vấn 3 cổng học thuật công khai có định danh DOI/arXiv xác thực:
  1. OpenAlex API (phủ Scopus, IEEE Xplore, ACM DL, ACL Anthology)
  2. CrossRef API (cơ quan đăng ký DOI chính thức)
  3. arXiv API (bài báo mới 2021-2026 về RAG, GraphRAG, Math Tutoring)

Đầu ra:
  - data/prisma/raw_records.json
  - data/prisma/fetch_summary.json
"""

from __future__ import annotations

import json
import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PRISMA_DIR = PROJECT_ROOT / "data" / "prisma"
RAW_OUTPUT_PATH = PRISMA_DIR / "raw_records.json"
SUMMARY_OUTPUT_PATH = PRISMA_DIR / "fetch_summary.json"

YEAR_MIN = 2021
YEAR_MAX = 2026
USER_AGENT = "DT08-HybridGraphRAG-PRISMA/1.0 (mailto:dangquoctuan.tech@gmail.com)"

# Chuỗi truy vấn chuẩn của ĐT-08 được tách thành các cụm tương thích từng API
OPENALEX_QUERIES = [
    ("Q1_rag_curriculum_tutoring", "retrieval-augmented generation curriculum math tutoring"),
    ("Q2_graph_rag_kg", "graph RAG knowledge graph retrieval augmented generation"),
    ("Q3_hybrid_retrieval_edu", "hybrid retrieval BM25 dense textbook curriculum education"),
    ("Q4_prerequisite_graph_math", "prerequisite graph knowledge graph math tutoring"),
]

CROSSREF_QUERIES = [
    ("Q1_rag_curriculum_tutoring", "retrieval-augmented generation math tutoring curriculum"),
    ("Q2_graph_rag_kg", "graph retrieval augmented generation knowledge graph"),
    ("Q3_hybrid_retrieval_edu", "hybrid retrieval sparse dense textbook curriculum"),
    ("Q4_prerequisite_graph_math", "prerequisite graph intelligent tutoring mathematics"),
]

ARXIV_QUERIES = [
    (
        "Q1_rag_math_tutoring",
        '(all:"retrieval-augmented generation" OR all:"hybrid retrieval") AND (all:"math tutoring" OR all:"curriculum" OR all:"textbook")',
    ),
    (
        "Q2_graph_rag",
        '(all:"graph RAG" OR all:"GraphRAG" OR all:"knowledge graph") AND all:"retrieval-augmented generation"',
    ),
    (
        "Q3_prerequisite_tutoring",
        '(all:"prerequisite graph" OR all:"knowledge graph") AND (all:"math tutoring" OR all:"intelligent tutoring" OR all:"curriculum")',
    ),
]


def clean_whitespace(text: str | None) -> str:
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()


def clean_html(text: str | None) -> str:
    if not text:
        return ""
    return clean_whitespace(re.sub(r"<[^>]+>", " ", text))


def normalize_doi(doi: str | None) -> str:
    if not doi:
        return ""
    doi = doi.strip()
    doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi, flags=re.IGNORECASE)
    return doi.strip()


def reconstruct_openalex_abstract(inv_index: dict[str, list[int]] | None) -> str:
    if not inv_index:
        return ""
    max_pos = max((pos for positions in inv_index.values() for pos in positions), default=-1)
    if max_pos < 0:
        return ""
    words = [""] * (max_pos + 1)
    for word, positions in inv_index.items():
        for pos in positions:
            if 0 <= pos <= max_pos:
                words[pos] = word
    return clean_whitespace(" ".join(words))


def fetch_openalex(client: httpx.Client, per_query: int = 35) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for q_label, q_text in OPENALEX_QUERIES:
        url = "https://api.openalex.org/works"
        params = {
            "search": q_text,
            "filter": f"publication_year:{YEAR_MIN}-{YEAR_MAX},type:article|preprint|book-chapter",
            "per-page": per_query,
            "sort": "relevance_score:desc",
            "mailto": "dangquoctuan.tech@gmail.com",
        }
        try:
            resp = client.get(url, params=params, timeout=30.0)
            resp.raise_for_status()
            data = resp.json()
        except Exception as exc:
            print(f"[WARN] OpenAlex {q_label} failed: {exc}")
            continue

        for item in data.get("results", []):
            title = clean_whitespace(item.get("display_name"))
            if not title:
                continue
            year = item.get("publication_year")
            if not isinstance(year, int) or not (YEAR_MIN <= year <= YEAR_MAX):
                continue
            doi = normalize_doi(item.get("doi"))
            authors = [
                a.get("author", {}).get("display_name", "").strip()
                for a in item.get("authorships", [])[:8]
                if a.get("author", {}).get("display_name")
            ]
            primary_loc = item.get("primary_location") or {}
            source = primary_loc.get("source") or {}
            venue = clean_whitespace(source.get("display_name")) or "OpenAlex"
            landing_url = primary_loc.get("landing_page_url") or (f"https://doi.org/{doi}" if doi else item.get("id", ""))
            abstract = reconstruct_openalex_abstract(item.get("abstract_inverted_index"))
            records.append(
                {
                    "source_api": "OpenAlex",
                    "query_group": q_label,
                    "title": title,
                    "authors": authors,
                    "year": year,
                    "venue": venue,
                    "doi": doi,
                    "arxiv_id": "",
                    "url": landing_url or "",
                    "cited_by_count": item.get("cited_by_count", 0),
                    "abstract": abstract[:700],
                }
            )
        time.sleep(0.3)
    return records


def fetch_crossref(client: httpx.Client, per_query: int = 30) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for q_label, q_text in CROSSREF_QUERIES:
        url = "https://api.crossref.org/works"
        params = {
            "query": q_text,
            "filter": f"from-pub-date:{YEAR_MIN}-01-01,until-pub-date:{YEAR_MAX}-12-31",
            "rows": per_query,
            "sort": "relevance",
        }
        try:
            resp = client.get(url, params=params, timeout=30.0)
            resp.raise_for_status()
            data = resp.json()
        except Exception as exc:
            print(f"[WARN] CrossRef {q_label} failed: {exc}")
            continue

        for item in data.get("message", {}).get("items", []):
            titles = item.get("title") or []
            title = clean_whitespace(titles[0]) if titles else ""
            if not title:
                continue
            year = None
            for date_key in ("published-print", "published-online", "issued", "created"):
                parts = item.get(date_key, {}).get("date-parts", [[]])
                if parts and parts[0] and isinstance(parts[0][0], int):
                    year = parts[0][0]
                    break
            if year is None or not (YEAR_MIN <= year <= YEAR_MAX):
                continue
            doi = normalize_doi(item.get("DOI"))
            authors = []
            for a in (item.get("author") or [])[:8]:
                given = a.get("given", "").strip()
                family = a.get("family", "").strip()
                full = f"{given} {family}".strip()
                if full:
                    authors.append(full)
            containers = item.get("container-title") or []
            venue = clean_whitespace(containers[0]) if containers else clean_whitespace(item.get("publisher"))
            abstract = clean_html(item.get("abstract"))
            records.append(
                {
                    "source_api": "CrossRef",
                    "query_group": q_label,
                    "title": title,
                    "authors": authors,
                    "year": year,
                    "venue": venue or "CrossRef",
                    "doi": doi,
                    "arxiv_id": "",
                    "url": f"https://doi.org/{doi}" if doi else item.get("URL", ""),
                    "cited_by_count": item.get("is-referenced-by-count", 0),
                    "abstract": abstract[:700],
                }
            )
        time.sleep(0.3)
    return records


def fetch_arxiv(client: httpx.Client, per_query: int = 35) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    ns = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}

    for q_label, q_expr in ARXIV_QUERIES:
        url = "https://export.arxiv.org/api/query"
        params = {
            "search_query": q_expr,
            "start": 0,
            "max_results": per_query,
            "sortBy": "relevance",
            "sortOrder": "descending",
        }
        try:
            resp = client.get(url, params=params, timeout=30.0)
            resp.raise_for_status()
            root = ET.fromstring(resp.text)
        except Exception as exc:
            print(f"[WARN] arXiv {q_label} failed: {exc}")
            continue

        for entry in root.findall("atom:entry", ns):
            title = clean_whitespace(entry.findtext("atom:title", default="", namespaces=ns))
            if not title:
                continue
            published = entry.findtext("atom:published", default="", namespaces=ns)
            year = int(published[:4]) if len(published) >= 4 and published[:4].isdigit() else None
            if year is None or not (YEAR_MIN <= year <= YEAR_MAX):
                continue
            id_url = clean_whitespace(entry.findtext("atom:id", default="", namespaces=ns))
            arxiv_id = re.sub(r"^https?://arxiv\.org/abs/", "", id_url)
            arxiv_id_clean = re.sub(r"v\d+$", "", arxiv_id)
            doi_el = entry.find("arxiv:doi", ns)
            doi = normalize_doi(doi_el.text if doi_el is not None else "")
            if not doi and arxiv_id_clean:
                doi = f"10.48550/arXiv.{arxiv_id_clean}"
            authors = [
                clean_whitespace(a.findtext("atom:name", default="", namespaces=ns))
                for a in entry.findall("atom:author", ns)[:8]
            ]
            authors = [a for a in authors if a]
            abstract = clean_whitespace(entry.findtext("atom:summary", default="", namespaces=ns))
            records.append(
                {
                    "source_api": "arXiv",
                    "query_group": q_label,
                    "title": title,
                    "authors": authors,
                    "year": year,
                    "venue": "arXiv",
                    "doi": doi,
                    "arxiv_id": arxiv_id_clean,
                    "url": f"https://arxiv.org/abs/{arxiv_id_clean}" if arxiv_id_clean else id_url,
                    "cited_by_count": 0,
                    "abstract": abstract[:700],
                }
            )
        time.sleep(1.0)
    return records


def main() -> None:
    PRISMA_DIR.mkdir(parents=True, exist_ok=True)
    headers = {"User-Agent": USER_AGENT}

    with httpx.Client(headers=headers, follow_redirects=True) as client:
        print("[1/3] Fetching from OpenAlex...")
        oa_records = fetch_openalex(client)
        print(f"      -> {len(oa_records)} records")

        print("[2/3] Fetching from CrossRef...")
        cr_records = fetch_crossref(client)
        print(f"      -> {len(cr_records)} records")

        print("[3/3] Fetching from arXiv...")
        ax_records = fetch_arxiv(client)
        print(f"      -> {len(ax_records)} records")

    all_records = oa_records + cr_records + ax_records
    for idx, rec in enumerate(all_records, start=1):
        rec["record_id"] = f"RAW-{idx:04d}"

    # Estimate unique titles & DOIs (actual deduplication happens in Step 1.2)
    unique_titles = {re.sub(r"[^a-z0-9]", "", r["title"].lower()) for r in all_records}
    unique_dois = {r["doi"].lower() for r in all_records if r["doi"]}

    summary = {
        "fetched_at_utc": datetime.now(timezone.utc).isoformat(),
        "year_range": [YEAR_MIN, YEAR_MAX],
        "canonical_boolean_query": (
            '("retrieval-augmented generation" OR "hybrid retrieval" OR "graph RAG") '
            'AND ("curriculum" OR "textbook" OR "math tutoring" OR "prerequisite graph")'
        ),
        "counts_by_source": {
            "OpenAlex": len(oa_records),
            "CrossRef": len(cr_records),
            "arXiv": len(ax_records),
        },
        "total_raw_records": len(all_records),
        "estimated_unique_titles": len(unique_titles),
        "records_with_doi": sum(1 for r in all_records if r["doi"]),
        "unique_dois": len(unique_dois),
    }

    RAW_OUTPUT_PATH.write_text(json.dumps(all_records, ensure_ascii=False, indent=2), encoding="utf-8")
    SUMMARY_OUTPUT_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== FETCH SUMMARY ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"\nSaved raw records to: {RAW_OUTPUT_PATH}")
    print(f"Saved summary to:     {SUMMARY_OUTPUT_PATH}")


if __name__ == "__main__":
    main()
