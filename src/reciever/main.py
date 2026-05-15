import asyncio
from typing import Optional

import pyaudio

HOST = '0.0.0.0'
PORT = 9999

SAMPLE_WIDTH_TO_FORMAT = {
    1: pyaudio.paInt8,
    2: pyaudio.paInt16,
    3: pyaudio.paInt24,
    4: pyaudio.paInt32,
}

async def handle_client(reader:asyncio.StreamReader, writer:asyncio.StreamWriter, connection_info:Optional[str] = None):
    # Read 6-byte header: channels (1), sample_width (1), frame_rate (4)
    header = await reader.readexactly(6)
    channels = header[0]
    sample_width = header[1]
    frame_rate = int.from_bytes(header[2:6], 'big')
    fmt = SAMPLE_WIDTH_TO_FORMAT.get(sample_width, pyaudio.paInt16)
    print(f'[receiver] channels={channels} sample_width={sample_width} rate={frame_rate}')

    audio = pyaudio.PyAudio()
    stream = audio.open(
        format=fmt,
        channels=channels,
        rate=frame_rate,
        output=True,
    )

    try:
        while True:
            size_data = await reader.readexactly(4)
            size = int.from_bytes(size_data, 'big')
            audio_data = await reader.readexactly(size)
            stream.write(audio_data)
    except asyncio.IncompleteReadError as e:
            print(str(e))

    except Exception as e:
        print(str(e))

    finally:
        stream.stop_stream()
        stream.close()
        audio.terminate()
        writer.close()
        await writer.wait_closed()

async def main():
    server = await asyncio.start_server(handle_client, HOST, PORT)
    print(f'{HOST}:{PORT}')

    async with server:
        await server.serve_forever()

if __name__ == '__main__':
    asyncio.run(main())
