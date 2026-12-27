r"""Kiểm chứng tự động 100% DOI / URL hợp lệ trong deliverables/ref.bib (Chống ảo giác trích dẫn).

Cách chạy:
  .\.venv\Scripts\python.exe scripts\verify_bib.py
"""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

import httpx

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BIB_PATH = PROJECT_ROOT / "deliverables" / "ref.bib"
REPORT_PATH = PROJECT_ROOT / "data" / "prisma" / "doi_verification_report.json"
USER_AGENT = "DT08-HybridGraphRAG-DOIVerifier/1.0 (mailto:dangquoctuan.tech@gmail.com)"


def parse_bib_entries(bib_text: str) -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    blocks = re.split(r"\n(?=@\w+\{)", bib_text)
    for block in blocks:
        block = block.strip()
        if not block.startswith("@"):
            continue
        m_key = re.match(r"@(\w+)\{([^,]+),", block)
        if not m_key:
            continue
        entry_type, key = m_key.group(1), m_key.group(2).strip()
        doi_m = re.search(r"doi\s*=\s*\{([^}]+)\}", block, flags=re.IGNORECASE)
        url_m = re.search(r"url\s*=\s*\{([^}]+)\}", block, flags=re.IGNORECASE)
        eprint_m = re.search(r"eprint\s*=\s*\{([^}]+)\}", block, flags=re.IGNORECASE)
        title_m = re.search(r"title\s*=\s*\{\{?(.+?)\}?\},", block, flags=re.IGNORECASE)
        entries.append(
            {
                "key": key,
                "type": entry_type,
                "doi": doi_m.group(1).strip() if doi_m else "",
                "url": url_m.group(1).strip() if url_m else "",
                "eprint": eprint_m.group(1).strip() if eprint_m else "",
                "title": title_m.group(1).strip() if title_m else "",
            }
        )
    return entries


def verify_entry(client: httpx.Client, entry: dict[str, str]) -> dict[str, str | bool | int]:
    doi = entry["doi"]
    eprint = entry["eprint"]

    # Trường hợp arXiv DOI (10.48550/arXiv.xxxx.xxxxx) -> kiểm chứng trực tiếp trên arxiv.org
    if doi.lower().startswith("10.48550/arxiv."):
        arxiv_id = eprint or re.sub(r"^10\.48550/arxiv\.", "", doi, flags=re.IGNORECASE)
        check_url = f"https://arxiv.org/abs/{arxiv_id}"
        try:
            r = client.head(check_url, timeout=20.0)
            if r.status_code >= 400:
                r = client.get(check_url, timeout=20.0)
            ok = r.status_code == 200
            return {"key": entry["key"], "doi": doi, "method": "arXiv", "status_code": r.status_code, "valid": ok}
        except Exception as exc:
            return {"key": entry["key"], "doi": doi, "method": "arXiv", "status_code": 0, "valid": False, "error": str(exc)}

    # Trường hợp DOI chuẩn -> kiểm chứng qua CrossRef API, fallback doi.org HEAD
    if doi:
        cr_url = f"https://api.crossref.org/works/{doi}"
        try:
            r = client.get(cr_url, timeout=20.0)
            if r.status_code == 200:
                return {"key": entry["key"], "doi": doi, "method": "CrossRef", "status_code": 200, "valid": True}
        except Exception:
            pass

        doi_url = f"https://doi.org/{doi}"
        try:
            r = client.head(doi_url, timeout=20.0)
            ok = r.status_code in (200, 301, 302, 303, 403)  # 403 từ publisher firewall sau khi resolve DOI hợp lệ
            return {"key": entry["key"], "doi": doi, "method": "doi.org", "status_code": r.status_code, "valid": ok}
        except Exception as exc:
            return {"key": entry["key"], "doi": doi, "method": "doi.org", "status_code": 0, "valid": False, "error": str(exc)}

    return {"key": entry["key"], "doi": "", "method": "none", "status_code": 0, "valid": False, "error": "Missing DOI"}


def main() -> int:
    if not BIB_PATH.exists():
        print(f"[LỖI] Không tìm thấy {BIB_PATH}")
        return 1

    entries = parse_bib_entries(BIB_PATH.read_text(encoding="utf-8"))
    print(f"[INFO] Đang kiểm chứng {len(entries)} mục trích dẫn trong {BIB_PATH.name}...\n")

    results = []
    with httpx.Client(headers={"User-Agent": USER_AGENT}, follow_redirects=True) as client:
        for e in entries:
            res = verify_entry(client, e)
            results.append(res)
            status_tag = "PASS" if res["valid"] else "FAIL"
            print(f"  [{status_tag}] {res['key']:<26} | {res['method']:<8} ({res['status_code']}) | {res['doi']}")
            time.sleep(0.15)

    passed = sum(1 for r in results if r["valid"])
    total = len(results)
    summary = {
        "total_entries": total,
        "valid_entries": passed,
        "validity_rate": round(passed / total * 100, 2) if total else 0.0,
        "results": results,
    }
    REPORT_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n=== KẾT QUẢ KIỂM CHỨNG DOI: {passed}/{total} ({summary['validity_rate']}%) ===")
    return 0 if passed == total and total > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
