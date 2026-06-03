"""Content AI Agent - Tự động quản lý và thực thi toàn bộ workflow content.

Agent này hoạt động như một "quản lý content" tự động:
- Lên lịch và chọn chủ đề thông minh (không lặp)
- Generate content theo batch
- Kiểm tra chất lượng, retry nếu không đạt
- Quản lý kho content đã tạo
- Thống kê hiệu suất
- Tự động regenerate bài không đạt

Usage:
    python agent.py run                   # Chạy 1 phiên làm việc (generate 3 bài)
    python agent.py run --batch 5         # Generate 5 bài
    python agent.py plan                  # Xem kế hoạch content tuần này
    python agent.py stats                 # Xem thống kê
    python agent.py review               # Review lại content cũ, đề xuất cải thiện
    python agent.py schedule             # Chạy theo lịch (daily routine)
"""

import argparse
import json
import os
import random
import re
import time
from datetime import datetime

from config import OUTPUT_DIR, MIN_QUALITY_SCORE
from topics import TOPICS, FORMATS
from generator import create_client, generate_content
from quality_checker import check_quality, format_quality_report


# ─────────────────────────────────────────────
# AGENT STATE - Lưu trạng thái hoạt động
# ─────────────────────────────────────────────

STATE_FILE = "agent_state.json"


def load_state() -> dict:
    """Load trạng thái agent từ file."""
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "created_at": datetime.now().isoformat(),
        "total_generated": 0,
        "total_passed": 0,
        "total_failed": 0,
        "used_topics": [],
        "used_combos": [],  # (topic, format) đã dùng
        "history": [],
        "weekly_plan": [],
        "last_run": None,
    }


def save_state(state: dict):
    """Lưu trạng thái agent."""
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


# ─────────────────────────────────────────────
# SMART TOPIC SELECTION - Chọn chủ đề thông minh
# ─────────────────────────────────────────────


def pick_smart_topic(state: dict) -> str:
    """Chọn chủ đề thông minh, ưu tiên chủ đề chưa dùng gần đây."""
    recent_topics = state.get("used_topics", [])[-15:]  # 15 chủ đề gần nhất

    # Ưu tiên chủ đề chưa dùng
    unused = [t for t in TOPICS if t not in recent_topics]

    if unused:
        return random.choice(unused)

    # Nếu đã dùng hết, chọn chủ đề ít dùng nhất
    topic_counts = {}
    for t in state.get("used_topics", []):
        topic_counts[t] = topic_counts.get(t, 0) + 1

    min_count = min(topic_counts.values()) if topic_counts else 0
    least_used = [t for t in TOPICS if topic_counts.get(t, 0) == min_count]
    return random.choice(least_used)


def pick_smart_format(state: dict, topic: str, platform: str = None) -> dict:
    """Chọn format thông minh, tránh combo (topic, format) đã dùng.

    Args:
        state: Agent state
        topic: Chủ đề đã chọn
        platform: Nếu chỉ định, chỉ chọn format cho platform đó
    """
    used_combos = state.get("used_combos", [])

    # Filter theo platform nếu có
    available_formats = FORMATS
    if platform:
        available_formats = [f for f in FORMATS if f.get("platform") == platform]
        if not available_formats:
            available_formats = FORMATS

    # Tìm format chưa dùng với topic này
    unused_formats = [
        f for f in available_formats
        if [topic, f["name"]] not in used_combos
    ]

    if unused_formats:
        return random.choice(unused_formats)

    return random.choice(available_formats)


# ─────────────────────────────────────────────
# AGENT ACTIONS
# ─────────────────────────────────────────────


