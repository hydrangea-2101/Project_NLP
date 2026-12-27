"""Kiểm tra nhanh kết nối Gemini API từ tệp .env cục bộ."""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from google import genai


def main() -> int:
    project_root = Path(__file__).resolve().parent.parent
    env_path = project_root / ".env"

    if not env_path.exists():
        print("[LỖI] Chưa tìm thấy file .env ở thư mục gốc dự án.")
        print("-> Hãy sao chép .env.example thành .env và điền GEMINI_API_KEY của bạn.")
        return 1

    load_dotenv(env_path)
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()

    if not api_key or api_key == "your_gemini_api_key_here":
        print("[LỖI] GEMINI_API_KEY trong file .env chưa được điền.")
        print("-> Lấy key tại https://aistudio.google.com/apikey và dán vào .env.")
        return 1

    print(f"[INFO] Đang kiểm tra kết nối Gemini API với model: {model_name} ...")
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=model_name,
            contents="Trả lời đúng 1 câu tiếng Việt ngắn gọn: Hằng đẳng thức hiệu hai bình phương là gì?",
        )
        print("[THÀNH CÔNG] Kết nối Gemini API hoạt động tốt!")
        print(f"[PHẢN HỒI] {response.text.strip()}")
        return 0
    except Exception as exc:
        print(f"[LỖI] Không gọi được Gemini API: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
