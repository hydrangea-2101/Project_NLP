# ĐT-08: Hệ Thống Hybrid RAG Kết Hợp Đồ Thị Kiến Thức Chương Trình Toán THCS

- **Môn học:** Xử lý ngôn ngữ tự nhiên và ứng dụng (Học kỳ I - 2026, ĐHKHTN - ĐHQGHN)
- **Sinh viên thực hiện:** Đặng Quốc Tuấn (`24001714`)
- **Công cụ Plug-and-Play:** `curriculum_rag_retriever` tích hợp vào `turn_graph.py` (nhánh `remediate_step` và `attempt_switch`)

## 1. Cài đặt môi trường

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 2. Cấu hình API Key

Sao chép `.env.example` thành `.env` và điền `GEMINI_API_KEY`:

```powershell
Copy-Item .env.example .env
# Mở file .env và dán GEMINI_API_KEY của bạn
python scripts/test_gemini_api.py
```

## 3. Cấu trúc dự án

Xem chi tiết kiến trúc tại `AGENT.md`, lộ trình triển khai tại `LO_TRINH.md`, và nhật ký tiến độ tại `TIEN_DO.md`.
