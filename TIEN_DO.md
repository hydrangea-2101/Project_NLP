# Tiến Độ & Bài Học Dự Án ĐT-08

Tệp này ghi lại chi tiết những gì đã hoàn thành, các quyết định kỹ thuật đã chốt và các bài học rút ra theo từng phiên làm việc.

---

## Trạng Thái Tổng Quan Hiện Tại

- **Cập nhật lần cuối:** `27/12/2026`
- **Chặng hiện tại:** Đã hoàn thành 100% Chặng 0 (Khởi tạo dự án & môi trường) — Sẵn sàng bước sang **Chặng 1 (PRISMA 2020 & `ref.bib`)**
- **Thời gian còn lại đến hạn nộp (`23:59 - 14/01/2027`):** 18 ngày
- **Tiến độ 5 sản phẩm bàn giao:**
  - `Literature_Review_DT-08_24001714.pdf`: Chưa bắt đầu (0%)
  - `ref.bib`: Chưa bắt đầu (0%)
  - `Technical_Report_DT-08_24001714.pdf`: Chưa bắt đầu (0%)
  - `code_DT-08_24001714.zip`: Chưa bắt đầu (0%)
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
1. Bắt đầu **Chặng 1 (28/12 – 30/12/2026)**: Chạy script tìm kiếm & sàng lọc bài báo thật theo quy trình **PRISMA 2020** cho ĐT-08, xuất `deliverables/ref.bib` với **100% DOI/arXiv đã xác thực tự động**, và viết báo cáo `Literature_Review_DT-08_24001714` bằng LaTeX.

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