def agent_generate_one(client, state: dict, max_retries: int = 2, platform: str = None) -> dict:
    """Agent generate 1 bài với retry logic.

    Returns:
        Dict chứa kết quả: topic, format, content, quality, filepath, success
    """
    topic = pick_smart_topic(state)
    format_info = pick_smart_format(state, topic, platform=platform)

    result = {
        "topic": topic,
        "format": format_info["name"],
        "platform": format_info.get("platform", "facebook"),
        "timestamp": datetime.now().isoformat(),
        "success": False,
        "filepath": None,
        "quality_score": 0,
        "attempts": 0,
    }

    print(f"\n{'═' * 50}")
    print(f"🤖 Agent đang xử lý...")
    print(f"📝 Chủ đề:  {topic}")
    print(f"📋 Format:  {format_info['name']}")
    print(f"🌐 Platform: {format_info.get('platform', 'facebook')}")
    print(f"📏 Độ dài:  {format_info['word_count']}")
    print(f"{'═' * 50}")

    for attempt in range(max_retries + 1):
        result["attempts"] = attempt + 1

        if attempt > 0:
            print(f"\n🔄 Retry lần {attempt}... (đợi 5s tránh rate limit)")
            time.sleep(5)

        # Generate
        print("⏳ Đang generate content...")
        try:
            content = generate_content(client, topic, format_info)
        except Exception as e:
            print(f"❌ Lỗi generate: {e}")
            if "429" in str(e) or "quota" in str(e).lower():
                print("⏳ Rate limit! Đợi 60s...")
                time.sleep(60)
            continue

        print("✅ Generate xong!")

        # Quality check
        print("🔍 Đang đánh giá chất lượng...")
        try:
            quality_result = check_quality(client, content)
        except Exception as e:
            print(f"⚠️ Lỗi quality check: {e}")
            quality_result = {"average": 7, "scores": {}, "feedback": "Không đánh giá được"}

        avg_score = quality_result.get("average", 0)
        try:
            avg_score = float(avg_score)
        except (ValueError, TypeError):
            avg_score = 0
        result["quality_score"] = avg_score
        print(format_quality_report(quality_result))

        if avg_score >= MIN_QUALITY_SCORE:
            # Đạt chất lượng - lưu file
            filepath = save_content(
                content, topic, format_info["name"], quality_result,
                platform=format_info.get("platform", "facebook"),
            )
            result["success"] = True
            result["filepath"] = filepath
            print(f"💾 Đã lưu: {filepath}")

            # Preview
            print(f"\n{'─' * 50}")
            print("📖 PREVIEW:")
            print(f"{'─' * 50}")
            preview = content[:400]
            if len(content) > 400:
                preview += "\n... (xem đầy đủ trong file)"
            print(preview)
            break
        else:
            print(f"⚠️ Điểm {avg_score}/10 < ngưỡng {MIN_QUALITY_SCORE}. ", end="")
            if attempt < max_retries:
                print("Thử lại...")
            else:
                print("Đã hết lượt retry.")

    # Cập nhật state
    state["total_generated"] += 1
    if result["success"]:
        state["total_passed"] += 1
    else:
        state["total_failed"] += 1
    state["used_topics"].append(topic)
    state["used_combos"].append([topic, format_info["name"]])
    state["history"].append(result)
    state["last_run"] = datetime.now().isoformat()

    return result


