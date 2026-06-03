"""AI Content Generator - Self Help & Phát Triển Bản Thân.

Usage:
    python main.py                          # Generate 1 bài ngẫu nhiên
    python main.py --count 5                # Generate 5 bài
    python main.py --topic "quản lý thời gian"  # Chọn chủ đề
    python main.py --format "thread tips"   # Chọn format
    python main.py --no-quality             # Bỏ qua bước chấm điểm
"""

import argparse
import os
import random
import re
from datetime import datetime

from config import OUTPUT_DIR, MIN_QUALITY_SCORE
from topics import TOPICS, FORMATS
from generator import create_client, generate_content
from quality_checker import check_quality, format_quality_report


def slugify(text: str) -> str:
    """Tạo slug từ text tiếng Việt để đặt tên file."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    text = re.sub(r"-+", "-", text)
    return text[:50]


def save_content(content: str, topic: str, format_name: str, quality_result: dict = None):
    """Lưu content ra file markdown.

    Args:
        content: Nội dung đã generate
        topic: Chủ đề
        format_name: Tên format
        quality_result: Kết quả đánh giá (optional)
    """
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    slug = slugify(topic)
    filename = f"{timestamp}_{slug}.md"
    filepath = os.path.join(OUTPUT_DIR, filename)

    with open(filepath, "w", encoding="utf-8") as f:
        # Metadata header
        f.write(f"---\n")
        f.write(f"topic: {topic}\n")
        f.write(f"format: {format_name}\n")
        f.write(f"generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        if quality_result:
            f.write(f"quality_score: {quality_result.get('average', 'N/A')}\n")
        f.write(f"---\n\n")

        # Content
        f.write(content)

        # Quality report (comment)
        if quality_result:
            f.write(f"\n\n<!-- {format_quality_report(quality_result)} -->\n")

    return filepath


def pick_topic(topic_arg: str = None) -> str:
    """Chọn chủ đề - từ argument hoặc random."""
    if topic_arg:
        return topic_arg
    return random.choice(TOPICS)


def pick_format(format_arg: str = None) -> dict:
    """Chọn format - từ argument hoặc random."""
    if format_arg:
        for fmt in FORMATS:
            if format_arg.lower() in fmt["name"].lower():
                return fmt
        # Nếu không tìm thấy exact match, chọn random
        print(f"⚠️  Không tìm thấy format '{format_arg}', chọn ngẫu nhiên...")
    return random.choice(FORMATS)


def generate_one(client, topic_arg=None, format_arg=None, skip_quality=False):
    """Generate và xử lý 1 bài content.

    Returns:
        Tuple (success: bool, filepath: str or None)
    """
    topic = pick_topic(topic_arg)
    format_info = pick_format(format_arg)

    print(f"\n{'═' * 50}")
    print(f"📝 Chủ đề:  {topic}")
    print(f"📋 Format:  {format_info['name']}")
    print(f"{'═' * 50}")

    # Generate content
    print("⏳ Đang generate content...")
    content = generate_content(client, topic, format_info)
    print("✅ Generate xong!")

    # Quality check
    quality_result = None
    if not skip_quality:
        print("🔍 Đang đánh giá chất lượng...")
        quality_result = check_quality(client, content)
        print(format_quality_report(quality_result))

        avg_score = quality_result.get("average", 0)
        try:
            avg_score = float(avg_score)
        except (ValueError, TypeError):
            avg_score = 0
        if avg_score < MIN_QUALITY_SCORE:
            print(f"❌ Điểm ({avg_score}) thấp hơn ngưỡng ({MIN_QUALITY_SCORE}). Bỏ qua bài này.")
            return False, None

    # Save
    filepath = save_content(content, topic, format_info["name"], quality_result)
    print(f"💾 Đã lưu: {filepath}")

    # Preview
    print(f"\n{'─' * 50}")
    print("📖 PREVIEW:")
    print(f"{'─' * 50}")
    # Hiển thị 500 ký tự đầu
    preview = content[:500]
    if len(content) > 500:
        preview += "\n... (xem đầy đủ trong file)"
    print(preview)

    return True, filepath


def main():
    parser = argparse.ArgumentParser(
        description="AI Content Generator - Self Help & Phát Triển Bản Thân"
    )
    parser.add_argument(
        "--count", type=int, default=1, help="Số bài cần generate (mặc định: 1)"
    )
    parser.add_argument(
        "--topic", type=str, default=None, help="Chủ đề cụ thể (mặc định: random)"
    )
    parser.add_argument(
        "--format", type=str, default=None, help="Format cụ thể (mặc định: random)"
    )
    parser.add_argument(
        "--no-quality", action="store_true", help="Bỏ qua bước chấm điểm chất lượng"
    )

    args = parser.parse_args()

    print("🚀 AI Content Generator - Self Help & Phát Triển Bản Thân")
    print(f"   Sẽ generate {args.count} bài content\n")

    # Khởi tạo client
    try:
        client = create_client()
    except ValueError as e:
        print(f"❌ Lỗi: {e}")
        return

    # Generate
    success_count = 0
    for i in range(args.count):
        if args.count > 1:
            print(f"\n📌 Bài {i + 1}/{args.count}")

        success, filepath = generate_one(
            client,
            topic_arg=args.topic,
            format_arg=args.format,
            skip_quality=args.no_quality,
        )
        if success:
            success_count += 1

    # Summary
    print(f"\n{'═' * 50}")
    print(f"🏁 HOÀN TẤT: {success_count}/{args.count} bài đạt chất lượng")
    print(f"📁 Xem output tại: ./{OUTPUT_DIR}/")
    print(f"{'═' * 50}")


if __name__ == "__main__":
    main()
