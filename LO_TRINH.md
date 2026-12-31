# Lộ Trình Triển Khai Đề Tài ĐT-08 (27/12/2026 – 14/01/2027)

- **Đề tài:** `ĐT-08` — *Information Retrieval & RAG: Xây dựng Hệ thống Hybrid RAG Kết hợp Đồ thị Kiến thức Chương trình Toán THCS Hỗ trợ Giải thích và Sinh Gợi ý*
- **Sinh viên thực hiện (Cá nhân):** Đặng Quốc Tuấn — MSV: `24001714`
- **Hạn nộp bắt buộc:** `23:59 - 14/01/2027` (Cấp độ 1 — Chuẩn Hoàn thành Học phần)
- **Mục tiêu bàn giao (05 sản phẩm bắt buộc):**
  1. `Literature_Review_DT-08_24001714.pdf`
  2. `ref.bib` (BibTeX chuẩn hóa, **100% có DOI hoặc link arXiv/nhà xuất bản chính thức đã xác thực tự động**)
  3. `Technical_Report_DT-08_24001714.pdf` (Cấu trúc 6 chương chuẩn)
  4. `code_DT-08_24001714.zip` (Mã nguồn sạch + `requirements.txt` + `README.md` + unit-test)
  5. `Slides_DT-08_24001714.pdf` (Bài trình bày bảo vệ)

---

## Chặng 0: Khởi Tạo Dự Án & Môi Trường (27/12/2026)

- [x] Đọc và phân tích toàn bộ yêu cầu chung và đặc tả ĐT-08 trong `docs/Task.pdf`.
- [x] Kiểm tra bảng Google Sheet phân công của giảng viên.
- [x] Kiểm tra cấu hình máy cục bộ (`Python 3.13.14`, `RTX 3050 4GB`, `Git`).
- [x] Chốt phương án thực hiện: Làm cá nhân toàn bộ ĐT-08, dùng **Gemini API**, xuất báo cáo/slide bằng **LaTeX trên Overleaf**, tự xây dựng `turn_graph.py` mô phỏng chuẩn.
- [x] Tạo 3 file quản trị cốt lõi: `AGENT.md`, `LO_TRINH.md`, `TIEN_DO.md`.
- [x] Khởi tạo cấu trúc thư mục dự án (`src/`, `data/prisma/`, `scripts/`, `tests/`, `deliverables/`), tạo môi trường ảo `.venv`, cài thư viện cốt lõi (`pydantic`, `google-genai`, `networkx`, `rank-bm25`, `langgraph`, `httpx`, `pytest`, `matplotlib`...), tạo `requirements.txt`, `.env.example`, `.env`, `.gitignore`, `README.md`, `scripts/test_gemini_api.py`.
- [x] Người dùng điền `GEMINI_API_KEY` vào file `.env` cục bộ và chạy `.\.venv\Scripts\python.exe scripts\test_gemini_api.py` kiểm tra kết nối API thành công (`gemini-3.5-flash-lite`).

---

## Chặng 1: Tổng Quan Tài Liệu PRISMA 2020 & Chuẩn Hóa `ref.bib` (28/12 – 30/12/2026) — ✅ HOÀN THÀNH (27/12/2026)

- [x] **Bước 1.1 — Thiết kế khung PRISMA 2020:**
  - Xây dựng câu hỏi nghiên cứu `RQ1–RQ3` theo khung **PICOC** về: *Hybrid Retrieval (Sparse + Dense)*, *Knowledge Graph-Augmented RAG*, và *Prerequisite-Aware Tutoring* giai đoạn **2021–2026** (`data/prisma/protocol.md`).
  - Chuẩn hóa chuỗi truy vấn: `("retrieval-augmented generation" OR "hybrid retrieval" OR "graph RAG") AND ("curriculum" OR "textbook" OR "math tutoring" OR "prerequisite graph")`.
  - Xác định rõ tiêu chí chọn (`IC1–IC4`) và tiêu chí loại (`EC1–EC4`).
- [x] **Bước 1.2 — Thu thập & sàng lọc tài liệu thật (Chống ảo giác trích dẫn):**
  - Chạy `scripts/prisma_fetch.py` truy vấn tự động OpenAlex (140), CrossRef (120), arXiv (104) → 364 bản ghi thô.
  - Chạy `scripts/prisma_screen_and_bib.py` sàng lọc 4 bước PRISMA 2020 (`364 → 319 duy nhất → 200 Eligibility → 18 bài CSDL cân bằng 6+6+6 theo 3 trụ cột + 10 bài nền tảng/benchmark = 28 bài`), lưu log `data/prisma/screening_log.csv` và `data/prisma/prisma_counts.json`.
- [x] **Bước 1.3 — Xuất & kiểm chứng `ref.bib`:**
  - Xuất `deliverables/ref.bib` gồm 28 mục chuẩn BibTeX.
  - Chạy `scripts/verify_bib.py` đối chiếu trực tiếp CrossRef / arXiv API: **28/28 (100%) DOI/arXiv hợp lệ**.
