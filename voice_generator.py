"""Module tạo AI Voice cho kênh Hạ Thu.

Sử dụng Microsoft Edge TTS (miễn phí, không cần API key).
Giọng: Nam NamMinh - trầm, tự nhiên, truyền cảm.

Usage:
    python voice_generator.py                           # Đọc file podcast mới nhất
    python voice_generator.py --file output/podcast/file.md  # Đọc file cụ thể
    python voice_generator.py --text "Xin chào"        # Đọc text trực tiếp
    python voice_generator.py --all-podcast             # Đọc tất cả podcast chưa có audio
"""

import argparse
import asyncio
import os
import re
import glob

import edge_tts

# ─────────────────────────────────────────────────
# CẤU HÌNH GIỌNG NÓI - KÊNH HẠ THU
# ─────────────────────────────────────────────────

# Giọng nam NamMinh - trầm, tự nhiên
VOICE = "vi-VN-NamMinhNeural"

# Tốc độ nói: giảm để chậm rãi, ấm áp, phù hợp podcast/storytelling
RATE = "-18%"

# Âm lượng
VOLUME = "+0%"

# Pitch (cao độ): giảm mạnh hơn để giọng trầm ấm kiểu Hà Anh Tuấn
PITCH = "-15Hz"

# Thư mục output audio
AUDIO_OUTPUT_DIR = "output/audio"

# Tên kênh
CHANNEL_NAME = "Hạ Thu"


# ─────────────────────────────────────────────────
# XỬ LÝ TEXT
# ─────────────────────────────────────────────────


def clean_text_for_speech(text: str) -> str:
    """Làm sạch text từ markdown, loại bỏ ký tự không cần cho giọng đọc.

    Args:
        text: Nội dung markdown thô

    Returns:
        Text sạch, sẵn sàng cho TTS
    """
    # Loại bỏ YAML front matter
    text = re.sub(r"^---\n.*?---\n", "", text, flags=re.DOTALL)

    # Loại bỏ HTML comments
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)

    # Loại bỏ markdown formatting
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)  # bold
    text = re.sub(r"\*(.+?)\*", r"\1", text)  # italic
    text = re.sub(r"#{1,6}\s*", "", text)  # headers
    text = re.sub(r"---+", "", text)  # horizontal rules
    text = re.sub(r"\[(.+?)\]\(.+?\)", r"\1", text)  # links

    # Xử lý stage directions cho podcast: [pause], [nhấn mạnh] → thêm dấu ngắt
    text = re.sub(r"\[pause\s*\d*s?\]", "...", text)
    text = re.sub(r"\[nhấn mạnh\]", "", text)
    text = re.sub(r"\[giọng .*?\]", "", text)
    text = re.sub(r"\[tăng energy\]", "", text)

    # Xử lý YouTube stage directions
    text = re.sub(r"\[B-roll.*?\]", "", text)
    text = re.sub(r"\[text on screen.*?\]", "", text)
    text = re.sub(r"\[transition.*?\]", "", text)
    text = re.sub(r"\[cut to.*?\]", "", text)
    text = re.sub(r"\[music.*?\]", "", text)
    text = re.sub(r"\[Âm nhạc.*?\]", "", text)

    # Loại bỏ bullet points
    text = re.sub(r"^\s*[-*•]\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*\d+\.\s*", "", text, flags=re.MULTILINE)

    # Thay thế tên kênh placeholder
    text = re.sub(r"\[Tên Podcast Của Bạn\]", CHANNEL_NAME, text)
    text = re.sub(r"\[Tên Của Bạn\]", CHANNEL_NAME, text)
    text = re.sub(r"\[Tên podcast\]", CHANNEL_NAME, text)
    text = re.sub(r"\[Tên kênh\]", CHANNEL_NAME, text)

    # Loại bỏ multiple newlines, chỉ giữ 1
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Loại bỏ khoảng trắng thừa
    text = re.sub(r"  +", " ", text)

    # Loại bỏ ký tự đặc biệt có thể gây lỗi TTS
    text = re.sub(r"[~`|\\<>{}[\]]", "", text)
    text = re.sub(r"[★☆●◆▶►▪▫]", "", text)

    # Thay emoji bằng khoảng trắng (TTS không đọc được emoji)
    text = re.sub(
        r"[\U0001F600-\U0001F64F\U0001F300-\U0001F5FF\U0001F680-\U0001F6FF"
        r"\U0001F1E0-\U0001F1FF\U00002702-\U000027B0\U0001F900-\U0001F9FF"
        r"\U0001FA00-\U0001FA6F\U0001FA70-\U0001FAFF\U00002600-\U000026FF"
        r"\U0000FE00-\U0000FE0F\U0000200D]+",
        " ", text
    )

    return text.strip()


# ─────────────────────────────────────────────────
# TẠO AUDIO
# ─────────────────────────────────────────────────


