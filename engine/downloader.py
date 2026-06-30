"""YouTube downloader using yt-dlp. Supports videos up to 4 hours."""
import os
import yt_dlp


def download_video(url: str, output_dir: str, progress_hook=None) -> dict:
    """
    Download a YouTube video to output_dir.
    Returns dict with: path, title, duration, id.
    """
    os.makedirs(output_dir, exist_ok=True)

    hooks = [progress_hook] if progress_hook else []

    ydl_opts = {
        # Prefer mp4 up to 1080p, fall back to best
        "format": "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "outtmpl": os.path.join(output_dir, "%(id)s.%(ext)s"),
        "merge_output_format": "mp4",
        "progress_hooks": hooks,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        video_id = info["id"]
        duration = info.get("duration", 0)
        title = info.get("title", "untitled")

    # Resolve final merged path
    final_path = os.path.join(output_dir, f"{video_id}.mp4")
    if not os.path.exists(final_path):
        # Fallback: find any file with the video id
        for f in os.listdir(output_dir):
            if f.startswith(video_id):
                final_path = os.path.join(output_dir, f)
                break

    return {
        "path": final_path,
        "title": title,
        "duration": duration,
        "id": video_id,
    }


def get_video_info(url: str) -> dict:
    """Fetch metadata without downloading."""
    ydl_opts = {"quiet": True, "no_warnings": True, "noplaylist": True}
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
    return {
        "title": info.get("title", "untitled"),
        "duration": info.get("duration", 0),
        "id": info.get("id"),
        "thumbnail": info.get("thumbnail"),
        "uploader": info.get("uploader"),
    }
