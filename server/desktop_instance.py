"""Windows masaüstü uygulamasını aynı oturumda yeniden açma sinyali."""

from __future__ import annotations

import ctypes
import hashlib
import os
from contextlib import contextmanager
from ctypes import wintypes
from collections.abc import Callable, Iterator


@contextmanager
def desktop_instance(executable: str, port: int) -> Iterator[Callable[[], bool] | None]:
    """İlk pencereye bildirim okuyucusu verir, sonraki açılışlarda pencereyi çağırır."""
    if os.name != "nt":
        yield lambda: False
        return

    path = os.path.normcase(os.path.realpath(executable))
    identity = hashlib.sha256(os.fsencode(path)).hexdigest()
    name = f"Local\\Z-Remote-{identity}-{port}"
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateEventW.argtypes = (ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR)
    kernel.CreateEventW.restype = wintypes.HANDLE
    kernel.SetEvent.argtypes = (wintypes.HANDLE,)
    kernel.SetEvent.restype = wintypes.BOOL
    kernel.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel.CloseHandle.restype = wintypes.BOOL

    ctypes.set_last_error(0)
    handle = kernel.CreateEventW(None, False, False, name)
    last_error = ctypes.get_last_error()
    if not handle:
        raise ctypes.WinError(last_error)
    try:
        if last_error == 183:  # ERROR_ALREADY_EXISTS
            if not kernel.SetEvent(handle):
                raise ctypes.WinError(ctypes.get_last_error())
            yield None
        else:
            def consume_show_request() -> bool:
                return kernel.WaitForSingleObject(handle, 0) == 0  # WAIT_OBJECT_0

            yield consume_show_request
    finally:
        kernel.CloseHandle(handle)