- [x] **Bước 1.4 — Soạn Báo cáo Tổng quan (`Literature_Review_DT-08_24001714`):**
  - Vẽ lưu đồ PRISMA 2020 4 bước bằng `scripts/plot_prisma.py` từ số liệu thật.
  - Hoàn thiện `deliverables/literature_review_tex/main.tex` (PICOC, lưu đồ PRISMA, bảng đối chiếu 3 trụ cột, Narrative Review về khoảng cách kiến thức tiên quyết lớp 6–7 trong Toán THCS).
  - Đã biên dịch kiểm duyệt trên Overleaf: **không có lỗi, đủ 28 mục tài liệu tham khảo**.

---

## Chặng 2: Dữ Liệu Thẻ Tri Thức & Đồ Thị Kiến Thức Tiên Quyết (31/12/2026 – 03/01/2027) — ✅ HOÀN THÀNH (31/12/2026)

- [x] **Bước 2.1 — Chốt Schema giao ước trung gian (Pydantic):**
  - Định nghĩa đầy đủ schema trong `src/schemas.py` (`KnowledgeCard`, `KnowledgeCardDataset`, `CurriculumRAGInput`, `RetrievedChunk`, `PrerequisiteConcept`, `CurriculumRAGOutput`, `AgentState`) tuân thủ **Điều khoản I & II** của Hiến pháp Hệ thống và đặc tả `docs/Task.pdf`.
  - Xác thực tự động bằng `tests/test_schemas.py` (13/13 unit-test vượt qua, gồm `extra="forbid"`, `allow_inf_nan=False`, kiểm khớp `domain` với `skill_id` và LangGraph reducer `Annotated[list[str], operator.add]`).
- [x] **Bước 2.2 — Khởi tạo `data/knowledge_cards.json`:**
  - Xây dựng `scripts/generate_cards.py` theo khung 56 kỹ năng Toán THCS (GDPT 2018: 16 nền tảng Lớp 6–7 + 20 trọng tâm Lớp 8 + 20 trọng tâm Lớp 9), gọi Gemini `gemini-3.5-flash-lite` Structured Output có checkpoint/cache từng batch tại `.cache/knowledge_cards/` và retry backoff tự động.
  - Xuất **96 Thẻ Tri thức Nguyên tử** (40 `worked_example`, 22 `theorem`, 19 `formula`, 12 `definition`, 3 `identity`; Lớp 6: 4, Lớp 7: 12, Lớp 8: 40, Lớp 9: 40), đã qua phản biện chéo bằng subagent & vá toàn bộ lỗi Toán/LaTeX/GDPT 2018/từ khóa tiếng Anh, kiểm chứng bởi `tests/test_cards_quality.py`.
- [x] **Bước 2.3 — Xây dựng Đồ thị Tiên quyết `data/vn_math_kg.graphml`:**
  - Cài đặt `src/kg_builder.py` dựng đồ thị có hướng NetworkX DAG (`56 nút`, `92 cạnh PREREQUISITE_OF`, mật độ `0.0299`, chuỗi tiên quyết sâu nhất `15 nút`, 0 nút nền tảng ngõ cụt) kèm hàm duyệt BFS tiên quyết 1–2 bước (`get_prerequisites_within_hops` hỗ trợ `max_results`) và `get_skill_chunk_ids`.
  - Kiểm chứng tự động qua `tests/test_kg.py` (9/9 test vượt qua, tổng **26/26 pytest**): không chu trình, không self-loop, đúng thứ tự sư phạm (`grade(u) <= grade(v)`), round-trip GraphML, 100% kỹ năng Lớp 9 truy vết được về nền tảng Lớp 6–7.
  - Xuất hình minh họa nhánh đồ thị Đại số liền mạch không nút cô lập (`scripts/plot_kg_subgraph.py` → `deliverables/figures/kg_subgraph.pdf` & `.png`) sẵn sàng cho Báo cáo 6 chương & Slide Beamer.

---

## Chặng 3: Lõi Hybrid Graph-RAG, Tích Hợp `turn_graph.py` & Thực Nghiệm RAGAS (04/01 – 08/01/2027)

- [ ] **Bước 3.1 — Cài đặt lõi truy xuất (`src/retriever_api.py`):**
  - **Baseline 1 — Sparse (BM25):** Tiền xử lý tiếng Việt + `rank_bm25` trên kho thẻ tri thức.
  - **Baseline 2 — Dense:** Dùng mô hình embedding đa ngữ chạy cục bộ trên RTX 3050 (VD: `intfloat/multilingual-e5-small` hoặc `BAAI/bge-m3` / `paraphrase-multilingual-MiniLM-L12-v2`) + vector index (FAISS / NumPy cosine).
  - **Proposed — Hybrid Graph-RAG:** Kết hợp BM25 + Dense bằng **Reciprocal Rank Fusion (RRF)** + thuật toán mở rộng đồ thị tiên quyết 1–2 bước (BFS/traversal theo cạnh `PREREQUISITE_OF` trên `vn_math_kg.graphml`).
