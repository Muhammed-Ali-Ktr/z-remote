import unittest
from unittest.mock import patch

from server.libraries import open_library
from server.microphone import Microphone


class AudioTests(unittest.TestCase):
    def test_no_speaker_fallback(self):
        with patch("sounddevice.query_devices",return_value=[{"name":"Speakers","max_output_channels":2}]), \
             patch("sounddevice.RawOutputStream") as output:
            self.assertTrue(Microphone().start(object()))
            output.assert_not_called()

    def test_audio_session(self):
        mic, owner, other = Microphone(), object(), object()
        device = {"name":"CABLE Input (VB-Audio Virtual Cable)", "index":3, "max_output_channels":2}
        with patch("sounddevice.query_devices",return_value=[device]), \
             patch("sounddevice.RawOutputStream") as output:
            self.assertIsNone(mic.start(owner))
            self.assertTrue(mic.start(other))
            mic.feed(other,b"\x03"+bytes(1920))
            self.assertFalse(mic.blocks)
            mic.feed(owner,b"\x03"+b"a"*1000)
            mic.feed(owner,b"\x03"+b"b"*920)
            buf = bytearray(1920)
            mic._play(buf,960,None,None)
            self.assertEqual(buf,b"a"*1000+b"b"*920)
            mic._play(buf,960,None,None)
            self.assertEqual(buf,bytes(1920))
            mic.feed(owner,b"\x03"+bytes(19200))
            self.assertEqual(len(mic.blocks),5)
            mic.stop(other)
            self.assertIs(mic.owner,owner)
            mic.stop(owner)
            self.assertFalse(mic.blocks)
            output.return_value.close.assert_called_once()

    @patch("server.libraries.subprocess.Popen")
    def test_only_known_libraries(self, launch):
        self.assertFalse(open_library("shell:startup"))
        self.assertFalse(open_library([]))
        launch.assert_not_called()
        with patch("server.libraries.sys.platform","win32"):
            self.assertTrue(open_library("photo"))
            launch.assert_called_once_with(["explorer.exe","shell:My Pictures"])
