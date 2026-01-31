#!/usr/bin/env python3
"""Quick test script for Veo 3.1 video generation"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Load .env manually
env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
if os.path.exists(env_path):
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                os.environ[key.strip()] = value.strip().strip('"').strip("'")

from modules.veo_client import VeoClient

def test_veo():
    print("=" * 50)
    print("Testing Veo 3.1 Video Generation")
    print("=" * 50)

    client = VeoClient()

    if not client.api_key:
        print("ERROR: No API key found. Set GOOGLE_API_KEY or GEMINI_API_KEY in .env")
        return

    # Test prompt with audio cues
    prompt = """A futuristic cityscape at sunset. Flying cars whoosh past
    the camera with engine sounds. Ambient city noise and a gentle breeze.
    The camera slowly pans across gleaming skyscrapers."""

    print(f"\nPrompt: {prompt[:100]}...")
    print(f"Model: veo-3.1-generate-preview")
    print(f"Aspect Ratio: 16:9")
    print("\nStarting video generation (this may take a few minutes)...\n")

    result = client.generate_video(
        prompt=prompt,
        model="veo-3.1-generate-preview",
        aspect_ratio="16:9",
        output_count=1,
        generate_audio=True
    )

    print("\n" + "=" * 50)
    print("RESULT:")
    print("=" * 50)

    if result.get('success'):
        print("SUCCESS!")
        if result.get('video_url'):
            print(f"Video URL: {result['video_url']}")
        if result.get('all_videos'):
            print(f"All videos: {result['all_videos']}")
    else:
        print(f"FAILED: {result.get('error')}")

    return result

if __name__ == "__main__":
    test_veo()