- [ ] **Bước 3.2 — Đóng gói Tool `curriculum_rag_retriever` & tích hợp `turn_graph.py`:**
  - Cài đặt đúng Pydantic Input/Output Contract theo `Task.pdf`:
    - Input: `query: str`, `skill_id: str`, `mode: Literal["remediate_step", "attempt_switch", "concept_lookup"]`, `include_prerequisites: bool = True`.
    - Output: `retrieved_chunks: list[{chunk_id, title, content, curriculum_ref, relevance_score}]`, `prerequisite_concepts: list[{skill_id, title, summary}]`.
  - Xây dựng mô phỏng luồng đồ thị `src/turn_graph.py` (LangGraph `StateGraph` + `AgentState`) gắn trực tiếp `curriculum_rag_retriever` vào nhánh `remediate_step` và `attempt_switch`.
  - Viết bộ `pytest` unit-test phủ: validate Pydantic, 3 chế độ `mode`, bật/tắt `include_prerequisites`, truy vấn biên/ngoài miền, và chạy thông suốt end-to-end trên `turn_graph.py`.
- [ ] **Bước 3.3 — Sinh 150 câu truy vấn kiểm thử theo Hiến pháp:**
  - Dùng Gemini API sinh tự động **150 câu hỏi truy vấn của học sinh** gắn trực tiếp với `chunk_id` / `skill_id` (chia đều các tình huống: hổng kiến thức tiên quyết, hỏi công thức, sửa bước sai `remediate_step`, chuyển dạng bài `attempt_switch`).
  - Rà soát thủ công 20–30 câu đại diện để đảm bảo tính tự nhiên và chuẩn nhãn ground-truth.
- [ ] **Bước 3.4 — Chạy Thực nghiệm Đối sánh & Xuất `data/ragas_eval.json`:**
  - So sánh 3 kiến trúc trên 150 câu truy vấn: **Sparse (BM25)** vs. **Dense** vs. **Hybrid Graph-RAG**.
  - Đo cả 2 nhóm chỉ số:
    - **IR Metrics (tất định):** Recall@k, MRR@k, nDCG@k, Prerequisite Coverage Rate, Latency (ms).
    - **RAGAS Metrics (LLM-evaluated):** Context Precision, Context Recall, Faithfulness, Answer Relevancy.
  - Phân tích lỗi định tính (case study minh họa tình huống học sinh lớp 8–9 hổng kiến thức lớp 6–7 mà Sparse/Dense bỏ sót nhưng Hybrid Graph-RAG truy xuất đúng).
  - Vẽ biểu đồ kết quả sắc nét (PDF/PNG) nhúng vào báo cáo & slide.

---

## Chặng 4: Báo Cáo 6 Chương, Slide Bảo Vệ & Đóng Gói Nộp Bài (09/01 – 14/01/2027)

- [ ] **Bước 4.1 — Viết Báo cáo Tổng kết (`Technical_Report_DT-08_24001714` — LaTeX):**
  - Chương 1 — Giới thiệu (Introduction)
  - Chương 2 — Tổng quan tài liệu (Related Work — kế thừa PRISMA 2020)
  - Chương 3 — Kiến thức nền tảng (Preliminaries / Background: BM25, Dense Embedding, RRF, Knowledge Graph, RAGAS, LangGraph)
  - Chương 4 — Phương pháp đề xuất & Thiết kế công cụ (Methodology & Tool Integration: Hiến pháp sinh dữ liệu, `vn_math_kg.graphml`, thuật toán Hybrid Graph-RAG, Pydantic Schema & tích hợp `turn_graph.py`)
  - Chương 5 — Thực nghiệm & Đánh giá (Experiments & Evaluation: thiết lập, bảng kết quả định lượng, biểu đồ, phân tích định tính)
  - Chương 6 — Kết luận & Hướng phát triển (Conclusion & Future Work — lộ trình Cấp độ 2)
- [ ] **Bước 4.2 — Tạo Bài trình bày (`Slides_DT-08_24001714` — LaTeX Beamer):**
  - Cô đọng 12–16 slide: Động lực → PRISMA 2020 → Kiến trúc Hybrid Graph-RAG & `turn_graph.py` → Demo Input/Output Tool → Kết quả đối sánh RAGAS → Kết luận.
- [ ] **Bước 4.3 — Biên dịch & kiểm duyệt trên Overleaf (12/01 – 13/01/2027):**
  - Biên dịch 3 file PDF trên Overleaf, kiểm tra không lỗi font tiếng Việt, không lỗi công thức LaTeX, không trích dẫn `[?]`.
- [ ] **Bước 4.4 — Đóng gói & Nghiệm thu cuối cùng (13/01 – 14/01/2027):**
  - Dọn sạch mã nguồn, hoàn thiện `README.md` (hướng dẫn cài đặt & chạy thử từng bước) và `requirements.txt`.
  - Chạy lại toàn bộ `pytest` + script kiểm chứng DOI trên `ref.bib`.
  - Nén `code_DT-08_24001714.zip` (loại bỏ `.venv`, `.env`, `__pycache__`).
  - Kiểm tra đủ 5 sản phẩm đúng quy ước tên file trước `23:59 - 14/01/2027`.
