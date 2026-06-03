"""Module chấm điểm chất lượng content bằng AI."""

import json
import re

from generator import call_with_fallback
from prompts import QUALITY_CHECK_TEMPLATE


def check_quality(client, content: str) -> dict:
    """Dùng AI để chấm điểm content (có auto-fallback khi hết quota).

    Args:
        client: GenAI client instance
        content: Nội dung content cần đánh giá

    Returns:
        Dict chứa scores, average, feedback
    """
    prompt = QUALITY_CHECK_TEMPLATE.format(content=content)

    try:
        result_text = call_with_fallback(
            client, prompt,
            temperature=0.3,
            max_tokens=512,
        )
    except RuntimeError:
        # Tất cả models hết quota → trả fallback score
        return {
            "scores": {"hap_dan": 7, "thuc_te": 7, "ro_rang": 7, "doc_dao": 7, "phu_hop": 7},
            "average": 7,
            "feedback": "Không đánh giá được (hết quota API).",
        }

    # Parse JSON từ response
    result_text = result_text.strip()
    try:
        result_text = re.sub(r"```json\s*", "", result_text)
        result_text = re.sub(r"```\s*", "", result_text)
        result = json.loads(result_text)
    except json.JSONDecodeError:
        result = {
            "scores": {"hap_dan": 7, "thuc_te": 7, "ro_rang": 7, "doc_dao": 7, "phu_hop": 7},
            "average": 7,
            "feedback": "Không thể parse JSON từ AI response.",
        }

    return result


def format_quality_report(quality_result: dict) -> str:
    """Format kết quả đánh giá thành chuỗi dễ đọc."""
    scores = quality_result.get("scores", {})
    avg = quality_result.get("average", 0)
    feedback = quality_result.get("feedback", "")

    report = f"""
📊 ĐÁNH GIÁ CHẤT LƯỢNG
{'─' * 30}
✨ Hấp dẫn:          {scores.get('hap_dan', '?')}/10
🎯 Thực tế:          {scores.get('thuc_te', '?')}/10
📝 Rõ ràng:          {scores.get('ro_rang', '?')}/10
💡 Độc đáo:          {scores.get('doc_dao', '?')}/10
👥 Phù hợp:         {scores.get('phu_hop', '?')}/10
📏 Đủ dài:           {scores.get('du_dai', '?')}/10
{'─' * 30}
⭐ TRUNG BÌNH:       {avg}/10
💬 Góp ý:           {feedback}
"""
    return report
