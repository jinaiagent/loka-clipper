"""
Video clipper using ffmpeg.
Cuts segments, burns subtitles, converts to vertical 9:16 format.
"""
import os
import subprocess
from typing import List, Dict


def _run_ffmpeg(args: List[str]) -> None:
    """Run ffmpeg command, raise on error."""
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + args
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {result.stderr}")


def clip_segment(
    source_path: str,
    start: float,
    end: float,
    output_path: str,
) -> str:
    """Cut a raw segment from source video (no re-encode, fast)."""
    duration = end - start
    _run_ffmpeg([
        "-ss", str(start),
        "-i", source_path,
        "-t", str(duration),
        "-c", "copy",
        output_path,
    ])
    return output_path


def to_vertical(
    source_path: str,
    output_path: str,
    blur_background: bool = True,
) -> str:
    """
    Convert video to vertical 9:16 (1080x1920).
    If blur_background: center video with blurred fill.
    Else: crop center to 9:16.
    """
    if blur_background:
        # Blurred background + centered scaled video
        vf = (
            "split[original][copy];"
            "[copy]scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,gblur=sigma=20[bg];"
            "[original]scale=1080:1920:force_original_aspect_ratio=decrease[fg];"
            "[bg][fg]overlay=(W-w)/2:(H-h)/2"
        )
    else:
        # Center crop to 9:16
        vf = "crop=ih*9/16:ih,scale=1080:1920"

    _run_ffmpeg([
        "-i", source_path,
        "-vf", vf,
        "-c:v", "h264_nvenc",  # RTX 4060 hardware encode
        "-preset", "p4",
        "-c:a", "aac",
        "-b:a", "128k",
        output_path,
    ])
    return output_path


def burn_subtitles(
    source_path: str,
    srt_path: str,
    output_path: str,
    font_size: int = 18,
) -> str:
    """Burn subtitles into video with styling."""
    # Escape path for ffmpeg subtitles filter
    srt_escaped = srt_path.replace("\\", "/").replace(":", "\\:")
    style = (
        f"FontName=Arial,FontSize={font_size},"
        "PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
        "BorderStyle=1,Outline=2,Shadow=1,"
        "Alignment=2,MarginV=80,Bold=1"
    )
    vf = f"subtitles='{srt_escaped}':force_style='{style}'"

    _run_ffmpeg([
        "-i", source_path,
        "-vf", vf,
        "-c:v", "h264_nvenc",
        "-preset", "p4",
        "-c:a", "copy",
        output_path,
    ])
    return output_path


def shift_srt_timing(segments: List[Dict], offset: float) -> List[Dict]:
    """Shift segment timestamps so clip starts at 0. For per-clip subtitles."""
    shifted = []
    for seg in segments:
        new_seg = dict(seg)
        new_seg["start"] = max(0.0, seg["start"] - offset)
        new_seg["end"] = max(0.0, seg["end"] - offset)
        shifted.append(new_seg)
    return shifted
