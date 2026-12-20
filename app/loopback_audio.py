"""WASAPI system playback capture without a virtual audio cable."""
import numpy as np
import pyaudiowpatch as pyaudio

def devices():
    with pyaudio.PyAudio() as host:
        return [device['name'] for device in host.get_loopback_device_info_generator()]

class Loopback:
    def __init__(self, name, publish):
        self.host=pyaudio.PyAudio()
        self.stream=None
        try:
            if name is None:
                device=self.host.get_default_wasapi_loopback()
            else:
                matches=[d for d in self.host.get_loopback_device_info_generator() if d['name']==name]
                if not matches:raise RuntimeError('ไม่พบอุปกรณ์เล่นเสียงที่เลือก')
                device=matches[0]
            self.rate=int(device['defaultSampleRate'])
            channels=int(device['maxInputChannels'])
            def capture(data,count,clock,status):
                if status:
                    # A discontinuity is silence, not a reason to reuse the previous envelope.
                    publish(np.zeros((0,channels),dtype=np.float32),None)
                elif data:
                    publish(np.frombuffer(data,dtype=np.float32).reshape(-1,channels),None)
                return (None,pyaudio.paContinue)
            self.stream=self.host.open(format=pyaudio.paFloat32,channels=channels,rate=self.rate,
                input=True,input_device_index=device['index'],frames_per_buffer=max(1,self.rate//10),
                stream_callback=capture,start=False)
        except BaseException:
            self.close()
            raise

    def start(self):
        self.stream.start_stream()

    def is_active(self):
        return self.stream is not None and self.stream.is_active()

    def close(self):
        try:
            if self.stream is not None:
                self.stream.close()
                self.stream=None
        finally:
            self.host.terminate()
