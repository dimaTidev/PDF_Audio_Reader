# PDF Audio Reader

Converts a PDF to a high-quality MP3 audio file using local TTS (Kokoro).

## Install

Requires Python 3.12+ and [uv](https://github.com/astral-sh/uv).

```bash
uv sync
```

## Usage

```bash
uv run main.py --path book.pdf
uv run main.py --path book.pdf --output audiobook.mp3 --voice af_heart --speed 1.2
uv run main.py --path paper.pdf --voice bf_emma --lang b --chunk-size 300

# MP3 bitrate (default 128 kbps)
uv run main.py --path book.pdf --bitrate 96   # smaller file
uv run main.py --path book.pdf --bitrate 192  # higher quality

# Force a specific GPU (default is cuda if available, else cpu)
uv run main.py --path book.pdf --device cuda
uv run main.py --path book.pdf --device cuda:1  # second GPU
uv run main.py --path book.pdf --device cpu     # force CPU
```

### Voice mixing

Blend multiple voices by passing a comma-separated list of `name:weight` pairs.
Weights can be percentages or decimals — they are normalized automatically.

```bash
# 60/40 blend of two voices
uv run main.py --path book.pdf --voice "af_heart:60,af_bella:40"

# Three-way blend
uv run main.py --path book.pdf --voice "af_heart:50,af_bella:30,af_sky:20"

# Decimals work too
uv run main.py --path book.pdf --voice "af_heart:0.6,af_bella:0.4"

# Weights don't need to sum to 100 — they are normalized
uv run main.py --path book.pdf --voice "af_heart:2,am_adam:1"
```

## Parameters

| Flag | Default | Description |
|------|---------|-------------|
| `--path` | *(required)* | Path to the input PDF |
| `--output` | `<pdf_name>.mp3` | Output MP3 file path |
| `--voice` | `af_heart` | Voice name or a weighted mix (see below) |
| `--speed` | `1.0` | Speech speed multiplier |
| `--lang` | `a` | `a` = American English, `b` = British English |
| `--chunk-size` | `500` | Max characters per TTS chunk |
| `--bitrate` | `128` | MP3 bitrate in kbps (e.g. `96`, `128`, `192`, `320`) |
| `--device` | auto | Torch device: `cuda`, `cuda:1`, `cpu` (defaults to `cuda` if available) |

### `--voice` syntax

| Format | Example | Result |
|--------|---------|--------|
| Single voice | `af_heart` | Uses that voice only |
| Equal mix | `af_heart,af_bella` | 50/50 blend (Kokoro built-in) |
| Weighted mix | `af_heart:70,af_bella:30` | 70% / 30% blend |
| Decimal weights | `af_heart:0.7,af_bella:0.3` | Same as above |
| Three voices | `af_heart:50,af_bella:30,af_sky:20` | Weighted three-way blend |

### Available voices

| Voice | Gender | Accent |
|-------|--------|--------|
| `af_heart` | F | American |
| `af_bella` | F | American |
| `af_sky` | F | American |
| `af_nova` | F | American |
| `am_adam` | M | American |
| `am_echo` | M | American |
| `bf_emma` | F | British |
| `bm_george` | M | British |
