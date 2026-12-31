# Tiến Độ & Bài Học Dự Án ĐT-08

Tệp này ghi lại chi tiết những gì đã hoàn thành, các quyết định kỹ thuật đã chốt và các bài học rút ra theo từng phiên làm việc.

---

## Trạng Thái Tổng Quan Hiện Tại

- **Cập nhật lần cuối:** `31/12/2026`
- **Chặng hiện tại:** Đã hoàn thành 100% **Chặng 0, Chặng 1 và Chặng 2** (vượt tiến độ 3 ngày!) — Sẵn sàng bước sang **Chặng 3 (Lõi Hybrid Graph-RAG, `turn_graph.py` & Thực nghiệm RAGAS)**
- **Thời gian còn lại đến hạn nộp (`23:59 - 14/01/2027`):** 14 ngày
- **Tiến độ 5 sản phẩm bàn giao:**
  - `Literature_Review_DT-08_24001714.pdf`: **Hoàn thành 100%** (đã biên dịch không lỗi trên Overleaf, đủ 28/28 trích dẫn)
  - `ref.bib`: **Hoàn thành 100%** (28/28 DOI/arXiv kiểm chứng sống 100% qua CrossRef/arXiv)
  - `Technical_Report_DT-08_24001714.pdf`: Đang chuẩn bị (15% — Chương 2 có sẵn từ Chặng 1, đã có hình nhánh đồ thị `deliverables/figures/kg_subgraph.pdf`)
  - `code_DT-08_24001714.zip`: Đang triển khai (55% — đã xong PRISMA scripts, `src/schemas.py`, `data/knowledge_cards.json`, `src/kg_builder.py`, `data/vn_math_kg.graphml`, 26/26 pytest sau phản biện chéo)
  - `Slides_DT-08_24001714.pdf`: Chưa bắt đầu (0%)

---

## Nhật Ký Phiên Làm Việc

### Phiên 1 — 27/12/2026: Phân tích yêu cầu, khảo sát tài nguyên & chốt kiến trúc

#### 1. Những việc đã hoàn thành
- Đọc toàn bộ 18 trang của `docs/Task.pdf` và trích xuất đầy đủ yêu cầu chung (PRISMA 2020, xác thực DOI cho `ref.bib`, 5 Điều khoản Hiến pháp Hệ thống, lộ trình 2 cấp độ, 5 sản phẩm bàn giao) cùng đặc tả riêng của **ĐT-08** (trang 9–10).
- Kiểm tra trực tiếp Google Sheet của giảng viên (`Đề tài nghiên cứu AI Tutor gửi sinh viên chọn` — 3 tab: `Chủ đề sinh viên chọn`, `ĐTNC cho SV chọn`, `Task giao sinh viên`).
- Xác nhận từ người dùng:
  - Thực hiện **cá nhân (1 mình)** toàn bộ đề tài ĐT-08 (`Đặng Quốc Tuấn - 24001714`).
  - Giảng viên **không cung cấp thêm file nào** ngoài Google Sheet và `docs/Task.pdf` (không có sẵn `turn_graph.py` mẫu).
  - Sử dụng **Gemini API** (Google AI Studio) cho các bước cần LLM (sinh thẻ tri thức, sinh 150 câu truy vấn, chấm RAGAS).
  - Sử dụng **LaTeX trên Overleaf** để biên dịch 3 file PDF báo cáo và slide.
- Kiểm tra môi trường máy cục bộ:
  - OS: Windows (PowerShell 5.1)
  - Python: `3.13.14`
  - GPU: `NVIDIA GeForce RTX 3050 Laptop GPU (4096 MiB VRAM)`
  - Git: `2.55.0.windows.2`
  - LaTeX cục bộ (`xelatex`): Chưa cài (phù hợp với lựa chọn dùng Overleaf).
