"""
sender_async.py

Server A: reads a WAV file and streams it to Server B using UDP or TCP.

This example keeps the packet format very simple:

UDP packet:
    4 bytes sequence number + raw float32 stereo audio bytes

TCP packet:
    4 bytes sequence number + 4 bytes payload size + raw float32 stereo audio bytes

Run examples:

    python sender_async.py --mode udp --host 192.168.1.20 --port 5000 --file audio.wav
    python sender_async.py --mode tcp --host 192.168.1.20 --port 5000 --file audio.wav
"""

import argparse
import asyncio
import socket
import struct

import numpy as np
import soundfile as sf

CHUNK_FRAMES = 1024
EXPECTED_SAMPLE_RATE = 44100
EXPECTED_CHANNELS = 2


def load_wav(path: str) -> tuple[np.ndarray, int]:
    """Load a WAV file as float32 audio with shape: frames x channels."""
    audio, sample_rate = sf.read(path, dtype="float32", always_2d=True)

    # Convert mono to stereo so the receiver can stay simple.
    if audio.shape[1] == 1:
        audio = np.repeat(audio, 2, axis=1)

    if audio.shape[1] != EXPECTED_CHANNELS:
        raise ValueError(f"Expected {EXPECTED_CHANNELS} channels, got {audio.shape[1]}")

    if sample_rate != EXPECTED_SAMPLE_RATE:
        raise ValueError(
            f"Expected {EXPECTED_SAMPLE_RATE} Hz WAV. Got {sample_rate} Hz. "
            "For this minimal demo, convert your WAV to 44100 Hz first."
        )

    return audio, sample_rate


def iter_audio_chunks(audio: np.ndarray):
    """Yield fixed-size chunks from the audio array."""
    for start in range(0, len(audio), CHUNK_FRAMES):
        yield audio[start:start + CHUNK_FRAMES]


class UdpSenderProtocol(asyncio.DatagramProtocol):
    def connection_made(self, transport):
        self.transport = transport


async def send_udp(host: str, port: int, audio: np.ndarray, sample_rate: int):
    """Send audio chunks using asyncio UDP datagrams."""
    loop = asyncio.get_running_loop()

    transport, _ = await loop.create_datagram_endpoint(
        lambda: UdpSenderProtocol(),
        remote_addr=(host, port),
        family=socket.AF_INET,
    )

    seconds_per_chunk = CHUNK_FRAMES / sample_rate
    sequence = 0

    try:
        for chunk in iter_audio_chunks(audio):
            payload = chunk.astype(np.float32).tobytes()
            header = struct.pack("!I", sequence)
            transport.sendto(header + payload)

            sequence += 1
            await asyncio.sleep(seconds_per_chunk)
    finally:
        transport.close()


async def send_tcp(host: str, port: int, audio: np.ndarray, sample_rate: int):
    """Send audio chunks using asyncio TCP streams."""
    reader, writer = await asyncio.open_connection(host, port)

    seconds_per_chunk = CHUNK_FRAMES / sample_rate
    sequence = 0

    try:
        for chunk in iter_audio_chunks(audio):
            payload = chunk.astype(np.float32).tobytes()

            # TCP is a byte stream, so we must include the payload length.
            header = struct.pack("!II", sequence, len(payload))
            writer.write(header + payload)
            await writer.drain()

            sequence += 1
            await asyncio.sleep(seconds_per_chunk)
    finally:
        writer.close()
        await writer.wait_closed()


async def main():
    parser = argparse.ArgumentParser(description="Async audio sender")
    parser.add_argument("--mode", choices=["udp", "tcp"], required=True)
    parser.add_argument("--host", required=True, help="Receiver/server B IP address")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--file", required=True, help="Path to WAV file")
    args = parser.parse_args()

    audio, sample_rate = load_wav(args.file)

    print(f"Loaded {args.file}")
    print(f"Sample rate: {sample_rate}")
    print(f"Frames: {len(audio)}")
    print(f"Mode: {args.mode}")
    print(f"Sending to {args.host}:{args.port}")

    if args.mode == "udp":
        await send_udp(args.host, args.port, audio, sample_rate)
    else:
        await send_tcp(args.host, args.port, audio, sample_rate)


if __name__ == "__main__":
    asyncio.run(main())
