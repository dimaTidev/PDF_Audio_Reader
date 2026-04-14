import argparse
import os
import sys

from pdf_reader import extract_text, chunk_text
from tts_engine import synthesize


def main():
    parser = argparse.ArgumentParser(
        prog="pdfaudioreader",
        description="Convert a PDF to a high-quality local audio file.",
    )
    parser.add_argument("--path", required=True, help="Path to the input PDF file")
    parser.add_argument(
        "--output",
        default=None,
        help="Output WAV file path (default: <pdf_name>.wav)",
    )
    parser.add_argument(
        "--voice",
        default="af_heart",
        help="Kokoro voice name (default: af_heart)",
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

    args = parser.parse_args()

    pdf_path = os.path.abspath(args.path)
    if not os.path.isfile(pdf_path):
        print(f"Error: File not found: {pdf_path}", file=sys.stderr)
        sys.exit(1)

    output_path = args.output or os.path.splitext(pdf_path)[0] + ".wav"

    print(f"Extracting text from: {pdf_path}")
    text = extract_text(pdf_path)
    if not text.strip():
        print("Error: No text extracted from PDF.", file=sys.stderr)
        sys.exit(1)

    chunks = chunk_text(text, max_chars=args.chunk_size)
    print(f"Text split into {len(chunks)} chunks.")

    print(f"Synthesizing audio (voice={args.voice}, speed={args.speed})...")
    synthesize(
        chunks,
        output_path=output_path,
        voice=args.voice,
        speed=args.speed,
        lang=args.lang,
    )


if __name__ == "__main__":
    main()
