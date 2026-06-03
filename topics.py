"""Danh sách chủ đề và format content."""

TOPICS = [
    # Quản lý bản thân
    "quản lý thời gian",
    "xây dựng thói quen tốt",
    "vượt qua sự trì hoãn",
    "kỷ luật bản thân",
    "quản lý năng lượng trong ngày",
    "tối ưu hoá buổi sáng",
    "cách nói không mà không áy náy",

    # Tư duy & Mindset
    "tư duy tích cực",
    "growth mindset vs fixed mindset",
    "chấp nhận thất bại",
    "thoát khỏi vùng an toàn",
    "tư duy dài hạn",
    "sống chủ động thay vì bị động",
    "dừng so sánh bản thân với người khác",

    # Mục tiêu & Kế hoạch
    "đặt mục tiêu SMART",
    "chia nhỏ mục tiêu lớn",
    "review cuộc sống hàng tuần",
    "tạo hệ thống thay vì chỉ đặt mục tiêu",
    "theo dõi tiến độ cá nhân",

    # Học tập & Phát triển kỹ năng
    "đọc sách hiệu quả",
    "học từ sai lầm",
    "kỹ năng tự học",
    "ghi chú thông minh",
    "áp dụng kiến thức vào thực tế",

    # Sức khoẻ tinh thần
    "mindfulness cho người bận rộn",
    "quản lý stress",
    "digital detox",
    "journaling - viết nhật ký",
    "tự chăm sóc bản thân (self-care)",
    "cách đối mặt với lo âu",

    # Quan hệ & Giao tiếp
    "xây dựng mối quan hệ chất lượng",
    "lắng nghe chủ động",
    "đặt ranh giới lành mạnh",
    "networking hiệu quả",
    "giao tiếp tự tin",

    # Tài chính cá nhân
    "tư duy về tiền bạc",
    "thói quen tiết kiệm",
    "đầu tư vào bản thân",
    "tự do tài chính bắt đầu từ đâu",

    # Công việc & Sự nghiệp
    "tìm đam mê hay tạo đam mê",
    "làm việc sâu (deep work)",
    "cân bằng công việc - cuộc sống",
    "xây dựng thương hiệu cá nhân",
    "chuyển đổi nghề nghiệp",
]

# ─────────────────────────────────────────────────────────────
# FORMATS - Đa nền tảng: Facebook, YouTube, Podcast
# ─────────────────────────────────────────────────────────────

