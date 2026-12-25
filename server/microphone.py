"""Bounded PCM stream to VB-CABLE. Never fall back to the speakers."""
from collections import deque


class Microphone:
    def __init__(self):
        self.owner = self.stream = None
        self.blocks = deque(maxlen=5)
        self.tail = b""

    def start(self, ws):
        if self.owner is not None:
            return "Mikrofon zaten kullanımda."
        try:
            import sounddevice as sd
            try:
                devices = sd.query_devices()
            except sd.PortAudioError:
                devices = []
            candidates = [d for d in devices
                          if d["max_output_channels"] and d["name"].lower().startswith("cable input")]
            for device in candidates:
                try:
                    self.stream = sd.RawOutputStream(
                        device=device["index"], channels=1, samplerate=48000,
                        dtype="int16", blocksize=960, latency="low", callback=self._play)
                    self.stream.start()
                    self.owner = ws
                    return None
                except sd.PortAudioError:
                    if self.stream:
                        self.stream.close()
                    self.stream = None
        except (ImportError, OSError, RuntimeError, ValueError):
            pass
        return "Windows’ta VB-CABLE (CABLE Input) açılamadı. Sürücüyü kurup Z-Remote’u yeniden başlatın."

    def feed(self, ws, data):
        if data[:1] != b"\x03":
            return False
        if self.owner is ws and 1 < len(data) <= 19201 and len(data) % 2:
            buf = self.tail + data[1:]
            while len(buf) >= 1920:
                self.blocks.append(buf[:1920])
                buf = buf[1920:]
            self.tail = buf
        return True

    def _play(self, out, frames, timing, status):
        out[:] = self.blocks.popleft() if self.blocks else bytes(frames * 2)

    def stop(self, ws):
        if self.owner is ws:
            self.owner = None
            self.stream.close(ignore_errors=True)
            self.stream = None
            self.blocks.clear()
            self.tail = b""
