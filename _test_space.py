"""Test which HF Space is available."""
from gradio_client import Client
import sys

spaces = [
    "toandev/F5-TTS-Vietnamese",
    "05chatgpt/vietnamese-tts",
    "whatvn/vietnamese-tts",
]

for space in spaces:
    print(f"\nTrying: {space}...", end=" ", flush=True)
    try:
        client = Client(space, download_files=False)
        print("OK!")
        # Get API info
        endpoints = client.view_api(print_info=False)
        print(f"  Endpoints available")
        # Print actual api info
        client.view_api()
        sys.exit(0)
    except Exception as e:
        print(f"FAIL ({str(e)[:60]})")

print("\nKhông có Space nào khả dụng.")
