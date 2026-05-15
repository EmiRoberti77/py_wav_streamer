"""
receiver_async.py

Server B: receives streamed audio over UDP or TCP and plays it.

Networking uses asyncio.
Playback uses sounddevice with a normal queue.Queue.

Why not asyncio.Queue?
    The sounddevice callback runs from an audio thread, not the asyncio event loop.
    A regular queue.Queue is the simplest bridge between async networking and audio playback.

Run examples:

    python receiver_async.py --mode udp --host 0.0.0.0 --port 5000
    python receiver_async.py --mode tcp --host 0.0.0.0 --port 5000
"""

import argparse
import asyncio
import queue
import struct

import numpy as np
import sounddevice as sd

SAMPLE_RATE = 44100
CHANNELS = 2
CHUNK_FRAMES = 1024
DTYPE = "float32"

# Shared buffer between async network code and the sounddevice callback.
audio_queue: queue.Queue[np.ndarray] = queue.Queue(maxsize=100)


def audio_callback(outdata, frames, time, status):
    """Called by sounddevice whenever it needs more audio samples."""
    if status:
        print(status)

    try:
        chunk = audio_queue.get_nowait()
    except queue.Empty:
        # No network audio available: output silence.
        outdata[:] = np.zeros((frames, CHANNELS), dtype=np.float32)
        return

    # Make sure the callback always fills exactly `frames` frames.
    if len(chunk) < frames:
        padded = np.zeros((frames, CHANNELS), dtype=np.float32)
        padded[:len(chunk)] = chunk
        outdata[:] = padded
    else:
        outdata[:] = chunk[:frames]


def decode_audio_payload(payload: bytes) -> np.ndarray:
    """Convert raw float32 bytes back to a frames x channels numpy array."""
    audio = np.frombuffer(payload, dtype=np.float32)
    return audio.reshape(-1, CHANNELS)


class UdpReceiverProtocol(asyncio.DatagramProtocol):
    def datagram_received(self, data: bytes, addr):
        if len(data) < 4:
            return

        sequence = struct.unpack("!I", data[:4])[0]
        payload = data[4:]
        chunk = decode_audio_payload(payload)

        # Minimal behaviour: drop packet if our playback queue is full.
        if not audio_queue.full():
            audio_queue.put_nowait(chunk)


async def run_udp_receiver(host: str, port: int):
    loop = asyncio.get_running_loop()

    transport, _ = await loop.create_datagram_endpoint(
        lambda: UdpReceiverProtocol(),
        local_addr=(host, port),
    )

    print(f"UDP receiver listening on {host}:{port}")

    try:
        # Keep the coroutine alive forever.
        await asyncio.Future()
    finally:
        transport.close()


async def handle_tcp_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    addr = writer.get_extra_info("peername")
    print(f"TCP client connected: {addr}")

    try:
        while True:
            # TCP is a stream, so first read the fixed-size header.
            header = await reader.readexactly(8)
            sequence, payload_size = struct.unpack("!II", header)

            payload = await reader.readexactly(payload_size)
            chunk = decode_audio_payload(payload)

            if not audio_queue.full():
                audio_queue.put_nowait(chunk)

    except asyncio.IncompleteReadError:
        print(f"TCP client disconnected: {addr}")
    finally:
        writer.close()
        await writer.wait_closed()


async def run_tcp_receiver(host: str, port: int):
    server = await asyncio.start_server(handle_tcp_client, host, port)

    print(f"TCP receiver listening on {host}:{port}")

    async with server:
        await server.serve_forever()


async def main():
    parser = argparse.ArgumentParser(description="Async audio receiver")
    parser.add_argument("--mode", choices=["udp", "tcp"], required=True)
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()

    print("Starting audio output...")

    with sd.OutputStream(
        samplerate=SAMPLE_RATE,
        channels=CHANNELS,
        dtype=DTYPE,
        blocksize=CHUNK_FRAMES,
        callback=audio_callback,
    ):
        if args.mode == "udp":
            await run_udp_receiver(args.host, args.port)
        else:
            await run_tcp_receiver(args.host, args.port)


if __name__ == "__main__":
    asyncio.run(main())