def save_content(content, topic, format_name, quality_result, platform="facebook"):
    """Lưu content ra file markdown."""
    # Tạo subfolder theo platform
    platform_dir = os.path.join(OUTPUT_DIR, platform)
    os.makedirs(platform_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    slug = re.sub(r"[^\w\s-]", "", topic.lower().strip())
    slug = re.sub(r"[\s_]+", "-", slug)[:50]
    filename = f"{timestamp}_{slug}.md"
    filepath = os.path.join(platform_dir, filename)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(f"---\n")
        f.write(f"topic: {topic}\n")
        f.write(f"format: {format_name}\n")
        f.write(f"platform: {platform}\n")
        f.write(f"generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        if quality_result:
            f.write(f"quality_score: {quality_result.get('average', 'N/A')}\n")
        f.write(f"---\n\n")
        f.write(content)
        if quality_result:
            f.write(f"\n\n<!-- {format_quality_report(quality_result)} -->\n")

    return filepath


# ─────────────────────────────────────────────
# COMMANDS
# ─────────────────────────────────────────────


def cmd_run(args):
    """Chạy agent generate content."""
    batch_size = args.batch
    state = load_state()

    print("🤖 CONTENT AI AGENT - Bắt đầu phiên làm việc")
    print(f"   Mục tiêu: Generate {batch_size} bài content\n")

    try:
        client = create_client()
    except ValueError as e:
        print(f"❌ {e}")
        return

    results = []
    for i in range(batch_size):
        print(f"\n📌 [{i + 1}/{batch_size}]")
        result = agent_generate_one(client, state, platform=args.platform)
        results.append(result)
        save_state(state)

        # Delay giữa các bài để tránh rate limit (Gemini free: 15 req/phút)
        if i < batch_size - 1:
            print("\n⏳ Đợi 20s trước bài tiếp theo (rate limit)...")
            time.sleep(20)

    # Summary
    passed = sum(1 for r in results if r["success"])
    print(f"\n\n{'═' * 50}")
    print(f"🏁 KẾT QUẢ PHIÊN LÀM VIỆC")
    print(f"{'═' * 50}")
    print(f"✅ Đạt chất lượng:  {passed}/{batch_size}")
    print(f"❌ Không đạt:       {batch_size - passed}/{batch_size}")
    print(f"📁 Output:          ./{OUTPUT_DIR}/")
    print(f"\n📊 Tổng cộng (all time): {state['total_passed']} bài đạt / {state['total_generated']} lần generate")
    print(f"{'═' * 50}")


def cmd_plan(args):
    """Lên kế hoạch content cho tuần."""
    state = load_state()

    print("📅 KẾ HOẠCH CONTENT TUẦN NÀY")
    print(f"{'═' * 50}\n")

    # Chọn 7 chủ đề (mỗi ngày 1 bài) chưa dùng gần đây
    recent = state.get("used_topics", [])[-20:]
    available = [t for t in TOPICS if t not in recent]
    if len(available) < 7:
        available = TOPICS.copy()

    weekly_topics = random.sample(available, min(7, len(available)))

    days = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ nhật"]

    plan = []
    for i, (day, topic) in enumerate(zip(days, weekly_topics)):
        fmt = random.choice(FORMATS)
        entry = {"day": day, "topic": topic, "format": fmt["name"]}
        plan.append(entry)
        print(f"  {day:10s} │ 📝 {topic:30s} │ 📋 {fmt['name']}")

    # Lưu plan
    state["weekly_plan"] = plan
    save_state(state)

    print(f"\n💡 Chạy 'python agent.py run --batch 7' để generate tất cả")
    print(f"   Hoặc 'python agent.py schedule' để chạy từng ngày tự động")


def cmd_stats(args):
    """Hiển thị thống kê."""
    state = load_state()

    total = state.get("total_generated", 0)
    passed = state.get("total_passed", 0)
    failed = state.get("total_failed", 0)
    rate = (passed / total * 100) if total > 0 else 0

    print("📊 THỐNG KÊ AGENT")
    print(f"{'═' * 50}")
    print(f"  📝 Tổng lần generate:    {total}")
    print(f"  ✅ Đạt chất lượng:       {passed}")
    print(f"  ❌ Không đạt:            {failed}")
    print(f"  📈 Tỷ lệ đạt:           {rate:.1f}%")
    print(f"  🕐 Lần chạy cuối:       {state.get('last_run', 'Chưa chạy')}")
    print(f"{'═' * 50}")

    # Topic coverage
    used_topics = set(state.get("used_topics", []))
    print(f"\n  📚 Chủ đề đã cover:     {len(used_topics)}/{len(TOPICS)}")
    unused = [t for t in TOPICS if t not in used_topics]
    if unused:
        print(f"  🆕 Chưa dùng:           {', '.join(unused[:5])}")
        if len(unused) > 5:
            print(f"                          ... và {len(unused) - 5} chủ đề khác")

    # Recent history
    history = state.get("history", [])[-5:]
    if history:
        print(f"\n  📜 5 bài gần nhất:")
        for h in history:
            status = "✅" if h["success"] else "❌"
            score = h.get("quality_score", "?")
            print(f"     {status} {h['topic'][:25]:25s} │ {h['format']:15s} │ {score}/10")


def cmd_review(args):
    """Review lại content cũ và đề xuất cải thiện."""
    if not os.path.exists(OUTPUT_DIR):
        print("📂 Chưa có content nào. Chạy 'python agent.py run' trước.")
        return

    files = [f for f in os.listdir(OUTPUT_DIR) if f.endswith(".md")]
    if not files:
        print("📂 Chưa có content nào.")
        return

    print("📋 REVIEW CONTENT ĐÃ TẠO")
    print(f"{'═' * 50}")
    print(f"  Tổng số bài: {len(files)}\n")

    for f in sorted(files)[-10:]:  # 10 bài gần nhất
        filepath = os.path.join(OUTPUT_DIR, f)
        with open(filepath, "r", encoding="utf-8") as file:
            content = file.read()

        # Parse metadata
        if content.startswith("---"):
            meta_end = content.find("---", 3)
            if meta_end > 0:
                meta = content[3:meta_end].strip()
                topic_line = [l for l in meta.split("\n") if l.startswith("topic:")]
                score_line = [l for l in meta.split("\n") if l.startswith("quality_score:")]
                topic = topic_line[0].replace("topic:", "").strip() if topic_line else "?"
                score = score_line[0].replace("quality_score:", "").strip() if score_line else "?"
                print(f"  📄 {f}")
                print(f"     Chủ đề: {topic} │ Điểm: {score}/10")
                print()


def cmd_schedule(args):
    """Chạy daily routine - dùng với task scheduler hoặc cron."""
    state = load_state()

    # Kiểm tra đã chạy hôm nay chưa
    last_run = state.get("last_run")
    if last_run:
        last_date = datetime.fromisoformat(last_run).date()
        today = datetime.now().date()
        if last_date == today:
            print("✅ Đã chạy hôm nay rồi. Không cần chạy lại.")
            print(f"   Lần chạy cuối: {last_run}")
            return

    print("🕐 DAILY SCHEDULE - Chạy tự động hàng ngày")
    print(f"   Ngày: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")

    # Generate 1 bài mỗi ngày
    try:
        client = create_client()
    except ValueError as e:
        print(f"❌ {e}")
        return

    result = agent_generate_one(client, state, max_retries=3)
    save_state(state)

    if result["success"]:
        print("\n✅ Daily content đã sẵn sàng!")
    else:
        print("\n⚠️ Không tạo được content đạt chất lượng hôm nay.")


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────


def main():
    parser = argparse.ArgumentParser(
        description="🤖 Content AI Agent - Tự động quản lý content self-help"
    )
    subparsers = parser.add_subparsers(dest="command", help="Lệnh")

    # run
    run_parser = subparsers.add_parser("run", help="Generate content")
    run_parser.add_argument("--batch", type=int, default=3, help="Số bài (mặc định: 3)")
    run_parser.add_argument(
        "--platform", type=str, default=None,
        choices=["facebook", "youtube", "podcast"],
        help="Chỉ generate cho nền tảng cụ thể"
    )

    # plan
    subparsers.add_parser("plan", help="Lên kế hoạch tuần")

    # stats
    subparsers.add_parser("stats", help="Xem thống kê")

    # review
    subparsers.add_parser("review", help="Review content đã tạo")

    # schedule
    subparsers.add_parser("schedule", help="Chạy daily routine")

    args = parser.parse_args()

    if args.command == "run":
        cmd_run(args)
    elif args.command == "plan":
        cmd_plan(args)
    elif args.command == "stats":
        cmd_stats(args)
    elif args.command == "review":
        cmd_review(args)
    elif args.command == "schedule":
        cmd_schedule(args)
    else:
        parser.print_help()
        print("\n💡 Bắt đầu nhanh: python agent.py run")


if __name__ == "__main__":
    main()
