import torch
import numpy as np
import lameenc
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
    bitrate: int = 128,
) -> None:
    if device is None:
        device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Using device: {device}")
    pipeline = KPipeline(lang_code=lang, device=device)
    resolved_voice = _resolve_voice(pipeline, voice)

    encoder = lameenc.Encoder()
    encoder.set_bit_rate(bitrate)
    encoder.set_in_sample_rate(SAMPLE_RATE)
    encoder.set_channels(1)
    encoder.set_quality(2)  # 2=highest quality LAME preset

    total = len(chunks)
    wrote_any = False
    with open(output_path, "wb") as f:
        for i, chunk in enumerate(chunks, 1):
            print(f"  [{i}/{total}] Synthesizing chunk...", end="\r")
            for _, _, audio in pipeline(chunk, voice=resolved_voice, speed=speed):
                if audio is None or len(audio) == 0:
                    continue
                pcm = (audio.cpu().numpy() * 32767).astype(np.int16).tobytes()
                f.write(encoder.encode(pcm))
                wrote_any = True
        f.write(encoder.flush())

    print()  # newline after progress
    if not wrote_any:
        import os
        os.remove(output_path)
        raise RuntimeError("TTS produced no audio output.")
    print(f"Saved: {output_path}")
