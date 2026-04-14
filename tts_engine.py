import torch
import numpy as np
import soundfile as sf
from kokoro import KPipeline


SAMPLE_RATE = 24000  # Kokoro native sample rate


def _resolve_voice(pipeline: KPipeline, voice: str | dict[str, float]) -> str | torch.FloatTensor:
    """Return a single voice name (str) or a weighted blended voice tensor."""
    if isinstance(voice, str):
        return voice
    # Weighted blend: load each voice tensor and compute weighted sum
    tensors = [(pipeline.load_voice(name), weight) for name, weight in voice.items()]
    blended = sum(t * w for t, w in tensors)
    return blended


def synthesize(
    chunks: list[str],
    output_path: str,
    voice: str | dict[str, float] = "af_heart",
    speed: float = 1.0,
    lang: str = "a",
    device: str | None = None,
) -> None:
    if device is None:
        device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Using device: {device}")
    pipeline = KPipeline(lang_code=lang, device=device)
    resolved_voice = _resolve_voice(pipeline, voice)
    audio_parts: list[np.ndarray] = []

    total = len(chunks)
    for i, chunk in enumerate(chunks, 1):
        print(f"  [{i}/{total}] Synthesizing chunk...", end="\r")
        for _, _, audio in pipeline(chunk, voice=resolved_voice, speed=speed):
            if audio is not None and len(audio) > 0:
                audio_parts.append(audio)

    print()  # newline after progress
    if not audio_parts:
        raise RuntimeError("TTS produced no audio output.")

    combined = np.concatenate(audio_parts)
    sf.write(output_path, combined, SAMPLE_RATE)
    print(f"Saved: {output_path}")