- Khởi tạo 3 file quản trị dự án: `AGENT.md`, `LO_TRINH.md`, `TIEN_DO.md`.
- Hoàn thành dựng khung **Chặng 0**:
  - Tạo toàn bộ cây thư mục: `data/prisma/`, `src/`, `scripts/`, `tests/`, `deliverables/{literature_review_tex,technical_report_tex,slides_tex}/`.
  - Tạo các file cấu hình & nền tảng: `.gitignore`, `.env.example`, `.env`, `requirements.txt`, `README.md`, `src/__init__.py`, `scripts/test_gemini_api.py`.
  - Khởi tạo môi trường ảo `.venv` (Python 3.13.14) và cài thành công toàn bộ gói cốt lõi (`pydantic`, `python-dotenv`, `google-genai`, `networkx`, `rank-bm25`, `numpy`, `scipy`, `langgraph`, `httpx`, `requests`, `matplotlib`, `tqdm`, `pytest`). Lưu ý: `sentence-transformers` (kèm PyTorch) sẽ cài ở Chặng 3 để tiết kiệm thời gian khởi động.
  - Kiểm tra thành công kết nối **Gemini API** với model `gemini-3.5-flash-lite` qua `scripts/test_gemini_api.py`.

#### 2. Những điều đã học & lưu ý quan trọng rút ra
- **Triết lý chấm điểm của giảng viên (từ tab `Task giao sinh viên`):** Thầy chủ trương giảm gánh nặng làm dataset thủ công; khuyến khích tận dụng SGK Toán 6–9 + LLM sinh dữ liệu có kiểm soát, và **trọng tâm cốt lõi là xây dựng được 1 tool `curriculum_rag_retriever` chạy được ngay (plug-and-play)** để Tutor Agent gọi tại nhánh `remediate_step` và `attempt_switch` trên `turn_graph.py`.
- **Chống ảo giác trích dẫn (rất nghiêm ngặt):** Hệ thống chấm điểm sẽ **tự động đối chiếu trường `doi` (hoặc link arXiv/nhà xuất bản chính thức)** trong `ref.bib`. Tuyệt đối không tự viết trích dẫn từ trí nhớ của LLM; bắt buộc lấy metadata từ API học thuật thật (CrossRef / Semantic Scholar / OpenAlex / arXiv) và chạy script kiểm chứng URL/DOI.
- **Lợi thế phần cứng cục bộ:** Máy có RTX 3050 (4GB VRAM) nên có thể chạy các mô hình dense embedding đa ngữ gọn nhẹ (như `intfloat/multilingual-e5-small` hoặc `paraphrase-multilingual-MiniLM-L12-v2`) trực tiếp tại máy, vừa miễn phí vừa nhanh khi đánh giá lặp nhiều lần. Lưu ý chọn model vừa VRAM 4GB (tránh model quá nặng gây OOM).
- **Quản trị khi làm 1 mình:** Dù đề tài thiết kế cho nhóm 8 người chia 4 tiểu nhóm, việc làm 1 mình theo đúng chuỗi giao ước 4 tệp trung gian (`knowledge_cards.json` → `vn_math_kg.graphml` → `retriever_api.py` → `ragas_eval.json`) giúp kiểm soát chất lượng đồng nhất và dễ viết unit-test từng tầng.

- **Model Gemini mặc định:** `gemini-2.5-flash` đã ngừng cấp cho người dùng mới (404 NOT_FOUND); đã chuyển sang `gemini-3.5-flash-lite` trong `.env` và `.env.example`, hoạt động ổn định và trả về công thức LaTeX tiếng Việt chuẩn.

#### 3. Việc cần làm tiếp theo ngay phiên tới
1. Bắt đầu **Chặng 2 (Dữ liệu Thẻ Tri thức & Đồ thị Kiến thức Tiên quyết)**:
   - Chốt Pydantic Schema (`src/schemas.py`) cho `knowledge_cards.json` và `curriculum_rag_retriever`.
   - Viết & chạy pipeline sinh `data/knowledge_cards.json` (Toán Lớp 8–9 + nút nền tảng tiên quyết Lớp 6–7 theo Hiến pháp Điều khoản I & II qua `gemini-3.5-flash-lite`).
   - Dựng & kiểm chứng đồ thị DAG `data/vn_math_kg.graphml` (NetworkX, cạnh `PREREQUISITE_OF`, không chu trình).

---

### Phiên 2 — 27/12/2026: Hoàn thiện toàn bộ Chặng 1 (PRISMA 2020, `ref.bib` 100% DOI & Báo cáo Tổng quan LaTeX)

