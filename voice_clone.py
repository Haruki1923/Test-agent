"""Voice Cloning cho kênh Hạ Thu - Dùng F5-TTS Vietnamese trên Hugging Face.

Cách hoạt động:
1. Bạn thu 1 đoạn audio mẫu 10-30 giây (giọng nam trầm, đọc rõ ràng)
2. Lưu file audio mẫu vào thư mục voice_sample/
3. Chạy script này → F5-TTS sẽ clone giọng và đọc content

Yêu cầu file audio mẫu:
- Định dạng: .wav hoặc .mp3
- Thời lượng: 10-30 giây
- Chất lượng: rõ ràng, ít noise
- Nội dung: đọc bất kỳ đoạn văn nào bằng tiếng Việt

Usage:
    python voice_clone.py --setup              # Hướng dẫn thu mẫu giọng
    python voice_clone.py --test               # Test với câu ngắn
    python voice_clone.py --file script.md     # Đọc file content
    python voice_clone.py --all                # Đọc tất cả content chưa có audio
"""

import argparse
import os
import re
import glob
import time

from gradio_client import Client, handle_file

# ─────────────────────────────────────────────
# CẤU HÌNH
# ─────────────────────────────────────────────

# Hugging Face Space chạy F5-TTS Vietnamese (miễn phí)
HF_SPACE = "toandev/F5-TTS-Vietnamese"

# Thư mục chứa file mẫu giọng
VOICE_SAMPLE_DIR = "voice_sample"
VOICE_SAMPLE_FILE = os.path.join(VOICE_SAMPLE_DIR, "reference.wav")

# Output
AUDIO_OUTPUT_DIR = "output/audio"

# Tên kênh
CHANNEL_NAME = "Hạ Thu"

# Transcript của file mẫu (BẮT BUỘC phải khớp với audio mẫu)
# Cập nhật biến này sau khi thu mẫu
REFERENCE_TRANSCRIPT = "xin chào, mình là hạ thu, chào mừng bạn đến với kênh của mình, nơi chúng ta cùng nhau chia sẻ những câu chuyện về cuộc sống và phát triển bản thân."


# ─────────────────────────────────────────────
# XỬ LÝ TEXT
# ─────────────────────────────────────────────


def clean_text_for_speech(text: str) -> str:
    """Làm sạch text từ markdown cho TTS."""
    # Loại bỏ YAML front matter
    text = re.sub(r"^---\n.*?---\n", "", text, flags=re.DOTALL)
    # HTML comments
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    # Markdown formatting
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"\*(.+?)\*", r"\1", text)
    text = re.sub(r"#{1,6}\s*", "", text)
    text = re.sub(r"---+", "", text)
    text = re.sub(r"\[(.+?)\]\(.+?\)", r"\1", text)
    # Stage directions
    text = re.sub(r"\[pause\s*\d*s?\]", "...", text)
    text = re.sub(r"\[nhấn mạnh\]", "", text)
    text = re.sub(r"\[giọng.*?\]", "", text)
    text = re.sub(r"\[tăng energy\]", "", text)
    text = re.sub(r"\[B-roll.*?\]", "", text)
    text = re.sub(r"\[text on screen.*?\]", "", text)
    text = re.sub(r"\[transition.*?\]", "", text)
    text = re.sub(r"\[cut to.*?\]", "", text)
    text = re.sub(r"\[music.*?\]", "", text)
    text = re.sub(r"\[Âm nhạc.*?\]", "", text)
    # Bullets
    text = re.sub(r"^\s*[-*•]\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*\d+\.\s*", "", text, flags=re.MULTILINE)
    # Placeholders
    text = re.sub(r"\[Tên Podcast Của Bạn\]", CHANNEL_NAME, text)
    text = re.sub(r"\[Tên Của Bạn\]", CHANNEL_NAME, text)
    text = re.sub(r"\[Tên podcast\]", CHANNEL_NAME, text)
    text = re.sub(r"\[Tên kênh\]", CHANNEL_NAME, text)
    # Special chars
    text = re.sub(r"[~`|\\<>{}[\]]", "", text)
    # Emoji
    text = re.sub(
        r"[\U0001F600-\U0001F64F\U0001F300-\U0001F5FF\U0001F680-\U0001F6FF"
        r"\U0001F1E0-\U0001F1FF\U00002702-\U000027B0\U0001F900-\U0001F9FF"
        r"\U0001FA00-\U0001FA6F\U0001FA70-\U0001FAFF\U00002600-\U000026FF"
        r"\U0000FE00-\U0000FE0F\U0000200D]+",
        " ", text
    )
    # Cleanup
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"  +", " ", text)
    return text.strip()


