"""Windows varsayılan oynatma aygıtının gerçek ses düzeyi."""

import sys


def endpoint_volume(value: int | None = None) -> int | None:
    if sys.platform != "win32":
        return None
    try:
        import comtypes
        from pycaw.pycaw import AudioUtilities
    except (ImportError, OSError):
        return None
    try:
        comtypes.CoInitialize()
        try:
            endpoint = AudioUtilities.GetSpeakers().EndpointVolume
            try:
                if type(value) is int and 0 <= value <= 100:
                    endpoint.SetMasterVolumeLevelScalar(value / 100, None)
                return round(endpoint.GetMasterVolumeLevelScalar() * 100)
            finally:
                del endpoint
        finally:
            comtypes.CoUninitialize()
    except (comtypes.COMError, OSError, AttributeError):
        return None