#### 1. Những việc đã hoàn thành
- Khởi tạo kho Git và đẩy Chặng 0 lên `https://github.com/hydrangea-2101/Project_NLP` (commit `1551540`).
- **Commit 1 (`3b7574a`):** Viết `data/prisma/protocol.md` (PICOC, RQ1–RQ3, IC1–IC4, EC1–EC4) và chạy `scripts/prisma_fetch.py` thu thập 364 bản ghi thật (OpenAlex: 140, CrossRef: 120, arXiv: 104).
- **Commit 2 (`543cd65`):** Chạy `scripts/prisma_screen_and_bib.py` sàng lọc 4 bước PRISMA 2020 (`364 → 319 → 200 → 18 bài CSDL cân bằng 6+6+6 + 10 bài nền tảng = 28 bài`), xuất `deliverables/ref.bib` và xác thực **28/28 (100%)** DOI/arXiv hợp lệ bằng `scripts/verify_bib.py`.
- **Commit 3 (`dd077a8`):** Vẽ lưu đồ PRISMA 2020 chuẩn từ số liệu thật (`scripts/plot_prisma.py`) và hoàn thiện `deliverables/literature_review_tex/main.tex` (khớp 28/28 trích dẫn với `ref.bib`).
- Người dùng đã tải gói `deliverables/literature_review_overleaf.zip` lên Overleaf biên dịch kiểm duyệt thành công: **0 lỗi, hiển thị đẹp, đủ 28 mục tài liệu tham khảo**.

#### 2. Những điều đã học & kinh nghiệm rút ra
- **Kiểm tra tiêu đề thật khi snowballing:** Một mã arXiv nhớ tay ban đầu (`1504.07257`) hóa ra thuộc bài toán đại số không liên quan; nhờ đối chiếu tiêu đề thật trực tiếp từ API đã phát hiện ngay và thay bằng bài đúng chuẩn về Prerequisite-Aware Learning Path (`arXiv:2611.09345`).
- **Chuẩn hóa hoa/thường `arXiv` DOI:** OpenAlex trả về `10.48550/arxiv.*` (chữ thường), cần chuẩn hóa regex không phân biệt hoa/thường khi parse và xuất `10.48550/arXiv.*` trong BibTeX.
- **Kỹ thuật LaTeX tiếng Việt trên Overleaf:** Bộ `inputenc[utf8]` + `fontenc[T5]` + `babel[vietnamese]` biên dịch mượt ngay bằng `pdfLaTeX` mặc định của Overleaf (nhớ escape ký tự `\&` trong các ô bảng `tabularx`).

#### 3. Việc cần làm tiếp theo
- Bắt đầu **Chặng 2**: Xây dựng `src/schemas.py`, `data/knowledge_cards.json` và đồ thị tiên quyết DAG `data/vn_math_kg.graphml`.

---

### Phiên 3 — 31/12/2026: Hoàn thiện toàn bộ Chặng 2 (Pydantic Contracts, 96 Thẻ Tri thức & Đồ thị Tiên quyết DAG)

