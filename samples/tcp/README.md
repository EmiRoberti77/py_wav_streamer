# Simple Async TCP Audio Stream

This is the simplest possible real-time TCP audio streaming example.

## Install

```bash
pip install pyaudio
```

## Files

- `sender.py` = streams a WAV file
- `receiver.py` = receives and plays audio

## IMPORTANT

Use a WAV file with:

- 44.1kHz
- stereo
- 16-bit PCM

Rename your WAV file to:

```text
test.wav
```

and place it beside `sender.py`.

---

# Run

## On Receiver Machine

```bash
python receiver.py
```

## On Sender Machine

Edit:

```python
HOST = "127.0.0.1"
```

to the receiver IP address.

Then run:

```bash
python sender.py
```

---

# How it works

Sender:

```text
WAV file -> TCP socket -> network
```

Receiver:

```text
network -> speaker output
```

Each packet is:

```text
[4 byte packet size][audio bytes]
```

This is intentionally minimal so you can build your own protocol later.
