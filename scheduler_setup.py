"""Hướng dẫn và script setup lịch chạy tự động.

Chạy file này để tạo task scheduler trên Windows
hoặc xem hướng dẫn cho cron (Linux/Mac).
"""

import os
import sys


def setup_windows_task():
    """Tạo Windows Task Scheduler để chạy agent hàng ngày."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    python_path = sys.executable
    agent_path = os.path.join(script_dir, "agent.py")

    # Tạo file batch để Task Scheduler chạy
    bat_content = f"""@echo off
cd /d "{script_dir}"
"{python_path}" "{agent_path}" schedule
"""
    bat_path = os.path.join(script_dir, "run_daily.bat")
    with open(bat_path, "w") as f:
        f.write(bat_content)

    print("📋 HƯỚNG DẪN SETUP TỰ ĐỘNG CHẠY HÀNG NGÀY (Windows)")
    print(f"{'═' * 55}")
    print()
    print(f"✅ Đã tạo file: {bat_path}")
    print()
    print("Cách 1: Dùng Task Scheduler (GUI)")
    print("─" * 40)
    print("  1. Mở Task Scheduler (tìm trong Start Menu)")
    print("  2. Click 'Create Basic Task'")
    print("  3. Đặt tên: 'Content AI Agent'")
    print("  4. Trigger: Daily, chọn giờ bạn muốn (vd: 8:00 AM)")
    print(f"  5. Action: Start a program → Browse đến: {bat_path}")
    print("  6. Finish!")
    print()
    print("Cách 2: Dùng lệnh (nhanh hơn)")
    print("─" * 40)
    print("  Chạy CMD với quyền Admin:")
    print()
    print(f'  schtasks /create /tn "ContentAIAgent" /tr "{bat_path}" /sc daily /st 08:00')
    print()
    print("  Để xoá task:")
    print('  schtasks /delete /tn "ContentAIAgent" /f')
    print()
    print("─" * 40)
    print("💡 Agent sẽ tự chạy mỗi ngày, generate 1 bài và lưu vào output/")
    print("   Mở file agent_state.json để xem lịch sử hoạt động.")


def show_cron_guide():
    """Hiển thị hướng dẫn setup cron cho Linux/Mac."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    python_path = sys.executable

    print("📋 HƯỚNG DẪN SETUP CRON (Linux/Mac)")
    print(f"{'═' * 50}")
    print()
    print("  Chạy: crontab -e")
    print("  Thêm dòng sau (chạy mỗi ngày lúc 8:00):")
    print()
    print(f"  0 8 * * * cd {script_dir} && {python_path} agent.py schedule")
    print()


if __name__ == "__main__":
    if sys.platform == "win32":
        setup_windows_task()
    else:
        show_cron_guide()