async def generate_audio(text: str, output_path: str) -> str:
    """Tạo file audio từ text bằng Edge TTS.

    Tự động chia nhỏ text dài thành các đoạn (~500 từ mỗi đoạn)
    và nối audio lại thành 1 file.

    Args:
        text: Nội dung cần đọc
        output_path: Đường dẫn file output (.mp3)

    Returns:
        Đường dẫn file audio đã tạo
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    # Chia text thành các đoạn nhỏ (mỗi đoạn ~800 ký tự, cắt theo câu)
    chunks = split_text_into_chunks(text, max_chars=1500)

    if len(chunks) == 1:
        # Text ngắn, generate trực tiếp
        communicate = edge_tts.Communicate(
            text=chunks[0],
            voice=VOICE,
            rate=RATE,
            volume=VOLUME,
            pitch=PITCH,
        )
        await communicate.save(output_path)
    else:
        # Text dài, generate từng phần rồi nối
        print(f"   📎 Chia thành {len(chunks)} phần để xử lý...")
        temp_files = []

        for i, chunk in enumerate(chunks):
            temp_path = output_path.replace(".mp3", f"_part{i:03d}.mp3")

            # Retry logic per chunk
            success = False
            for attempt in range(3):
                try:
                    communicate = edge_tts.Communicate(
                        text=chunk,
                        voice=VOICE,
                        rate=RATE,
                        volume=VOLUME,
                        pitch=PITCH,
                    )
                    await communicate.save(temp_path)
                    success = True
                    break
                except Exception as e:
                    if attempt < 2:
                        # Thử giảm text (loại bỏ dòng cuối) và retry
                        chunk = chunk[:int(len(chunk) * 0.8)]
                        await asyncio.sleep(2)
                    else:
                        print(f"   ⚠️ Bỏ qua phần {i + 1} (lỗi: {str(e)[:50]})")

            if success:
                temp_files.append(temp_path)
                print(f"   ✓ Phần {i + 1}/{len(chunks)}")
            else:
                print(f"   ✗ Phần {i + 1}/{len(chunks)} - skip")

        # Nối tất cả file MP3
        merge_mp3_files(temp_files, output_path)

        # Xoá file tạm
        for f in temp_files:
            os.remove(f)

    return output_path


def split_text_into_chunks(text: str, max_chars: int = 1000) -> list:
    """Chia text thành các đoạn nhỏ, cắt theo câu/đoạn."""
    # Chia theo đoạn trước
    paragraphs = text.split("\n\n")
    chunks = []
    current_chunk = ""

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue

        # Nếu thêm đoạn này mà vẫn dưới limit → thêm vào chunk hiện tại
        if len(current_chunk) + len(para) + 2 <= max_chars:
            current_chunk += para + "\n\n"
        else:
            # Lưu chunk hiện tại (nếu có)
            if current_chunk.strip():
                chunks.append(current_chunk.strip())

            # Nếu đoạn này tự nó đã dài hơn limit → cắt theo câu
            if len(para) > max_chars:
                sentences = re.split(r'(?<=[.!?])\s+', para)
                current_chunk = ""
                for sent in sentences:
                    if len(current_chunk) + len(sent) + 1 <= max_chars:
                        current_chunk += sent + " "
                    else:
                        if current_chunk.strip():
                            chunks.append(current_chunk.strip())
                        current_chunk = sent + " "
            else:
                current_chunk = para + "\n\n"

    # Đừng quên chunk cuối
    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    return chunks if chunks else [text]


def merge_mp3_files(file_list: list, output_path: str):
    """Nối nhiều file MP3 thành 1 file (binary concatenation)."""
    with open(output_path, "wb") as outfile:
        for filepath in file_list:
            with open(filepath, "rb") as infile:
                outfile.write(infile.read())


def generate_audio_sync(text: str, output_path: str) -> str:
    """Wrapper sync cho generate_audio."""
    return asyncio.run(generate_audio(text, output_path))


# ─────────────────────────────────────────────────
# ĐỌC FILE CONTENT VÀ TẠO AUDIO
# ─────────────────────────────────────────────────


def process_content_file(filepath: str) -> str:
    """Đọc file markdown content và tạo audio.

    Args:
        filepath: Đường dẫn đến file .md

    Returns:
        Đường dẫn file audio đã tạo
    """
    print(f"📄 Đọc file: {filepath}")

    with open(filepath, "r", encoding="utf-8") as f:
        raw_content = f.read()

    # Làm sạch text
    clean_text = clean_text_for_speech(raw_content)
    word_count = len(clean_text.split())
    estimated_minutes = word_count / 150  # Ước tính ~150 từ/phút với tốc độ chậm

    print(f"📝 Số từ: {word_count}")
    print(f"⏱️  Ước tính: {estimated_minutes:.1f} phút")

    # Tạo tên file audio
    base_name = os.path.splitext(os.path.basename(filepath))[0]
    audio_filename = f"{base_name}.mp3"
    audio_path = os.path.join(AUDIO_OUTPUT_DIR, audio_filename)

    # Generate audio
    print(f"🎙️  Đang tạo audio với giọng {VOICE}...")
    print(f"   Kênh: {CHANNEL_NAME}")
    print(f"   Tốc độ: {RATE} | Pitch: {PITCH}")

    generate_audio_sync(clean_text, audio_path)

    # Lấy file size
    file_size_mb = os.path.getsize(audio_path) / (1024 * 1024)
    print(f"✅ Hoàn tất!")
    print(f"💾 File: {audio_path}")
    print(f"📦 Dung lượng: {file_size_mb:.1f} MB")

    return audio_path


def find_latest_podcast() -> str:
    """Tìm file podcast mới nhất."""
    patterns = [
        "output/podcast/*.md",
        "output/youtube/*.md",
        "output/facebook/*.md",
    ]

    all_files = []
    for pattern in patterns:
        all_files.extend(glob.glob(pattern))

    if not all_files:
        return None

    # Sort theo thời gian tạo
    all_files.sort(key=os.path.getmtime, reverse=True)
    return all_files[0]


def find_unprocessed_files() -> list:
    """Tìm tất cả file content chưa có audio."""
    content_files = glob.glob("output/**/*.md", recursive=True)
    unprocessed = []

    for filepath in content_files:
        base_name = os.path.splitext(os.path.basename(filepath))[0]
        audio_path = os.path.join(AUDIO_OUTPUT_DIR, f"{base_name}.mp3")
        if not os.path.exists(audio_path):
            unprocessed.append(filepath)

    return sorted(unprocessed)


# ─────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────


def main():
    parser = argparse.ArgumentParser(
        description=f"🎙️ AI Voice Generator - Kênh {CHANNEL_NAME}"
    )
    parser.add_argument(
        "--file", type=str, default=None,
        help="Đường dẫn file .md cần đọc"
    )
    parser.add_argument(
        "--text", type=str, default=None,
        help="Text trực tiếp cần đọc"
    )
    parser.add_argument(
        "--all-podcast", action="store_true",
        help="Tạo audio cho tất cả podcast chưa có audio"
    )
    parser.add_argument(
        "--all", action="store_true",
        help="Tạo audio cho TẤT CẢ content chưa có audio"
    )
    parser.add_argument(
        "--rate", type=str, default=None,
        help="Tốc độ đọc (vd: -15%%, +5%%)"
    )
    parser.add_argument(
        "--pitch", type=str, default=None,
        help="Cao độ giọng (vd: -10Hz, +5Hz)"
    )

    args = parser.parse_args()

    # Override voice settings nếu có
    global RATE, PITCH
    if args.rate:
        RATE = args.rate
    if args.pitch:
        PITCH = args.pitch

    print(f"🎙️  AI VOICE - Kênh {CHANNEL_NAME}")
    print(f"   Giọng: Nam trầm (NamMinh Neural)")
    print(f"{'═' * 50}\n")

    if args.text:
        # Đọc text trực tiếp
        output_path = os.path.join(AUDIO_OUTPUT_DIR, "quick_read.mp3")
        print(f"📝 Text: {args.text[:100]}...")
        generate_audio_sync(args.text, output_path)
        print(f"✅ Đã lưu: {output_path}")

    elif args.file:
        # Đọc file cụ thể
        if not os.path.exists(args.file):
            print(f"❌ Không tìm thấy file: {args.file}")
            return
        process_content_file(args.file)

    elif args.all_podcast:
        # Tạo audio cho tất cả podcast
        files = glob.glob("output/podcast/*.md")
        unprocessed = []
        for f in files:
            base = os.path.splitext(os.path.basename(f))[0]
            if not os.path.exists(os.path.join(AUDIO_OUTPUT_DIR, f"{base}.mp3")):
                unprocessed.append(f)

        if not unprocessed:
            print("✅ Tất cả podcast đã có audio rồi!")
            return

        print(f"📂 Tìm thấy {len(unprocessed)} podcast chưa có audio\n")
        for i, filepath in enumerate(unprocessed):
            print(f"\n{'─' * 50}")
            print(f"📌 [{i + 1}/{len(unprocessed)}]")
            process_content_file(filepath)

    elif args.all:
        # Tạo audio cho TẤT CẢ content
        unprocessed = find_unprocessed_files()
        if not unprocessed:
            print("✅ Tất cả content đã có audio!")
            return

        print(f"📂 Tìm thấy {len(unprocessed)} file chưa có audio\n")
        for i, filepath in enumerate(unprocessed):
            print(f"\n{'─' * 50}")
            print(f"📌 [{i + 1}/{len(unprocessed)}]")
            process_content_file(filepath)

    else:
        # Mặc định: đọc file mới nhất
        latest = find_latest_podcast()
        if not latest:
            print("📂 Chưa có content nào. Chạy 'python agent.py run' trước.")
            return

        print(f"🔍 File mới nhất: {latest}\n")
        process_content_file(latest)

    print(f"\n{'═' * 50}")
    print(f"🏁 XONG! Audio sẵn sàng tại: ./{AUDIO_OUTPUT_DIR}/")
    print(f"{'═' * 50}")


if __name__ == "__main__":
    main()