def split_text(text: str, max_chars: int = 500) -> list:
    """Chia text thành các đoạn ngắn (F5-TTS giới hạn ~200 từ mỗi lần)."""
    paragraphs = text.split("\n\n")
    chunks = []
    current = ""

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        if len(current) + len(para) + 2 <= max_chars:
            current += para + " "
        else:
            if current.strip():
                chunks.append(current.strip())
            if len(para) > max_chars:
                # Chia theo câu
                sentences = re.split(r'(?<=[.!?])\s+', para)
                current = ""
                for s in sentences:
                    if len(current) + len(s) + 1 <= max_chars:
                        current += s + " "
                    else:
                        if current.strip():
                            chunks.append(current.strip())
                        current = s + " "
            else:
                current = para + " "

    if current.strip():
        chunks.append(current.strip())

    return chunks if chunks else [text]


# ─────────────────────────────────────────────
# TẠO AUDIO VỚI VOICE CLONE
# ─────────────────────────────────────────────


def clone_voice_tts(text: str, output_path: str, reference_audio: str = None) -> str:
    """Dùng F5-TTS Vietnamese trên Hugging Face để clone voice và generate audio.

    Args:
        text: Nội dung cần đọc
        output_path: File output (.wav)
        reference_audio: File audio mẫu (.wav)

    Returns:
        Đường dẫn file audio đã tạo
    """
    if reference_audio is None:
        reference_audio = VOICE_SAMPLE_FILE

    if not os.path.exists(reference_audio):
        raise FileNotFoundError(
            f"Không tìm thấy file mẫu giọng: {reference_audio}\n"
            f"Chạy 'python voice_clone.py --setup' để xem hướng dẫn."
        )

    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    # Chia text thành chunks
    chunks = split_text(text, max_chars=500)
    print(f"   📎 {len(chunks)} đoạn cần xử lý")

    # Kết nối HF Space
    print(f"   🌐 Kết nối Hugging Face Space: {HF_SPACE}...")
    client = Client(HF_SPACE)

    temp_files = []
    for i, chunk in enumerate(chunks):
        print(f"   ⏳ Đoạn {i + 1}/{len(chunks)}...", end=" ", flush=True)

        try:
            result = client.predict(
                ref_audio_orig=handle_file(reference_audio),
                ref_text=REFERENCE_TRANSCRIPT,
                gen_text=chunk,
                speed=0.9,
                api_name="/predict",
            )

            # result là tuple (audio_path, spectrogram_path)
            if isinstance(result, tuple):
                audio_path = result[0]
            else:
                audio_path = result

            temp_files.append(audio_path)
            print("✓")

        except Exception as e:
            print(f"✗ ({str(e)[:60]})")
            # Đợi và thử lại 1 lần
            time.sleep(5)
            try:
                result = client.predict(
                    ref_audio_orig=handle_file(reference_audio),
                    ref_text=REFERENCE_TRANSCRIPT,
                    gen_text=chunk,
                    speed=0.9,
                    api_name="/predict",
                )
                if isinstance(result, tuple):
                    audio_path = result[0]
                else:
                    audio_path = result
                temp_files.append(audio_path)
                print(f"   ✓ Retry thành công")
            except Exception:
                print(f"   ⚠️ Bỏ qua đoạn {i + 1}")

        # Rate limit - đợi giữa các requests
        if i < len(chunks) - 1:
            time.sleep(3)

    if not temp_files:
        raise RuntimeError("Không generate được audio nào!")

    # Nối tất cả file audio
    import shutil
    if len(temp_files) == 1:
        shutil.copy2(temp_files[0], output_path)
    else:
        # Nối binary (WAV concat đơn giản)
        with open(output_path, "wb") as outfile:
            for f in temp_files:
                with open(f, "rb") as infile:
                    outfile.write(infile.read())

    return output_path


def process_content_file(filepath: str) -> str:
    """Đọc file content và tạo audio bằng voice clone."""
    print(f"\n📄 File: {filepath}")

    with open(filepath, "r", encoding="utf-8") as f:
        raw = f.read()

    clean = clean_text_for_speech(raw)
    words = len(clean.split())
    mins = words / 150

    print(f"   📝 {words} từ | ~{mins:.1f} phút")

    base = os.path.splitext(os.path.basename(filepath))[0]
    output_path = os.path.join(AUDIO_OUTPUT_DIR, f"{base}.wav")

    print(f"   🎙️ Generating với voice clone...")
    clone_voice_tts(clean, output_path)

    size_mb = os.path.getsize(output_path) / (1024 * 1024)
    print(f"   ✅ Lưu: {output_path} ({size_mb:.1f} MB)")
    return output_path


