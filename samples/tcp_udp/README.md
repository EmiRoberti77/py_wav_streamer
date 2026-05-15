# Async Audio Stream Demo

Minimal Python example for streaming a WAV audio file from Server A to Server B using asyncio.

- Sender reads a WAV file in small chunks.
- Sender transmits chunks over UDP or TCP.
- Receiver buffers chunks.
- Receiver plays audio using `sounddevice`.

The networking layer uses `asyncio`. The audio playback callback is deliberately synchronous because audio APIs expect a fast non-blocking callback.

## Install

```bash
pip install -r requirements.txt
```

## Prepare an audio file

Use a WAV file with:

- 44100 Hz sample rate
- stereo preferred
- uncompressed WAV

Put it next to `sender_async.py`, for example:

```text
audio.wav
```

## Run UDP

On Server B, the receiver:

```bash
python receiver_async.py --mode udp --host 0.0.0.0 --port 5000
```

On Server A, the sender:

```bash
python sender_async.py --mode udp --host SERVER_B_IP --port 5000 --file audio.wav
```

## Run TCP

On Server B:

```bash
python receiver_async.py --mode tcp --host 0.0.0.0 --port 5000
```

On Server A:

```bash
python sender_async.py --mode tcp --host SERVER_B_IP --port 5000 --file audio.wav
```

## Notes

UDP is lower latency but can drop packets.

TCP is reliable but can stutter if the network is unstable.

This is intentionally minimal. For production, add:

- jitter buffer with packet reordering
- resampling
- codec support such as Opus
- reconnect logic
- clock drift handling
