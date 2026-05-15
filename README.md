# OAIX Audio Streaming

Stream WAV audio files over TCP using Python's `asyncio`. A sender reads a WAV file and streams it in chunks; a receiver plays the audio in real time via PyAudio.

## How it works

```
[Sender] ──── TCP ────► [Receiver]
  6-byte header (channels, sample_width, frame_rate)
  then length-prefixed audio chunks (4-byte size + raw PCM)
```

1. The sender opens a TCP connection and first transmits a 6-byte header containing the WAV file's channel count, sample width, and frame rate.
2. It then streams raw PCM frames in 1024-frame chunks, each prefixed with a 4-byte big-endian length.
3. The receiver reads the header, configures a PyAudio output stream with the correct parameters, and plays each chunk as it arrives.

## Project structure

```
src/
  sernder/
    main.py               # Sender entry point
    writer/
      wav_streamer.py     # WavStreamer class — reads WAV and streams over TCP
    audio/
      test_audio_20s.wav  # Sample audio file for the sender
  reciever/
    main.py               # Receiver entry point — TCP server + PyAudio playback
audio/
  test_audio_20s.wav      # Top-level sample audio file
samples/
  tcp/                    # Simple synchronous TCP sender/receiver examples
  tcp_udp/                # Async TCP/UDP sender/receiver examples
```

## Requirements

- Python >= 3.12
- [uv](https://github.com/astral-sh/uv) (recommended) or pip

Dependencies (from `pyproject.toml`):

| Package | Purpose |
|---|---|
| `pyaudio` | Real-time audio playback |
| `pydantic` | WAV metadata model |
| `numpy` | Audio data processing |
| `sounddevice` | Alternative audio I/O |
| `soundfile` | Audio file reading |

## Setup

```bash
uv sync
```

Or with pip:

```bash
pip install pyaudio pydantic numpy sounddevice soundfile
```

> **Windows note**: If `pyaudio` fails to install, download the matching wheel from [https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio](https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio) and install it with `pip install <wheel_file>.whl`.

## Usage

Start the receiver first, then the sender.

**Terminal 1 — Receiver:**
```bash
cd src/reciever
python main.py
```

**Terminal 2 — Sender:**
```bash
cd src/sernder
python main.py
```

The sender connects to `127.0.0.1:9999` by default. Change `HOST` and `PORT` in `src/sernder/main.py` and `src/reciever/main.py` to stream over a network.

## Wire protocol

| Bytes | Field | Description |
|---|---|---|
| 1 | `channels` | Number of audio channels (e.g. 1 = mono, 2 = stereo) |
| 1 | `sample_width` | Bytes per sample (1 = 8-bit, 2 = 16-bit, 4 = 32-bit) |
| 4 | `frame_rate` | Sample rate in Hz (e.g. 44100), big-endian |
| 4 | `chunk_size` | Length of the following PCM chunk in bytes, big-endian |
| N | `pcm_data` | Raw PCM audio bytes |

The header is sent once at connection start; the last two rows repeat for every chunk.
