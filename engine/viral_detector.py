"""
Viral moment detector - analyzes transcript to find engaging segments.
Uses heuristics: hooks, questions, emotional keywords, energy spikes.
"""
import re
from typing import List, Dict


# Viral trigger keywords (Indonesian + English)
HOOK_KEYWORDS = [
    # Questions/curiosity
    "kenapa", "gimana", "mengapa", "bagaimana", "siapa", "kapan", "why", "how", "what", "who",
    # Emotional
    "gila", "anjir", "sumpah", "astaga", "parah", "wow", "amazing", "crazy", "insane", "shocking",
    # Controversy
    "kontroversial", "debat", "salah", "benar", "vs", "melawan", "against", "controversial",
    # Money/success
    "untung", "rugi", "sukses", "gagal", "uang", "juta", "miliar", "money", "profit", "loss",
    # Secrets/tips
    "rahasia", "tips", "trik", "hack", "cara", "secret", "hidden", "revealed",
]

NEGATIVE_KEYWORDS = [
    # Filler/boring
    "jadi", "gitu", "terus", "itu", "ini", "ya", "sih", "deh",
    "so", "like", "um", "uh", "basically",
]


def calculate_energy(segment: Dict) -> float:
    """
    Calculate energy score for a segment (0-1).
    Higher = more engaging/viral potential.
    """
    text = segment.get("text", "").lower()
    words = segment.get("words", [])
    duration = segment["end"] - segment["start"]

    if duration == 0 or not text:
        return 0.0

    score = 0.0

    # 1. Hook keyword presence
    hook_count = sum(1 for kw in HOOK_KEYWORDS if kw in text)
    score += min(hook_count * 0.15, 0.3)

    # 2. Question presence (high engagement)
    if "?" in text or any(q in text for q in ["kenapa", "gimana", "why", "how", "what"]):
        score += 0.2

    # 3. Speaking pace (words per second) - fast = energetic
    if words:
        wps = len(words) / duration
        if 2.5 <= wps <= 4.0:  # optimal viral pace
            score += 0.15
        elif wps > 4.0:  # too fast
            score += 0.05

    # 4. Word confidence (from Whisper probability)
    if words:
        avg_prob = sum(w.get("probability", 0) for w in words) / len(words)
        score += avg_prob * 0.1

    # 5. Exclamation/emphasis
    if "!" in text:
        score += 0.1

    # 6. Numbers (specificity)
    if re.search(r'\d+', text):
        score += 0.05

    # Penalties
    negative_count = sum(1 for kw in NEGATIVE_KEYWORDS if kw in text)
    score -= min(negative_count * 0.05, 0.2)

    # Too short segments are usually filler
    if duration < 2.0:
        score *= 0.5

    return max(0.0, min(score, 1.0))


def detect_viral_moments(
    segments: List[Dict],
    min_duration: float = 15.0,
    max_duration: float = 60.0,
    top_k: int = 10,
) -> List[Dict]:
    """
    Detect top viral moments from transcript segments.
    
    Returns list of moments:
        [{
            "start": 45.2,
            "end": 58.7,
            "duration": 13.5,
            "text": "...",
            "score": 0.85,
            "segments": [...]  # original segments included
        }]
    """
    # Calculate energy for each segment
    for seg in segments:
        seg["energy"] = calculate_energy(seg)

    # Sliding window to group consecutive high-energy segments
    moments = []
    i = 0
    
    while i < len(segments):
        # Start a moment if energy is decent
        if segments[i]["energy"] < 0.3:
            i += 1
            continue

        moment_start = segments[i]["start"]
        moment_segments = [segments[i]]
        total_energy = segments[i]["energy"]
        j = i + 1

        # Extend moment while energy stays reasonable
        while j < len(segments):
            duration_so_far = segments[j-1]["end"] - moment_start
            
            # Stop if too long
            if duration_so_far >= max_duration:
                break
            
            # Add segment if energy is good or gap is small
            gap = segments[j]["start"] - segments[j-1]["end"]
            if segments[j]["energy"] >= 0.25 or gap < 1.0:
                moment_segments.append(segments[j])
                total_energy += segments[j]["energy"]
                j += 1
            else:
                break

        moment_end = moment_segments[-1]["end"]
        moment_duration = moment_end - moment_start

        # Keep only if duration is reasonable
        if min_duration <= moment_duration <= max_duration:
            avg_energy = total_energy / len(moment_segments)
            moments.append({
                "start": moment_start,
                "end": moment_end,
                "duration": round(moment_duration, 2),
                "text": " ".join(s["text"] for s in moment_segments),
                "score": round(avg_energy, 3),
                "segments": moment_segments,
            })

        i = j if j > i else i + 1

    # Sort by score and return top K
    moments.sort(key=lambda m: m["score"], reverse=True)
    return moments[:top_k]