#### 1. Những việc đã hoàn thành
- **Commit 1 (`d3734f8`):** Tạo `src/schemas.py` định nghĩa toàn bộ Pydantic Contracts (`KnowledgeCard`, `KnowledgeCardDataset`, `CurriculumRAGInput`, `RetrievedChunk`, `PrerequisiteConcept`, `CurriculumRAGOutput`, `AgentState`), bổ sung `pytest.ini` (`pythonpath = .`) và `tests/test_schemas.py` (**10/10 unit-test vượt qua**).
- **Commit 2 (`76c0324`):** Tạo `scripts/generate_cards.py` với khung chương trình 56 kỹ năng Toán THCS (GDPT 2018: 16 nền tảng Lớp 6–7 + 20 trọng tâm Lớp 8 + 20 trọng tâm Lớp 9), gọi Gemini API (`gemini-3.5-flash-lite`) Structured Output theo 16 batch có checkpoint/cache tại `.cache/knowledge_cards/` và retry backoff tự động. Xuất và hậu kiểm sạch **`data/knowledge_cards.json`** gồm **96 Thẻ Tri thức Nguyên tử** (`definition`: 12, `formula`: 19, `identity`: 3, `theorem`: 22, `worked_example`: 40; Lớp 6: 4, Lớp 7: 12, Lớp 8: 40, Lớp 9: 40).
- **Commit 3 (`4347b17`):** Tạo `src/kg_builder.py` → xuất **`data/vn_math_kg.graphml`** và `scripts/plot_kg_subgraph.py` xuất hình minh họa nhánh Đại số (`deliverables/figures/kg_subgraph.pdf` & `.png`).
- **Đợt rà soát phản biện chéo bằng 2 subagent (3 commit vá lỗi Cao → Trung bình):**
  - `0245a01` (`fix(schemas)`): thêm `extra="forbid"`, `allow_inf_nan=False`, kiểm khớp `domain` vs `skill_id`, bộ quét LaTeX tuyến tính, LangGraph reducer `Annotated[list[str], operator.add]` cho `AgentState.trace` + mở rộng `tests/test_schemas.py`.
  - `0af6858` (`fix(data)`): vá 7 lỗi Toán/LaTeX/GDPT 2018 mức Cao (`kc_algebra_rational_operations_01`, `kc_algebra_identities_cubes_01`, `kc_algebra_square_root_transform_01`, `kc_geometry_right_triangle_similarity_01`, `kc_geometry_central_inscribed_angles_02`, `kc_geometry_circle_chords_symmetry_02`, `kc_algebra_square_root_rules_01`) cùng các lỗi ĐKXĐ/từ khóa tiếng Anh mức Trung bình; bổ sung hậu kiểm tiếng Việt trần trong `$...$` và tạo `tests/test_cards_quality.py`.
  - `625d373` (`fix(kg)`): thêm `max_results` và `get_skill_chunk_ids`, chuẩn hóa thứ tự Lớp 6 và nối nút nền tảng Lớp 7 (`56 nút, 92 cạnh PREREQUISITE_OF, mật độ 0.0299, 0 nút ngõ cụt`), sửa nút Lớp 8 cô lập trên hình `kg_subgraph`, mở rộng `tests/test_kg.py` → **26/26 pytest vượt qua**.

#### 2. Những điều đã học & kinh nghiệm rút ra
- **Tách biệt cấu trúc đồ thị và sinh nội dung:** Khóa cứng khung `skill_id`, `grade`, `domain`, `prerequisites` trong blueprint rồi giao Gemini Structured Output sinh nội dung tiếng Việt & ví dụ mẫu giúp đảm bảo 100% toàn vẹn tham chiếu, 0 chu trình và đúng logic sư phạm ngay từ lần chạy đầu.
- **Hậu kiểm thực tế sau khi sinh LLM:** Kiểm tra mẫu trực tiếp phát hiện 8/96 thẻ bị Gemini bọc backtick quanh công thức (`` `$...$` `` hoặc `` `expr` ``); đã thêm bộ chuẩn hóa regex `_sanitize_text()` vào `scripts/generate_cards.py` và tái xuất từ cache (0 tốn thêm API quota) đạt 0 backtick thừa và 100% dấu `$` cân bằng.
- **Retry/backoff & Checkpoint:** Gemini API thỉnh thoảng trả `503 UNAVAILABLE` khi cao điểm; cơ chế retry 3 lần kết hợp cache từng batch tại `.cache/knowledge_cards/` giúp hoàn tất trọn vẹn 16 batch chỉ trong ~1 phút 51 giây mà không mất tiến độ.
- **Kiểm duyệt thị giác biểu đồ:** Xem trực tiếp ảnh PNG sau khi vẽ giúp phát hiện nhanh mũi tên đi cắt sau hộp nút và điều chỉnh tọa độ thành 3 làn thông thoáng, sẵn sàng nhúng vào Báo cáo & Slide.

#### 3. Việc cần làm tiếp theo
- Bắt đầu **Chặng 3**: Cài đặt `sentence-transformers` (chạy cục bộ trên RTX 3050 4GB), xây dựng `src/retriever_api.py` (BM25 + Dense + RRF + Graph-RAG 1–2 bước), `src/tool.py` (`curriculum_rag_retriever`), `src/turn_graph.py` (LangGraph `StateGraph`), sinh 150 câu truy vấn RAGAS và chạy đối sánh thực nghiệm `data/ragas_eval.json`.

---

## Mẫu Ghi Chép Cho Các Phiên Tiếp Theo

```markdown
### Phiên X — DD/MM/YYYY: <Tiêu đề ngắn>
#### 1. Những việc đã hoàn thành
- ...
#### 2. Những điều đã học & vấn đề gặp phải (nếu có)
- ...
#### 3. Việc cần làm tiếp theo
- ...
```
