# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project overview

`oaix-audio-streaming` — a minimal Python 3.12+ asyncio TCP audio streaming experiment. A **sender** reads a WAV file in fixed-size chunks and pushes them to a **receiver**, which decodes the stream header and plays it back through PyAudio in real time. The two real modules under `src/` are the project; the directories under `samples/` are reference implementations kept around for comparison, not imports.

## Commands

The project uses `uv` (a `uv.lock` is committed and `pyproject.toml` declares no scripts/entry points). PyAudio is a runtime dependency, so it must be installable on the host.

```powershell
# Install / sync the environment
uv sync

# Run the receiver (listens on 0.0.0.0:9999) — start this FIRST
uv run python src/reciever/main.py

# Run the sender — must be run from inside src/sernder/ because
# main.py resolves the audio file with os.getcwd() + "audio/test_audio_20s.wav",
# and the writer import is a top-level `from writer.wav_streamer import ...`
cd src/sernder
uv run python main.py
```

There is no test suite, lint config, build step, or CI in this repo. Don't invent commands for these.

Note: the directory names `src/sernder/` (sender) and `src/reciever/` (receiver) are misspelled in the repo. Preserve the existing spellings when editing — paths and imports depend on them.

## Wire protocol

Sender and receiver speak a tiny custom framing over a single TCP connection. Any change to one side must be mirrored on the other.

1. **Handshake** — one 6-byte header sent once by the sender, read with `readexactly(6)` by the receiver:
   - byte 0: `channels` (uint8, big-endian)
   - byte 1: `sample_width` in bytes (uint8) — mapped to a PyAudio format via `SAMPLE_WIDTH_TO_FORMAT` in `src/reciever/main.py:9`
   - bytes 2..5: `frame_rate` (uint32, big-endian)
2. **Frames** — repeated until EOF:
   - 4 bytes: chunk size (uint32, big-endian)
   - N bytes: raw PCM audio
3. **Pacing** — the sender sleeps `CHUNK / frame_rate` seconds between frames (`src/sernder/writer/wav_streamer.py:36`) to approximate real-time playback. There is no jitter buffer, resampling, codec, or reconnect logic — see `samples/tcp_udp/README.md` for the explicit list of things this protocol intentionally omits.

The `samples/tcp/` example uses the same `[4-byte size][payload]` framing but no header — the receiver there hard-codes `paInt16 / 44100 Hz / stereo`. The `src/` implementation is the version with the runtime header.

## Architecture notes

- `WavStreamer` (`src/sernder/writer/wav_streamer.py`) owns the wave file handle and the TCP `StreamWriter`. `AudioFileInfo` is a Pydantic model populated from `wave.Wave_read` getters and is the source of truth for the header bytes. The class is intentionally single-connection and synchronous-on-construction; `start_stream()` opens the socket itself.
- `src/reciever/main.py` opens a new `PyAudio` instance per accepted connection inside `handle_client`. `IncompleteReadError` is the normal end-of-stream signal (sender closes the socket when the file ends); treat it as success, not an error.