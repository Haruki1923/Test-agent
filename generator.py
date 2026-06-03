"""Logic chính để generate content bằng Google GenAI SDK.

Tự động chuyển sang model khác khi gặp rate limit (429).
Gemini free tier có quota RIÊNG cho mỗi model, nên khi gemini-2.0-flash
hết quota, vẫn có thể dùng gemini-1.5-flash hoặc gemini-1.5-flash-8b.
"""

import time

from google import genai
from google.genai import types
from google.genai.errors import ClientError

from config import GEMINI_API_KEY, MODELS
from prompts import SYSTEM_PROMPT, GENERATE_TEMPLATE

MAX_RETRIES = 3
INITIAL_WAIT = 10
MAX_OUTPUT_TOKENS = 8192  # Tăng lên để generate content dài (YouTube/Podcast cần 2000-2800 từ)


def create_client():
    """Khởi tạo GenAI client."""
    if not GEMINI_API_KEY:
        raise ValueError(
            "Chưa có API key! Hãy tạo file .env và thêm GEMINI_API_KEY.\n"
            "Lấy key miễn phí tại: https://aistudio.google.com/app/apikey"
        )

    client = genai.Client(api_key=GEMINI_API_KEY)
    return client


def _call_api(client, model_name: str, prompt: str, system_instruction: str = None,
              temperature: float = 0.9, max_tokens: int = 2048) -> str:
    """Gọi API với một model cụ thể."""
    config_kwargs = {
        "temperature": temperature,
        "max_output_tokens": max_tokens,
    }
    if system_instruction:
        config_kwargs["system_instruction"] = system_instruction

    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
        config=types.GenerateContentConfig(**config_kwargs),
    )

    if not response.text:
        raise ValueError("API trả về response rỗng (safety filter).")

    return response.text


def call_with_fallback(client, prompt: str, system_instruction: str = None,
                       temperature: float = 0.9, max_tokens: int = 2048) -> str:
    """Gọi API với auto-fallback qua các models khi gặp quota limit.

    Flow:
    1. Thử model đầu tiên (gemini-2.0-flash)
    2. Nếu bị 429 daily quota → chuyển sang model tiếp theo
    3. Nếu bị 429 per-minute → đợi rồi retry cùng model
    4. Lặp lại cho đến khi hết danh sách models
    """
    for model_name in MODELS:
        for attempt in range(MAX_RETRIES):
            try:
                result = _call_api(
                    client, model_name, prompt,
                    system_instruction=system_instruction,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                return result

            except ClientError as e:
                error_str = str(e)

                if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
                    # Kiểm tra có phải daily quota hay per-minute
                    is_daily = "PerDay" in error_str or "per_day" in error_str.lower()

                    if is_daily:
                        print(f"⚠️  Model '{model_name}' hết quota ngày. Chuyển sang model khác...")
                        break  # Thoát retry loop, chuyển model tiếp theo
                    else:
                        # Per-minute limit → đợi rồi retry
                        wait_time = INITIAL_WAIT * (2 ** attempt)
                        print(f"⏳ Rate limit ({model_name})! Đợi {wait_time}s... (lần {attempt + 1}/{MAX_RETRIES})")
                        time.sleep(wait_time)

                elif "404" in error_str or "NOT_FOUND" in error_str:
                    # Model không tồn tại hoặc không hỗ trợ → chuyển model
                    print(f"⚠️  Model '{model_name}' không khả dụng. Chuyển sang model khác...")
                    break

                else:
                    # Lỗi khác (400, 403...) → raise luôn
                    raise

    raise RuntimeError(
        "❌ Tất cả models đều hết quota!\n"
        "Gemini free tier giới hạn số request/ngày cho mỗi model.\n"
        "Giải pháp:\n"
        "  1. Đợi đến ngày mai (quota reset lúc ~nửa đêm PST)\n"
        "  2. Tạo thêm API key với Google account khác\n"
        "  3. Upgrade lên Gemini paid plan ($0 credit vẫn có quota cao hơn)\n"
    )


def generate_content(client, topic: str, format_info: dict) -> str:
    """Generate một bài content dựa trên topic và format.

    Args:
        client: GenAI client instance
        topic: Chủ đề cần viết
        format_info: Dict chứa name, description, word_count, platform của format

    Returns:
        Content đã generate (string)
    """
    prompt = GENERATE_TEMPLATE.format(
        topic=topic,
        format_name=format_info["name"],
        platform=format_info.get("platform", "facebook"),
        format_description=format_info["description"],
        word_count=format_info["word_count"],
    )

    return call_with_fallback(
        client, prompt,
        system_instruction=SYSTEM_PROMPT,
        temperature=0.9,
        max_tokens=MAX_OUTPUT_TOKENS,
    )
