# AGENT.md — Tài Liệu Bao Quát Dự Án ĐT-08

> **Hướng dẫn cho AI Agent ở phiên chat mới:**
> Trước khi thực hiện bất kỳ thao tác nào, hãy đọc nhanh 3 file ở thư mục gốc theo thứ tự:
> 1. `AGENT.md` (file này — bối cảnh, ràng buộc, đặc tả kỹ thuật)
> 2. `TIEN_DO.md` (những gì đã làm, đã học và điểm dừng hiện tại)
> 3. `LO_TRINH.md` (checklist từng bước đến hạn nộp `14/01/2027`)
>
> Sau khi hoàn thành một mốc công việc quan trọng, **luôn cập nhật lại `TIEN_DO.md` và đánh dấu checkbox trong `LO_TRINH.md`**.

---

## 1. Thông Tin Chung Về Dự Án

- **Môn học:** Xử lý ngôn ngữ tự nhiên và ứng dụng (Học kỳ I - 2026, ĐH Khoa học Tự nhiên - ĐHQGHN)
- **Giảng viên / TA:** Phạm Ngọc Hải
- **Đề tài:** `ĐT-08` — *Information Retrieval & RAG: Xây dựng Hệ thống Hybrid RAG Kết hợp Đồ thị Kiến thức Chương trình Toán THCS Hỗ trợ Giải thích và Sinh Gợi ý*
- **Sinh viên thực hiện:** Đặng Quốc Tuấn — MSV: `24001714` (**làm cá nhân 1 mình toàn bộ ĐT-08**)
- **Hạn nộp bắt buộc:** `23:59 - 14/01/2027`
- **Phạm vi mục tiêu:** Hoàn thiện xuất sắc **Cấp độ 1 (Chuẩn Hoàn thành Học phần)**; giữ kiến trúc sạch để có thể mở rộng Cấp độ 2 sau môn học.
- **Tài liệu gốc từ giảng viên:** Chỉ có `docs/Task.pdf` và Google Sheet phân công (không có file `turn_graph.py` mẫu → tự xây dựng bản mô phỏng `turn_graph.py` bám sát đặc tả).

---

## 2. Môi Trường & Công Cụ Đã Chốt

