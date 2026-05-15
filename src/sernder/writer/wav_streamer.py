import asyncio
import wave
from pydantic import BaseModel, PositiveInt

class AudioFileInfo(BaseModel):
    channels: PositiveInt = PositiveInt(1)
    comp_name: str = str()
    total_frames: int = PositiveInt(0)
    frame_rate: int = PositiveInt(0)
    sample_width: PositiveInt = PositiveInt(2)

class WavStreamer():
    def __init__(self, file_path:str, host:str, port:int):
        self.file_path = file_path
        self.host = host
        self.port = port
        self.wav_file = wave.open(file_path, 'rb')
        self.chunk = 1024

    @property
    def audio_file_info(self):
        return AudioFileInfo(
            channels=self.wav_file.getnchannels(),
            comp_name=self.wav_file.getcompname(),
            total_frames=self.wav_file.getnframes(),
            frame_rate=self.wav_file.getframerate(),
            sample_width=self.wav_file.getsampwidth(),
        )

    def log(self, message:str):
        print(f'[streamer]:{message}')

    async def start_stream(self):
        _reader , _writer = await asyncio.open_connection(self.host, self.port)
        audio_file = self.audio_file_info
        interval = self.chunk / audio_file.frame_rate

        # Send 6-byte header: channels (1), sample_width (1), frame_rate (4)
        header = (
            audio_file.channels.to_bytes(1, byteorder='big') +
            audio_file.sample_width.to_bytes(1, byteorder='big') +
            audio_file.frame_rate.to_bytes(4, byteorder='big')
        )
        self.log(f'[streamer:header:{header}]')
        _writer.write(header)
        await _writer.drain()
        self.log(f'[header sent] channels={audio_file.channels} sample_width={audio_file.sample_width} rate={audio_file.frame_rate}')

        while True:
            data: bytes = self.wav_file.readframes(self.chunk)
            if not data:
                self.log(f'[data break]:{data}')
                break

            byte_len = len(data).to_bytes(4, byteorder='big')
            self.log(f'[byte_len:{byte_len}]')
            # protocol TCP / sent byte length, then message
            _writer.write(byte_len)
            _writer.write(data)
            await _writer.drain()
            # hold sending data based on chunk / framerate
            await asyncio.sleep(interval)
            self.log(f'[sleet:{interval:.3f}s]')

        self.log(f'[streamer:completed]')
        _writer.close()
        await _writer.wait_closed()
        self.log(f'[streamer:writer_closed]')

