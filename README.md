# AI Content Generator - Self Help & Phát Triển Bản Thân

Công cụ tự động tạo content về self-help và phát triển bản thân bằng Google Gemini API (miễn phí).

## Tính năng

- Tự động generate content theo nhiều format (bài viết, thread tips, câu chuyện...)
- Xoay vòng chủ đề thông minh, không lặp lại
- Quality scoring - AI tự chấm điểm content trước khi lưu
- Lưu output ra file markdown, sẵn sàng đăng
- Hỗ trợ lên lịch chạy tự động

## Cài đặt

```bash
pip install -r requirements.txt
```

## Cấu hình

1. Lấy API key miễn phí tại: https://aistudio.google.com/app/apikey
2. Copy file `.env.example` thành `.env`
3. Điền API key vào file `.env`

```bash
cp .env.example .env
```

## Sử dụng

```bash
# Generate 1 bài content
python main.py

# Generate nhiều bài
python main.py --count 5

# Generate theo chủ đề cụ thể
python main.py --topic "quản lý thời gian"

# Generate theo format cụ thể
python main.py --format "thread 5 tips"
```

## Cấu trúc project

```
content-ai/
├── agent.py             # 🤖 Agent tự động (DÙNG FILE NÀY)
├── main.py              # Entry point đơn giản (generate từng bài)
├── config.py            # Cấu hình chung
├── prompts.py           # System prompts & templates
├── topics.py            # Danh sách chủ đề (40+) & formats (7 loại)
├── generator.py         # Logic generate content
├── quality_checker.py   # AI chấm điểm content
├── scheduler_setup.py   # Setup lịch chạy tự động
├── agent_state.json     # Trạng thái agent (tự tạo khi chạy)
├── output/              # Thư mục chứa content đã generate
├── requirements.txt
├── .env.example
└── README.md
```

## Agent Mode (Khuyến khích dùng)

Agent quản lý toàn bộ workflow tự động:

```bash
# Generate 3 bài (mặc định)
python agent.py run

# Generate 5 bài
python agent.py run --batch 5

# Xem kế hoạch content cho cả tuần
python agent.py plan

# Xem thống kê hoạt động
python agent.py stats

# Review content đã tạo
python agent.py review

# Chạy daily routine (dùng với scheduler)
python agent.py schedule
```

### Agent có gì đặc biệt?

- **Smart topic selection**: Tự chọn chủ đề chưa dùng gần đây, không bao giờ lặp
- **Auto retry**: Nếu bài không đạt chất lượng, tự generate lại (tối đa 3 lần)
- **State management**: Ghi nhớ lịch sử, tracking coverage chủ đề
- **Weekly planning**: Lên kế hoạch content cả tuần
- **Daily schedule**: Tự chạy mỗi ngày bằng Task Scheduler / Cron

### Setup tự động chạy hàng ngày

```bash
python scheduler_setup.py
```
Script sẽ hướng dẫn bạn setup Windows Task Scheduler hoặc Cron.