- **Thư mục làm việc:** `d:\My_project\Project_NLP`
- **Hệ điều hành / Shell:** Windows — PowerShell 5.1 (không dùng `&&`, dùng `;` và kiểm tra `$LASTEXITCODE`).
- **Python:** `3.13.14` (sử dụng `.venv` cục bộ trong dự án).
- **GPU:** `NVIDIA GeForce RTX 3050 Laptop GPU (4GB VRAM)` — ưu tiên mô hình embedding gọn nhẹ vừa 4GB VRAM (VD: `intfloat/multilingual-e5-small` hoặc `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, fallback CPU nếu cần).
- **LLM API:** **Gemini API** (Google AI Studio, model mặc định đã kiểm chứng hoạt động: `gemini-3.5-flash-lite`), cấu hình qua biến môi trường `GEMINI_API_KEY` trong file `.env` (**không bao giờ commit `.env` hoặc lộ key**).
- **Báo cáo & Slide:** Viết bằng **LaTeX** (`.tex` + `ref.bib`) tương thích tốt tiếng Việt để người dùng tải lên **Overleaf** biên dịch ra PDF.

---

## 3. Các Ràng Buộc Bắt Buộc Từ `docs/Task.pdf`

### 3.1. PRISMA 2020 & Chống Ảo Giác Trích Dẫn (`ref.bib`)
- Tuân thủ nghiêm ngặt quy trình **PRISMA 2020** (PICOC, RQ1–RQ3, chuỗi truy vấn, tiêu chí chọn/loại, lưu đồ sàng lọc 4 bước).
- Chuỗi truy vấn chuẩn của ĐT-08 (giai đoạn 2021–2026):
  `("retrieval-augmented generation" OR "hybrid retrieval" OR "graph RAG") AND ("curriculum" OR "textbook" OR "math tutoring" OR "prerequisite graph")`
- Nguồn mục tiêu: ACM SIGIR, ACL Anthology, IEEE Xplore, Scopus (và arXiv cho tiền ấn phẩm/hội nghị chưa có DOI).
- **Quy tắc sống còn cho `ref.bib`:** Tuyệt đối **KHÔNG** tự bịa hoặc gõ trích dẫn từ trí nhớ. Mọi mục trong `ref.bib` phải được lấy từ nguồn thật (CrossRef, OpenAlex, Semantic Scholar, arXiv) và **kiểm chứng tự động 100% có `doi` chính xác** (hoặc URL định danh chính thức từ arXiv/nhà xuất bản).

### 3.2. Hiến Pháp Khởi Tạo Dữ Liệu (Áp dụng cho ĐT-08)
- **Điều khoản I (Phạm vi Chương trình & Ngôn ngữ):**
  - Nội dung Toán THCS (GDPT 2018), Cấp độ 1 tập trung **Toán Lớp 8 & Lớp 9** kèm các nút kiến thức nền tảng tiên quyết từ **Lớp 6–7**.
  - Văn phong tiếng Việt tự nhiên, công thức toán dùng chuẩn LaTeX (`$...$`), đại lượng thực tế dương/nguyên dương hợp lý.
- **Điều khoản II (Chuẩn Định danh Kỹ năng):**
  - Mọi thẻ tri thức gắn mã `skill_id` theo quy ước `snake_case` phân cấp `<lĩnh_vực>.<chủ_đề_nhỏ>` (VD: `algebra.linear_eq_brackets`, `algebra.quadratic_formula`, `geometry.triangle_congruence`).
  - Gắn quan hệ tiên quyết tường minh `PREREQUISITE_OF` đúng logic sư phạm (Lớp 6–7 → Lớp 8 → Lớp 9, không chu trình).

### 3.3. Đặc Tả Tool `curriculum_rag_retriever` (Pydantic Contract)
- **Input Contract (`CurriculumRAGInput`):**
  - `query: str`
  - `skill_id: str`
  - `mode: Literal["remediate_step", "attempt_switch", "concept_lookup"]`
  - `include_prerequisites: bool = True`
- **Output Contract (`CurriculumRAGOutput`):**
  - `retrieved_chunks: list[RetrievedChunk]` với mỗi phần tử gồm `{chunk_id, title, content, curriculum_ref, relevance_score}`
  - `prerequisite_concepts: list[PrerequisiteConcept]` với mỗi phần tử gồm `{skill_id, title, summary}`
- **Điểm tích hợp `turn_graph.py`:** Gắn trực tiếp vào nhánh `remediate_step` và `attempt_switch` của Tutor Orchestrator.

### 3.4. Chuỗi 4 Tệp Trung Gian Bắt Buộc
1. `data/knowledge_cards.json` — Bộ Thẻ Tri thức Nguyên tử (Định nghĩa, Định lý, Hằng đẳng thức, Công thức, Ví dụ mẫu) theo Hiến pháp Điều khoản I & II.
2. `data/vn_math_kg.graphml` — Đồ thị Kiến thức Tiên quyết (`NetworkX`, DAG có cạnh `PREREQUISITE_OF`).
3. `src/retriever_api.py` — Lõi Hybrid Retrieval (BM25 + Dense + RRF + mở rộng đồ thị tiên quyết 1–2 bước) và wrapper Tool `curriculum_rag_retriever`.
4. `data/ragas_eval.json` — Kết quả đối sánh **Sparse (BM25) vs. Dense vs. Hybrid Graph-RAG** trên **150 câu truy vấn RAGAS**.

---

## 4. Kiến Trúc Thư Mục Mục Tiêu

```text
d:\My_project\Project_NLP\
├── AGENT.md                  # Tài liệu bao quát dự án (file này)
├── LO_TRINH.md               # Lộ trình chi tiết & checklist đến 14/01/2027
├── TIEN_DO.md                # Nhật ký tiến độ & bài học qua các phiên
├── README.md                 # Hướng dẫn cài đặt & chạy thử (để nộp trong code zip)
├── requirements.txt          # Danh sách thư viện Python
├── .env.example              # Mẫu cấu hình GEMINI_API_KEY
├── .gitignore                # Loại trừ .env, .venv, __pycache__, cache
├── docs/
│   └── Task.pdf              # Đề bài gốc của giảng viên
├── data/
│   ├── prisma/               # Dữ liệu tìm kiếm, bảng sàng lọc PRISMA 2020
│   ├── knowledge_cards.json  # Tệp trung gian 1
│   ├── vn_math_kg.graphml    # Tệp trung gian 2
│   ├── ragas_queries_150.json# Bộ 150 câu truy vấn kiểm thử
│   └── ragas_eval.json       # Tệp trung gian 4 (kết quả đánh giá)
├── src/
│   ├── schemas.py            # Toàn bộ Pydantic Contracts (Card, Input/Output Tool, State)
│   ├── kg_builder.py         # Xây dựng & kiểm chứng DAG vn_math_kg.graphml
│   ├── retriever_api.py      # Tệp trung gian 3: BM25, Dense, RRF, Graph-RAG
│   ├── tool.py               # Đóng gói curriculum_rag_retriever
│   └── turn_graph.py         # Mô phỏng luồng đồ thị LangGraph (remediate_step, attempt_switch)
├── scripts/
│   ├── prisma_fetch_verify.py# Truy vấn bài báo thật & kiểm chứng 100% DOI cho ref.bib
│   ├── generate_cards.py     # Sinh knowledge_cards.json theo Hiến pháp qua Gemini API
│   ├── generate_queries.py   # Sinh 150 câu truy vấn RAGAS gắn thẻ tri thức
│   ├── run_benchmark.py      # Chạy đối sánh Sparse vs. Dense vs. Hybrid Graph-RAG
│   └── plot_figures.py       # Vẽ lưu đồ PRISMA, biểu đồ kết quả & trích đoạn KG
├── tests/
│   ├── test_kg.py            # Kiểm chứng DAG, không chu trình, độ phủ kỹ năng
│   ├── test_retriever.py     # Kiểm chứng BM25, Dense, Hybrid Graph-RAG
│   └── test_turn_graph.py    # Unit-test Pydantic Contract & tích hợp turn_graph.py
└── deliverables/
    ├── ref.bib
    ├── literature_review_tex/# Nguồn LaTeX cho Literature_Review_DT-08_24001714.pdf
    ├── technical_report_tex/ # Nguồn LaTeX 6 chương cho Technical_Report_DT-08_24001714.pdf
    └── slides_tex/           # Nguồn LaTeX Beamer cho Slides_DT-08_24001714.pdf
```

---

## 5. Danh Mục 05 Sản Phẩm Bàn Giao Bắt Buộc

Tất cả đặt tên theo đúng quy ước `<Mã ĐT>_<MSV>` là `DT-08_24001714`:
1. `Literature_Review_DT-08_24001714.pdf` — Báo cáo Tổng quan PRISMA 2020 + Narrative Review.
2. `ref.bib` — Danh mục tài liệu tham khảo BibTeX chuẩn, 100% DOI/arXiv hợp lệ.
3. `Technical_Report_DT-08_24001714.pdf` — Báo cáo Tổng kết 6 chương (Intro, Related Work, Preliminaries, Methodology & Tool Integration, Experiments & Evaluation, Conclusion & Future Work).
4. `code_DT-08_24001714.zip` — Mã nguồn sạch + `requirements.txt` + `README.md` + unit-test.
5. `Slides_DT-08_24001714.pdf` — Bài trình bày bảo vệ.

---

## 6. Nguyên Tắc Phối Hợp Cho Agent

1. **Tính xác thực tuyệt đối:** Không bịa số liệu thực nghiệm, không bịa kết quả RAGAS, không bịa DOI. Mọi con số đưa vào báo cáo phải lấy từ output thực tế trong `data/`.
2. **Bảo mật:** Không bao giờ in hoặc commit `GEMINI_API_KEY`.
3. **Tối ưu chi phí & tốc độ:** Lưu cache kết quả gọi Gemini API xuống file (checkpoint từng batch) để tránh tốn quota nếu cần chạy lại.
4. **Tính liên tục giữa các phiên:** Cuối mỗi phiên làm việc hoặc sau mỗi bước lớn, cập nhật `TIEN_DO.md` và `LO_TRINH.md`.