# ─────────────────────────────────────────────
# COMMANDS
# ─────────────────────────────────────────────


def cmd_setup():
    """Hướng dẫn thu mẫu giọng."""
    os.makedirs(VOICE_SAMPLE_DIR, exist_ok=True)

    print(f"""
🎙️  HƯỚNG DẪN THU MẪU GIỌNG CHO KÊNH "{CHANNEL_NAME}"
{'═' * 55}

Bước 1: Thu audio mẫu
─────────────────────
• Dùng app thu âm trên điện thoại hoặc máy tính
• Thời lượng: 10-30 giây
• Môi trường: yên tĩnh, không echo
• Giọng: đọc tự nhiên, trầm, rõ ràng
• Nội dung đọc (PHẢI đọc ĐÚNG câu này):

  "{REFERENCE_TRANSCRIPT}"

Bước 2: Lưu file
─────────────────
• Lưu file dưới dạng .wav (hoặc .mp3)
• Đặt tại: {VOICE_SAMPLE_FILE}

Bước 3: Test
─────────────
• Chạy: python voice_clone.py --test

{'═' * 55}
📂 Thư mục chứa mẫu: ./{VOICE_SAMPLE_DIR}/
💡 Nếu muốn đổi câu tham chiếu, sửa biến
   REFERENCE_TRANSCRIPT trong file voice_clone.py
""")


def cmd_test():
    """Test voice clone với câu ngắn."""
    if not os.path.exists(VOICE_SAMPLE_FILE):
        print(f"❌ Chưa có file mẫu giọng!")
        print(f"   Đặt file audio tại: {VOICE_SAMPLE_FILE}")
        print(f"   Chạy 'python voice_clone.py --setup' để xem hướng dẫn.")
        return

    print(f"🎙️ TEST VOICE CLONE - Kênh {CHANNEL_NAME}")
    print(f"{'═' * 50}")
    print(f"   File mẫu: {VOICE_SAMPLE_FILE}")
    print(f"   Transcript: {REFERENCE_TRANSCRIPT[:50]}...\n")

    test_text = (
        "Xin chào, mình là Hạ Thu. "
        "Hôm nay mình muốn chia sẻ với bạn về cách bắt đầu một ngày mới "
        "thật hiệu quả và tràn đầy năng lượng. "
        "Đôi khi chỉ cần thay đổi một thói quen nhỏ buổi sáng, "
        "cả ngày của bạn sẽ khác hẳn."
    )

    output = os.path.join(AUDIO_OUTPUT_DIR, "test_voice_clone.wav")
    try:
        clone_voice_tts(test_text, output)
        print(f"\n✅ Test thành công!")
        print(f"   Mở file để nghe: {output}")
    except RuntimeError:
        print(f"\n⚠️ HF Space không phản hồi (có thể đang sleeping).")
        print(f"   Giải pháp thay thế:")
        print(f"   → Dùng Google Colab (miễn phí GPU): mở file colab_voice_clone.ipynb")
        print(f"   → Upload file voice_sample/reference.wav lên Colab")
        print(f"   → Chạy từng cell để generate audio")
    except Exception as e:
        print(f"\n❌ Lỗi: {e}")


def main():
    parser = argparse.ArgumentParser(
        description=f"🎙️ Voice Clone - Kênh {CHANNEL_NAME} (F5-TTS Vietnamese)"
    )
    parser.add_argument("--setup", action="store_true", help="Hướng dẫn thu mẫu giọng")
    parser.add_argument("--test", action="store_true", help="Test voice clone")
    parser.add_argument("--file", type=str, help="File content cần đọc")
    parser.add_argument("--all", action="store_true", help="Đọc tất cả content chưa có audio")

    args = parser.parse_args()

    if args.setup:
        cmd_setup()
    elif args.test:
        cmd_test()
    elif args.file:
        if not os.path.exists(args.file):
            print(f"❌ Không tìm thấy: {args.file}")
            return
        process_content_file(args.file)
    elif args.all:
        files = glob.glob("output/**/*.md", recursive=True)
        unprocessed = []
        for f in files:
            base = os.path.splitext(os.path.basename(f))[0]
            if not os.path.exists(os.path.join(AUDIO_OUTPUT_DIR, f"{base}.wav")):
                unprocessed.append(f)

        if not unprocessed:
            print("✅ Tất cả content đã có audio!")
            return

        print(f"📂 {len(unprocessed)} file cần xử lý\n")
        for filepath in unprocessed:
            process_content_file(filepath)
    else:
        parser.print_help()
        print(f"\n💡 Bắt đầu: python voice_clone.py --setup")


if __name__ == "__main__":
    main()