FORMATS = [
    # === FACEBOOK / BLOG ===
    {
        "name": "facebook_post_dài",
        "platform": "facebook",
        "description": (
            "Bài viết dài 800-1200 từ cho Facebook/Blog. "
            "Cấu trúc: Hook mạnh (2-3 câu đầu gây tò mò), câu chuyện cá nhân hoặc ví dụ, "
            "3-5 ý chính có đánh số, mỗi ý 1 đoạn ngắn 3-4 câu, "
            "kết bài có call-to-action (câu hỏi tương tác hoặc kêu gọi share). "
            "Dùng emoji vừa phải. Ngắt dòng nhiều để dễ đọc trên điện thoại."
        ),
        "word_count": "800-1200 từ",
    },
    {
        "name": "facebook_carousel",
        "platform": "facebook",
        "description": (
            "Nội dung cho bài carousel/slide Facebook/Instagram (10 slides). "
            "Mỗi slide gồm: 1 tiêu đề ngắn (max 8 từ) + 2-3 câu giải thích. "
            "Slide 1: Hook/tiêu đề chính. Slide 2-9: Nội dung chính. Slide 10: CTA. "
            "Tổng nội dung khoảng 600-800 từ. Format mỗi slide rõ ràng: "
            "[Slide X] Tiêu đề: ... / Nội dung: ..."
        ),
        "word_count": "600-800 từ",
    },
    {
        "name": "facebook_story_dài",
        "platform": "facebook",
        "description": (
            "Bài storytelling dài 1000-1500 từ. "
            "Kể một câu chuyện có nhân vật cụ thể (đặt tên, mô tả hoàn cảnh), "
            "có xung đột/khó khăn, bước ngoặt thay đổi, và bài học rút ra. "
            "Viết theo cấu trúc: Mở (gây tò mò) → Thân (diễn biến) → Chuyển biến → Bài học → CTA. "
            "Tone cảm xúc, chân thực, như đang kể cho bạn nghe."
        ),
        "word_count": "1000-1500 từ",
    },

    # === YOUTUBE SCRIPT ===
    {
        "name": "youtube_script_ngắn",
        "platform": "youtube",
        "description": (
            "Script cho video YouTube 5-7 phút (~1000-1400 từ nói). "
            "Cấu trúc BẮT BUỘC:\n"
            "[HOOK - 30 giây] Câu mở đầu gây tò mò, đặt vấn đề mạnh\n"
            "[INTRO - 30 giây] Giới thiệu ngắn chủ đề, hứa hẹn giá trị\n"
            "[NỘI DUNG CHÍNH - 4 phút] Chia 3-4 phần, mỗi phần có tiêu đề\n"
            "[KẾT - 1 phút] Tóm tắt, call-to-action (like/subscribe/comment)\n\n"
            "Viết dạng nói tự nhiên, có câu hỏi rhetoric, có pause. "
            "Ghi chú [B-roll], [text on screen], [transition] nếu cần."
        ),
        "word_count": "1000-1400 từ",
    },
    {
        "name": "youtube_script_dài",
        "platform": "youtube",
        "description": (
            "Script cho video YouTube 10-15 phút (~2000-2800 từ nói). "
            "Cấu trúc BẮT BUỘC:\n"
            "[HOOK - 30 giây] Pattern interrupt, câu hỏi gây shock hoặc thống kê bất ngờ\n"
            "[INTRO - 1 phút] Context, tại sao chủ đề này quan trọng\n"
            "[PHẦN 1] Vấn đề / Sai lầm phổ biến\n"
            "[PHẦN 2] Framework / Phương pháp giải quyết\n"
            "[PHẦN 3] Ví dụ thực tế / Case study\n"
            "[PHẦN 4] Hành động cụ thể (bước 1-2-3)\n"
            "[PHẦN 5 - optional] Bonus tip / Advanced\n"
            "[KẾT] Recap + CTA mạnh\n\n"
            "Dùng ngôn ngữ nói, có chuyển cảnh, có câu bridge giữa các phần. "
            "Ghi chú [B-roll], [text on screen], [cut to], [music change] nếu cần."
        ),
        "word_count": "2000-2800 từ",
    },

    # === PODCAST SCRIPT ===
    {
        "name": "podcast_solo_5phút",
        "platform": "podcast",
        "description": (
            "Script podcast solo dạng monologue, thời lượng 5-7 phút (~1000-1300 từ nói). "
            "Cấu trúc:\n"
            "[INTRO] Chào listeners, giới thiệu tập hôm nay (3-4 câu)\n"
            "[HOOK] Câu chuyện ngắn hoặc câu hỏi mở đầu\n"
            "[NỘI DUNG] 2-3 ý chính, mỗi ý giải thích + ví dụ\n"
            "[TAKEAWAY] 1 hành động cụ thể listeners có thể làm ngay\n"
            "[OUTRO] Cảm ơn, kêu gọi follow/rate/share\n\n"
            "Tone: thân mật như đang trò chuyện 1-1, có ngắt nghỉ tự nhiên. "
            "Dùng [pause], [nhấn mạnh], [giọng nhẹ hơn] để chỉ dẫn giọng đọc. "
            "KHÔNG dùng ngôn ngữ viết, phải là ngôn ngữ NÓI tự nhiên."
        ),
        "word_count": "1000-1300 từ",
    },
    {
        "name": "podcast_solo_10phút",
        "platform": "podcast",
        "description": (
            "Script podcast solo dạng deep-dive, thời lượng 10-15 phút (~2000-2800 từ nói). "
            "Cấu trúc:\n"
            "[INTRO] Chào listeners, teaser nội dung (tạo tò mò)\n"
            "[BỐI CẢNH] Tại sao chủ đề này quan trọng với bạn? Câu chuyện cá nhân hoặc quan sát\n"
            "[PHẦN 1] Ý chính #1 - giải thích + ví dụ + câu chuyện minh hoạ\n"
            "[PHẦN 2] Ý chính #2 - giải thích + ví dụ\n"
            "[PHẦN 3] Ý chính #3 - giải thích + ví dụ\n"
            "[ÁP DỤNG] Hướng dẫn cụ thể: làm gì ngay hôm nay, tuần này\n"
            "[OUTRO] Recap 3 ý chính trong 3 câu, cảm ơn, CTA\n\n"
            "Tone: như đang ngồi cafe chia sẻ với bạn thân. Có hỏi rhetoric, "
            "có đoạn kể chuyện, có đoạn phân tích. "
            "Dùng [pause 2s], [nhấn mạnh], [giọng thấp hơn], [tăng energy] để chỉ dẫn. "
            "PHẢI là ngôn ngữ NÓI tự nhiên, không phải ngôn ngữ viết."
        ),
        "word_count": "2000-2800 từ",
    },
]
