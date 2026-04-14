import argparse
import os
import sys

from pdf_reader import extract_text, extract_sections, chunk_text, sanitize_name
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
    parser.add_argument(
        "--sections",
        action="store_true",
        help=(
            "Split output by section/chapter. Each section is saved as "
            "<n>.<title>.mp3 inside a subdirectory named after the PDF."
        ),
    )
    parser.add_argument(
        "--ollama-url",
        default="http://localhost:11434",
        dest="ollama_url",
        help=(
            "Base URL of a local Ollama instance used to improve section titles "
            "when the PDF provides no usable name (default: http://localhost:11434)"
        ),
    )

    args = parser.parse_args()

    pdf_path = os.path.abspath(args.path)
    if not os.path.isfile(pdf_path):
        print(f"Error: File not found: {pdf_path}", file=sys.stderr)
        sys.exit(1)

    voice = parse_voice(args.voice)
    voice_label = (
        args.voice if isinstance(voice, str)
        else ", ".join(f"{k}:{v*100:.0f}%" for k, v in voice.items())
    )

    if args.sections:
        _run_sections(args, pdf_path, voice, voice_label)
    else:
        _run_single(args, pdf_path, voice, voice_label)


def _run_single(args, pdf_path: str, voice, voice_label: str) -> None:
    output_path = os.path.abspath(args.output) if args.output else os.path.splitext(pdf_path)[0] + ".mp3"

    print(f"Extracting text from: {pdf_path}")
    text = extract_text(pdf_path)
    if not text.strip():
        print("Error: No text extracted from PDF.", file=sys.stderr)
        sys.exit(1)

    chunks = chunk_text(text, max_chars=args.chunk_size)
    print(f"Text split into {len(chunks)} chunks.")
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


def _run_sections(args, pdf_path: str, voice, voice_label: str) -> None:
    from ollama_client import suggest_name

    # Output directory: --output if given, otherwise <pdf_name>/ next to the PDF
    if args.output:
        out_dir = os.path.abspath(args.output)
    else:
        out_dir = os.path.splitext(pdf_path)[0]
    os.makedirs(out_dir, exist_ok=True)

    print(f"Extracting sections from: {pdf_path}")
    sections = extract_sections(pdf_path)
    if not sections:
        print("Error: No sections found in PDF.", file=sys.stderr)
        sys.exit(1)
    print(f"Found {len(sections)} section(s). Output → {out_dir}")
    print(f"Voice: {voice_label}, speed: {args.speed}")

    for sec in sections:
        title = sec["title"]
        if _is_poor_title(title):
            improved = suggest_name(sec["text"], args.ollama_url)
            if improved:
                print(f"  Ollama renamed '{title}' → '{improved}'")
                title = improved
        safe = sanitize_name(title)
        mp3_path = os.path.join(out_dir, f"{sec['index']:02d}.{safe}.mp3")
        chunks = chunk_text(sec["text"], max_chars=args.chunk_size)
        print(f"[{sec['index']}/{len(sections)}] {title} ({len(chunks)} chunks) → {os.path.basename(mp3_path)}")
        synthesize(
            chunks,
            output_path=mp3_path,
            voice=voice,
            speed=args.speed,
            lang=args.lang,
            device=args.device,
            bitrate=args.bitrate,
        )


def _is_poor_title(title: str) -> bool:
    """Return True when a title is too vague to be useful as a filename."""
    t = title.strip()
    return not t or len(t) < 3 or t.isdigit()


if __name__ == "__main__":
    main()
