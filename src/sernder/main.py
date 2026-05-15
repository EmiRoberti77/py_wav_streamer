import asyncio
import os
from writer.wav_streamer import WavStreamer, AudioFileInfo

AUDIO_FILE = os.path.join(os.getcwd(), 'audio', 'test_audio_20s.wav')
HOST = '127.0.0.1'
PORT = 9999
CHUNK = 1024

async def main():
    if os.path.exists(AUDIO_FILE):
        print('Audio file exists')

    streamer = WavStreamer(AUDIO_FILE, HOST, PORT)
    audio_file_info = streamer.audio_file_info
    print(f'{audio_file_info}')
    await streamer.start_stream()


if __name__ == "__main__":
    asyncio.run(main())