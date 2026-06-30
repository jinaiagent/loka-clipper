"""
Transcriber using faster-whisper with CUDA GPU acceleration.
On RTX 4060 with large-v3 model, expect ~10x realtime speed.
"""
import os
from typing import Generator
from faster_whisper import WhisperModel


# Cache loaded model across calls
_model_cache: dict = {}


def load_model(model_size: str = "large-v3", device: str = "cuda") -> WhisperModel:
    """
    Load Whisper model. Cached after first load.
    model_size options: tiny, base, small, medium, large-v3
    device options: cuda (RTX 4060), cpu
    """
    key = f"{model_size}_{device}"
    if key not in _model_cache:
        compute_type = "float16" if device == "cuda" else "int8"
        _model_cache[key] = WhisperModel(
            model_size,
            device=device,
            compute_type=compute_type,
            download_root=os.path.join(
                os.path.dirname(__file__), "..", "models"
            ),
        )
    return _model_cache[key]


def transcribe(
    audio_path: str,
    model_size: str = "large-v3",
    device: str = "cuda",
    language: str = None,  # None = auto-detect
) -> list[dict]:
    """
    Transcribe audio/video file.
    Returns list of segments:
        [{"start": 0.0, "end": 3.5, "text": "Hello world"}, ...]
    """
    model = load_model(model_size, device)

    segments_gen, info = model.transcribe(
        audio_path,
        language=language,
        beam_size=5,
        word_timestamps=True,
        vad_filter=True,           # skip silence automatically
        vad_parameters={
            "min_silence_duration_ms": 500,
        },
    )

    segments = []
    for seg in segments_gen:
        segments.append({
            "start": round(seg.start, 3),
            "end": round(seg.end, 3),
            "text": seg.text.strip(),
            "words": [
                {
                    "start": round(w.start, 3),
                    "end": round(w.end, 3),
                    "word": w.word,
                    "probability": round(w.probability, 3),
                }
                for w in (seg.words or [])
            ],
        })

    return segments


def segments_to_srt(segments: list[dict]) -> str:
    """Convert segment list to SRT subtitle format."""

    def fmt_time(seconds: float) -> str:
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        ms = int((seconds % 1) * 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    lines = []
    for i, seg in enumerate(segments, 1):
        lines.append(str(i))
        lines.append(f"{fmt_time(seg['start'])} --> {fmt_time(seg['end'])}")
        lines.append(seg["text"])
        lines.append("")

    return "\n".join(lines)


def save_srt(segments: list[dict], output_path: str) -> str:
    """Save segments as .srt file. Returns output path."""
    srt_content = segments_to_srt(segments)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(srt_content)
    return output_path
