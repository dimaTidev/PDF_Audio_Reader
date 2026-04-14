# PDF Audio Reader

Converts a PDF to a high-quality audio file using local TTS (Kokoro).

## Install

Requires Python 3.12+ and [uv](https://github.com/astral-sh/uv).

```bash
uv sync
```

## Usage

```bash
uv run main.py --path book.pdf
uv run main.py --path book.pdf --output audiobook.wav --voice af_heart --speed 1.2
uv run main.py --path paper.pdf --voice bf_emma --lang b --chunk-size 300
```

## Parameters

| Flag | Default | Description |
|------|---------|-------------|
| `--path` | *(required)*  | Path to the input PDF |
| `--output` | `<pdf_name>.wav` | Output WAV file path |
| `--voice` | `af_heart` | Kokoro voice name. Can be `af_sky`, `af_bella`, `af_nova`, `am_adam`, `am_echo` |
| `--speed` | `1.0` | Speech speed multiplier |
| `--lang` | `a` | `a` = American English, `b` = British English |
| `--chunk-size` | `500` | Max characters per TTS chunk |
