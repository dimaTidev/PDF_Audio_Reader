import argparse
import os
import sys

from pdf_reader import extract_text, chunk_text
from tts_engine import synthesize


def parse_voice(voice_str: str) -> str | dict[str, float]:
    """Parse voice argument.

    Single voice:  "af_heart"
    Mixed voices:  "af_heart:60,af_bella:40"  or  "af_heart:0.6,af_bella:0.4"
    Weights are normalised to sum to 1.0 automatically.
    """
    if "," not in voice_str and ":" not in voice_str:
        return voice_str  # plain single voice

    parts = [p.strip() for p in voice_str.split(",") if p.strip()]
    mix: dict[str, float] = {}
    for part in parts:
        if ":" not in part:
            raise argparse.ArgumentTypeError(
                f"Invalid voice mix entry '{part}'. Expected format: name:weight"
            )
        name, _, weight_str = part.partition(":")
        try:
            mix[name.strip()] = float(weight_str)
        except ValueError:
            raise argparse.ArgumentTypeError(
                f"Invalid weight '{weight_str}' for voice '{name}'"
            )

    total = sum(mix.values())
    if total <= 0:
        raise argparse.ArgumentTypeError("Voice weights must sum to a positive number.")
    return {k: v / total for k, v in mix.items()}


def main():
    parser = argparse.ArgumentParser(
        prog="pdfaudioreader",
        description="Convert a PDF to a high-quality local audio file.",
    )
    parser.add_argument("--path", required=True, help="Path to the input PDF file")
    parser.add_argument(
        "--output",
        default=None,
        help="Output MP3 file path (default: <pdf_name>.mp3)",
    )
    parser.add_argument(
        "--voice",
        default="af_heart",
        help=(
            "Voice name or a comma-separated mix with weights. "
            "Examples: 'af_heart'  or  'af_heart:70,af_bella:30' (default: af_heart)"
        ),
    )
    parser.add_argument(
        "--speed",
        type=float,
        default=1.0,
        help="Speech speed multiplier (default: 1.0)",
    )
    parser.add_argument(
        "--lang",
        default="a",
        help="Language code: 'a'=American English, 'b'=British English (default: a)",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=500,
        dest="chunk_size",
        help="Max characters per TTS chunk (default: 500)",
    )
    parser.add_argument(
        "--device",
        default=None,
        help="Torch device to use, e.g. 'cuda', 'cuda:1', 'cpu' (default: cuda if available, else cpu)",
    )
    parser.add_argument(
        "--bitrate",
        type=int,
        default=128,
        help="MP3 bitrate in kbps (default: 128)",
    )

    args = parser.parse_args()

    pdf_path = os.path.abspath(args.path)
    if not os.path.isfile(pdf_path):
        print(f"Error: File not found: {pdf_path}", file=sys.stderr)
        sys.exit(1)

    output_path = args.output or os.path.splitext(pdf_path)[0] + ".mp3"

    print(f"Extracting text from: {pdf_path}")
    text = extract_text(pdf_path)
    if not text.strip():
        print("Error: No text extracted from PDF.", file=sys.stderr)
        sys.exit(1)

    chunks = chunk_text(text, max_chars=args.chunk_size)
    print(f"Text split into {len(chunks)} chunks.")

    voice = parse_voice(args.voice)
    voice_label = (
        args.voice if isinstance(voice, str)
        else ", ".join(f"{k}:{v*100:.0f}%" for k, v in voice.items())
    )
    print(f"Synthesizing audio (voice={voice_label}, speed={args.speed})...")
    synthesize(
        chunks,
        output_path=output_path,
        voice=voice,
        speed=args.speed,
        lang=args.lang,
        device=args.device,
        bitrate=args.bitrate,
    )


if __name__ == "__main__":
    main()
