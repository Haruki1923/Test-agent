"""Cấu hình chung cho AI Content Generator."""

import os
from dotenv import load_dotenv

load_dotenv()

# Gemini API
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Danh sách models - sẽ tự chuyển sang model tiếp theo nếu model hiện tại hết quota
# Gemini free tier có quota riêng cho mỗi model
MODELS = [
    "gemini-2.0-flash",
    "gemini-2.5-flash",
    "gemini-2.0-flash-lite",
    "gemini-3.5-flash",
]
MODEL_NAME = MODELS[0]  # Model mặc định

# Output
OUTPUT_DIR = "output"
MIN_QUALITY_SCORE = 7  # Điểm tối thiểu để content được lưu (thang 1-10)

# Content settings
TARGET_AUDIENCE = "người Việt 20-35 tuổi"
TONE = "thực tế, gần gũi, không sáo rỗng"
