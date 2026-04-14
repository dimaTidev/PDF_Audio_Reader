import numpy as np
import soundfile as sf
from kokoro import KPipeline


SAMPLE_RATE = 24000  # Kokoro native sample rate


def synthesize(
    chunks: list[str],
    output_path: str,
    voice: str = "af_heart",
    speed: float = 1.0,
    lang: str = "a",
) -> None:
    pipeline = KPipeline(lang_code=lang)
    audio_parts: list[np.ndarray] = []

    total = len(chunks)
    for i, chunk in enumerate(chunks, 1):
        print(f"  [{i}/{total}] Synthesizing chunk...", end="\r")
        for _, _, audio in pipeline(chunk, voice=voice, speed=speed):
            if audio is not None and len(audio) > 0:
                audio_parts.append(audio)

    print()  # newline after progress
    if not audio_parts:
        raise RuntimeError("TTS produced no audio output.")

    combined = np.concatenate(audio_parts)
    sf.write(output_path, combined, SAMPLE_RATE)
    print(f"Saved: {output_path}")
