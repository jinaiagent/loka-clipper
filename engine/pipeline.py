"""
Main pipeline orchestrator for Loka Clipper.
Ties together: download -> transcribe -> detect -> clip.
"""
import os
import json
from typing import Callable, List, Dict

import downloader
import transcriber
import viral_detector
import clipper


def process_video(
    url: str,
    work_dir: str,
    output_dir: str,
    model_size: str = "large-v3",
    device: str = "cuda",
    top_k: int = 10,
    vertical: bool = True,
    burn_subs: bool = True,
    on_progress: Callable[[str, float], None] = None,
) -> Dict:
    """
    Full pipeline: YouTube URL -> viral clips.

    on_progress(stage, percent) callback for UI updates.
    Returns dict with clips list and metadata.
    """
    def progress(stage, pct):
        if on_progress:
            on_progress(stage, pct)

    os.makedirs(work_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)

    # 1. Download
    progress("download", 0.0)
    video = downloader.download_video(url, work_dir)
    progress("download", 1.0)

    # 2. Transcribe
    progress("transcribe", 0.0)
    segments = transcriber.transcribe(
        video["path"], model_size=model_size, device=device
    )
    progress("transcribe", 1.0)

    # Save full transcript
    transcriber.save_srt(
        segments, os.path.join(work_dir, f"{video['id']}_full.srt")
    )

    # 3. Detect viral moments
    progress("detect", 0.0)
    moments = viral_detector.detect_viral_moments(segments, top_k=top_k)
    progress("detect", 1.0)

    # 4. Clip each moment
    clips = []
    for idx, moment in enumerate(moments):
        progress("clip", idx / max(len(moments), 1))

        clip_id = f"{video['id']}_clip{idx+1}"
        raw_clip = os.path.join(work_dir, f"{clip_id}_raw.mp4")
        final_clip = os.path.join(output_dir, f"{clip_id}.mp4")

        # Cut raw segment
        clipper.clip_segment(
            video["path"], moment["start"], moment["end"], raw_clip
        )

        current = raw_clip

        # Convert to vertical
        if vertical:
            vert_clip = os.path.join(work_dir, f"{clip_id}_vert.mp4")
            clipper.to_vertical(current, vert_clip)
            current = vert_clip

        # Burn subtitles
        if burn_subs:
            shifted = clipper.shift_srt_timing(
                moment["segments"], moment["start"]
            )
            clip_srt = os.path.join(work_dir, f"{clip_id}.srt")
            transcriber.save_srt(shifted, clip_srt)
            clipper.burn_subtitles(current, clip_srt, final_clip)
        else:
            os.replace(current, final_clip)

        clips.append({
            "id": clip_id,
            "path": final_clip,
            "start": moment["start"],
            "end": moment["end"],
            "duration": moment["duration"],
            "score": moment["score"],
            "text": moment["text"],
        })

    progress("clip", 1.0)

    result = {
        "video": video,
        "clips": clips,
        "total_clips": len(clips),
    }

    # Save manifest (fixed name so Rust backend can find it)
    with open(os.path.join(output_dir, "manifest.json"), "w") as f:
        json.dump(result, f, indent=2, ensure_ascii=False, default=str)

    return result


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Loka Clipper engine")
    parser.add_argument("--url", required=True, help="YouTube URL")
    parser.add_argument("--work-dir", required=True, help="Working directory")
    parser.add_argument("--output-dir", required=True, help="Output directory")
    parser.add_argument("--device", default="cuda", choices=["cuda", "cpu"])
    parser.add_argument("--model-size", default="large-v3")
    parser.add_argument("--top-k", type=int, default=10)
    parser.add_argument("--vertical", action="store_true")
    parser.add_argument("--burn-subs", action="store_true")
    args = parser.parse_args()

    def cli_progress(stage, pct):
        # Rust backend parses these lines: [stage] NN%
        print(f"[{stage}] {pct*100:.0f}%", flush=True)

    res = process_video(
        args.url,
        work_dir=args.work_dir,
        output_dir=args.output_dir,
        model_size=args.model_size,
        device=args.device,
        top_k=args.top_k,
        vertical=args.vertical,
        burn_subs=args.burn_subs,
        on_progress=cli_progress,
    )
    print(f"\nDone! {res['total_clips']} clips created:", flush=True)
    for c in res["clips"]:
        print(f"  {c['id']} (score {c['score']}) - {c['text'][:60]}...", flush=True)
