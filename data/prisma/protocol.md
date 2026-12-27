# Quy Trình Tổng Quan Hệ Thống PRISMA 2020 — Đề Tài ĐT-08

- **Đề tài:** ĐT-08 — *Xây dựng Hệ thống Hybrid RAG Kết hợp Đồ thị Kiến thức Chương trình Toán THCS Hỗ trợ Giải thích và Sinh Gợi ý*
- **Sinh viên thực hiện:** Đặng Quốc Tuấn (`24001714`)
- **Giai đoạn khảo sát:** `2021 – 2026`
- **Chuẩn phương pháp:** PRISMA 2020 (*Preferred Reporting Items for Systematic Reviews and Meta-Analyses*)

---

## 1. Khung PICOC

| Thành phần | Định nghĩa cho ĐT-08 |
|---|---|
| **P — Population** | Các hệ thống Gia sư AI (*Intelligent Tutoring Systems / LLM-based Tutors*), hệ thống truy xuất thông tin giáo dục và bài toán hỗ trợ học tập môn Toán (đặc biệt bậc phổ thông/THCS). |
| **I — Intervention** | Truy xuất lai (*Hybrid Retrieval*: Sparse BM25 + Dense Embedding + Reciprocal Rank Fusion) kết hợp Đồ thị Kiến thức (*Knowledge Graph-Augmented RAG / Graph-RAG*) có quan hệ tiên quyết (*Prerequisite Graph*). |
| **C — Comparison** | Truy xuất văn bản thuần túy: Sparse Retrieval (BM25), Dense Retrieval đơn lẻ, hoặc LLM không có truy xuất ngữ cảnh chương trình học (*No-RAG / Standard RAG*). |
| **O — Outcomes** | Độ chính xác truy xuất ngữ cảnh (`Recall@k`, `MRR`, `nDCG`), độ phủ kiến thức tiên quyết (*Prerequisite Coverage*), và chất lượng sinh phản hồi/gợi ý theo khung **RAGAS** (*Context Precision, Context Recall, Faithfulness, Answer Relevancy*). |
| **C — Context** | Bối cảnh chương trình Toán THCS (GDPT 2018 Việt Nam, trọng tâm Lớp 8–9 kèm kiến thức nền tiên quyết Lớp 6–7), nơi học sinh thường gặp lỗ hổng kiến thức lớp dưới khi giải bài tập mới. |

---

## 2. Câu Hỏi Nghiên Cứu (RQ1–RQ3)

- **RQ1 (Hybrid Retrieval trong giáo dục):** Các phương pháp truy xuất lai kết hợp từ khóa (*Sparse/BM25*) và ngữ nghĩa (*Dense Embedding + RRF/Reranking*) cải thiện như thế nào so với truy xuất đơn lẻ khi xử lý truy vấn chứa ký hiệu toán học và thuật ngữ sách giáo khoa?
- **RQ2 (Graph-RAG & Đồ thị Tiên quyết):** Đồ thị kiến thức (*Knowledge Graph*) và quan hệ tiên quyết (*Prerequisite Graph*) được tích hợp vào kiến trúc RAG ra sao để mở rộng ngữ cảnh truy xuất vượt ra ngoài sự tương đồng bề mặt của văn bản?
- **RQ3 (Khoảng trống cho Gia sư AI Toán THCS Việt Nam):** Những hạn chế nào còn tồn tại trong các hệ thống RAG giáo dục hiện nay khi áp dụng vào kịch bản `remediate_step` (sửa lỗi bước giải do hổng kiến thức nền) và `attempt_switch` (chuyển bài tập) cho học sinh THCS Việt Nam, và các bộ dữ liệu chuẩn (như Junyi Academy, MOOCCubeX) đóng vai trò gì trong đối chiếu thiết kế đồ thị?

---

## 3. Chiến Lược Tìm Kiếm & Nguồn Dữ Liệu

### 3.1. Chuỗi truy vấn chuẩn (Boolean Search String)
```text
("retrieval-augmented generation" OR "hybrid retrieval" OR "graph RAG")
AND
("curriculum" OR "textbook" OR "math tutoring" OR "prerequisite graph")
```

