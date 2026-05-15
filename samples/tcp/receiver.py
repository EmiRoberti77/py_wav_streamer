import asyncio
import wave
import pyaudio

HOST = "0.0.0.0"
PORT = 9999

FORMAT = pyaudio.paInt16
CHANNELS = 2
RATE = 44100

async def handle_client(reader, writer):
    p = pyaudio.PyAudio()

    stream = p.open(
        format=FORMAT,
        channels=CHANNELS,
        rate=RATE,
        output=True
    )

    print("Receiving audio...")

    try:
        while True:
            size_data = await reader.readexactly(4)
            size = int.from_bytes(size_data, "big")

            audio_data = await reader.readexactly(size)

            stream.write(audio_data)

    except asyncio.IncompleteReadError:
        print("Connection closed.")

    stream.stop_stream()
    stream.close()
    p.terminate()

async def main():
    server = await asyncio.start_server(handle_client, HOST, PORT)

    print(f"Listening on {HOST}:{PORT}")

    async with server:
        await server.serve_forever()

asyncio.run(main())
