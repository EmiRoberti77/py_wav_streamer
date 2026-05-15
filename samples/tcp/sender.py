import asyncio
import wave

HOST = "127.0.0.1"   # Change to receiver IP
PORT = 9999

CHUNK = 1024

async def main():
    reader, writer = await asyncio.open_connection(HOST, PORT)

    wav = wave.open("test.wav", "rb")

    print("Streaming audio...")

    while True:
        data = wav.readframes(CHUNK)

        if not data:
            break

        # Send packet size first
        writer.write(len(data).to_bytes(4, "big"))
        writer.write(data)

        await writer.drain()

        # simulate realtime streaming
        await asyncio.sleep(CHUNK / wav.getframerate())

    print("Done.")

    writer.close()
    await writer.wait_closed()

asyncio.run(main())
