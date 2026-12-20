"""List prompts offline or fill missing MP3s via the same cache as Studio."""

import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Generate missing MP3s in MinIO")
    parser.add_argument("--voxtral", action="store_true", help="Use only the new voice cache, leaving older MP3s intact")
    parser.add_argument("--limit", type=int, help="Limit prompts per language")
    args = parser.parse_args()
    prompts = json.loads(Path(__file__).with_name("diagnosis_prompts.json").read_text())
    if args.limit is not None:
        if args.limit < 1:
            parser.error("--limit must be positive")
        prompts = [p for lang in ("fr", "en") for p in
                   [entry for entry in prompts if entry["lang"] == lang][:args.limit]]
    print(f"{len(prompts)} prompts, {sum('play_note' in p['key'] for p in prompts)} notes")
    if not args.apply:
        print("Offline preview. No generation or storage access.")
        return

    from app.routers.audio_tts_router import AudioTTSRequest, speak

    provider = "mistral" if args.voxtral else "auto"
    generated = 0
    for prompt in prompts:
        try:
            result = speak(AudioTTSRequest(**prompt, provider=provider))
        except Exception as exc:
            raise SystemExit(f"Stopped at {prompt['key']} ({type(exc).__name__}). Retry to resume.") from exc
        generated += int(not result["cached"])
        if args.limit:
            print(prompt["key"], result["provider"], result["audio_url"])
    print(f"{generated} created, {len(prompts) - generated} already cached")


if __name__ == "__main__":
    main()