### 3.2. Cơ sở dữ liệu mục tiêu & API thu thập tự động (tái lập 100%)
Để đảm bảo tính minh bạch, tái lập và **chống tuyệt đối ảo giác trích dẫn**, việc thu thập được thực hiện tự động qua `scripts/prisma_fetch.py` trên 3 cổng học thuật mở có định danh DOI/arXiv chính thức (bao phủ các hội nghị/tạp chí thuộc **ACM SIGIR, ACL Anthology, IEEE Xplore, Scopus, EDM/AIED** và **arXiv**):
1. **OpenAlex API** (`https://api.openalex.org/works`) — chỉ mục siêu dữ liệu học thuật phủ Scopus, IEEE Xplore, ACM DL, ACL Anthology.
2. **CrossRef API** (`https://api.crossref.org/works`) — cơ quan đăng ký DOI chính thức của các nhà xuất bản (ACM, IEEE, Springer, Elsevier, ACL).
3. **arXiv API** (`http://export.arxiv.org/api/query`) — kho bài báo khoa học tiền ấn phẩm & hội nghị mới nhất (2021–2026) về GraphRAG, Hybrid RAG và Math Tutoring.

Ngoài ra, áp dụng nhánh **Other Methods (Citation / Benchmark Snowballing)** theo đúng chuẩn PRISMA 2020 để bổ sung các công trình nền tảng kinh điển (kể cả trước 2021) phục vụ cài đặt thuật toán và đối chiếu chuẩn: *BM25 (Robertson & Zaragoza, 2009)*, *Reciprocal Rank Fusion (Cormack et al., 2009)*, *RAG (Lewis et al., 2020)*, *Junyi Academy (Chang et al., 2015)*, *MOOCCubeX (Yu et al., 2021)*, *RAGAS (Es et al., 2024)*, *BGE-M3 / Multilingual-E5*.

---

## 4. Tiêu Chí Chọn & Loại (Inclusion / Exclusion Criteria)

### Tiêu chí chọn (Inclusion — IC)
- **IC1 (Thời gian):** Xuất bản trong giai đoạn `2021–2026` (riêng nhánh bài nền tảng/benchmark được ghi nhận tách biệt ở mục *Other methods* trong lưu đồ PRISMA).
- **IC2 (Chủ đề):** Nghiên cứu trực tiếp về ít nhất một trong các trụ cột: *Hybrid Retrieval (Sparse + Dense + RRF)*, *Knowledge Graph-Augmented RAG / GraphRAG*, hoặc *Prerequisite-Aware Tutoring / Curriculum Knowledge Graph*.
- **IC3 (Định danh xác thực):** Có mã **DOI hợp lệ** hoặc đường dẫn **arXiv / nhà xuất bản chính thức** có thể kiểm chứng tự động qua HTTP.
- **IC4 (Ngôn ngữ & đầy đủ thông tin):** Viết bằng tiếng Anh hoặc tiếng Việt, có đủ tiêu đề, tác giả, năm, nguồn xuất bản và tóm tắt (*abstract*).

### Tiêu chí loại (Exclusion — EC)
- **EC1:** Bài báo trùng lặp giữa các nguồn (loại ở bước Deduplication).
- **EC2:** Không liên quan đến truy xuất thông tin, RAG, đồ thị tri thức hoặc giáo dục/toán học (ví dụ: RAG thuần túy cho y sinh, pháp lý, tài chính không có đóng góp chung về kiến trúc Hybrid/Graph-RAG).
- **EC3:** Không phải bài báo khoa học hoàn chỉnh (chỉ có slide, bài blog không định danh, sách tóm tắt mục lục, erratum, hoặc thiếu abstract/DOI xác thực).
- **EC4:** Trùng lặp phiên bản preprint cũ khi đã có bản hội nghị/tạp chí chính thức có DOI (ưu tiên giữ bản chính thức).

---

## 5. Quy Trình Sàng Lọc 4 Bước PRISMA 2020

1. **Identification (Nhận diện):** Thu thập toàn bộ bản ghi từ OpenAlex, CrossRef, arXiv theo chuỗi truy vấn chuẩn; ghi nhận số lượng từng nguồn vào `data/prisma/fetch_summary.json` và khử trùng lặp (theo chuẩn hóa DOI và tiêu đề).
2. **Screening (Sàng lọc tiêu đề & tóm tắt):** Loại bỏ các bản ghi không thỏa mãn `IC1–IC4` hoặc vi phạm `EC2–EC3` dựa trên tiêu đề và tóm tắt.
3. **Eligibility (Đánh giá mức độ phù hợp chi tiết):** Đọc sâu tóm tắt/nội dung phương pháp, phân loại theo 3 nhóm trụ cột (`Hybrid Retrieval`, `Graph-RAG`, `Prerequisite-Aware Tutoring`), loại bài yếu hoặc thiếu đối chiếu định lượng.
4. **Included (Chốt danh sách tổng hợp):** Hợp nhất các bài đạt chuẩn từ cơ sở dữ liệu + các công trình nền tảng/benchmark từ *Other methods* vào `data/prisma/included_papers.json` và xuất `deliverables/ref.bib` đã qua kiểm chứng 100% DOI.
