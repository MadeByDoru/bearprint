"""Windows: talk to the printer through Windows' own USB printer driver (usbprint.sys), so no
Zadig/WinUSB swap is needed. Device offers the same write/read calls pp.py uses on a pyusb device.
Run directly to list matching printers (smoke test of the Windows API calls)."""
import ctypes, time
from ctypes import wintypes as w
import usb.core

USBPRINT = (0x28D78FAD, 0x5A12, 0x11D1, (0xAE, 0x5B, 0x00, 0x00, 0xF8, 0x03, 0xA8, 0xC2))   # GUID_DEVINTERFACE_USBPRINT


class GUID(ctypes.Structure):
    _fields_ = [("d1", ctypes.c_uint32), ("d2", ctypes.c_uint16), ("d3", ctypes.c_uint16), ("d4", ctypes.c_ubyte * 8)]


class IFACE(ctypes.Structure):                                  # SP_DEVICE_INTERFACE_DATA
    _fields_ = [("cbSize", ctypes.c_uint32), ("guid", GUID), ("flags", ctypes.c_uint32), ("reserved", ctypes.c_size_t)]


class OVERLAPPED(ctypes.Structure):
    _fields_ = [("internal", ctypes.c_size_t), ("internal_high", ctypes.c_size_t),
                ("offset", ctypes.c_uint32), ("offset_high", ctypes.c_uint32), ("event", ctypes.c_void_p)]


k32 = ctypes.WinDLL("kernel32", use_last_error=True)
sa = ctypes.WinDLL("setupapi", use_last_error=True)
P = ctypes.POINTER
sa.SetupDiGetClassDevsW.restype = w.HANDLE
sa.SetupDiGetClassDevsW.argtypes = [P(GUID), w.LPCWSTR, w.HWND, w.DWORD]
sa.SetupDiEnumDeviceInterfaces.argtypes = [w.HANDLE, ctypes.c_void_p, P(GUID), w.DWORD, P(IFACE)]
sa.SetupDiGetDeviceInterfaceDetailW.argtypes = [w.HANDLE, P(IFACE), ctypes.c_void_p, w.DWORD, P(w.DWORD), ctypes.c_void_p]
sa.SetupDiDestroyDeviceInfoList.argtypes = [w.HANDLE]
k32.CreateFileW.restype = w.HANDLE
k32.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, w.DWORD, w.HANDLE]
k32.CreateEventW.restype = w.HANDLE
k32.CreateEventW.argtypes = [ctypes.c_void_p, w.BOOL, w.BOOL, w.LPCWSTR]
k32.ReadFile.argtypes = k32.WriteFile.argtypes = [w.HANDLE, ctypes.c_void_p, w.DWORD, ctypes.c_void_p, P(OVERLAPPED)]
k32.GetOverlappedResult.argtypes = [w.HANDLE, P(OVERLAPPED), P(w.DWORD), w.BOOL]
k32.WaitForSingleObject.restype = w.DWORD
k32.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
k32.CancelIoEx.argtypes = [w.HANDLE, P(OVERLAPPED)]
k32.ResetEvent.argtypes = k32.CloseHandle.argtypes = [w.HANDLE]
INVALID = w.HANDLE(-1).value
ERROR_IO_PENDING = 997


def paths(match="vid_09c5&pid_0200"):
    """Device paths of present USB printers whose path contains `match`."""
    guid = GUID(*USBPRINT[:3], (ctypes.c_ubyte * 8)(*USBPRINT[3]))
    info = sa.SetupDiGetClassDevsW(ctypes.byref(guid), None, None, 0x12)   # DIGCF_PRESENT | DIGCF_DEVICEINTERFACE
    if info == INVALID:
        raise ctypes.WinError(ctypes.get_last_error())
    found, i = [], 0
    try:
        while True:
            iface = IFACE(cbSize=ctypes.sizeof(IFACE))
            if not sa.SetupDiEnumDeviceInterfaces(info, None, ctypes.byref(guid), i, ctypes.byref(iface)):
                return found
            i += 1
            size = w.DWORD()
            sa.SetupDiGetDeviceInterfaceDetailW(info, ctypes.byref(iface), None, 0, ctypes.byref(size), None)
            buf = ctypes.create_string_buffer(size.value)
            ctypes.c_uint32.from_buffer(buf).value = 8 if ctypes.sizeof(ctypes.c_void_p) == 8 else 6   # detail cbSize
            if sa.SetupDiGetDeviceInterfaceDetailW(info, ctypes.byref(iface), buf, size, None, None):
                path = ctypes.wstring_at(ctypes.addressof(buf) + 4)
                if match in path.lower():
                    found.append(path)
    finally:
        sa.SetupDiDestroyDeviceInfoList(info)


class Device:
    def __init__(self, path):
        # read+write, share read+write, OPEN_EXISTING, FILE_FLAG_OVERLAPPED (so reads can time out)
        self.h = k32.CreateFileW(path, 0xC0000000, 3, None, 3, 0x40000000, None)
        if self.h == INVALID:
            raise ctypes.WinError(ctypes.get_last_error())
        self.ev = k32.CreateEventW(None, True, False, None)

    def _io(self, fn, buf, n, timeout_ms):
        ov, done = OVERLAPPED(event=self.ev), w.DWORD()
        k32.ResetEvent(self.ev)
        if not fn(self.h, buf, n, None, ctypes.byref(ov)):
            err = ctypes.get_last_error()
            if err != ERROR_IO_PENDING:
                raise ctypes.WinError(err)
            if k32.WaitForSingleObject(self.ev, timeout_ms) != 0:
                k32.CancelIoEx(self.h, ctypes.byref(ov))
                k32.GetOverlappedResult(self.h, ctypes.byref(ov), ctypes.byref(done), True)   # let the cancel land
                raise usb.core.USBTimeoutError("timeout")
        if not k32.GetOverlappedResult(self.h, ctypes.byref(ov), ctypes.byref(done), True):
            raise ctypes.WinError(ctypes.get_last_error())
        return done.value

    def write(self, ep, data, timeout=None):                    # ep ignored: usbprint has one OUT pipe
        data = bytes(data)
        return self._io(k32.WriteFile, ctypes.create_string_buffer(data, len(data)), len(data), timeout or 1000)

    def read(self, ep, size, timeout=None):
        deadline = time.monotonic() + (timeout or 1000) / 1000
        buf = ctypes.create_string_buffer(size)
        while True:
            left = int((deadline - time.monotonic()) * 1000)
            if left <= 0:
                raise usb.core.USBTimeoutError("timeout")
            n = self._io(k32.ReadFile, buf, size, left)
            if n:
                return buf.raw[:n]
            time.sleep(0.01)                                    # usbprint may answer "0 bytes" instead of waiting

    def close(self):
        k32.CloseHandle(self.h)
        k32.CloseHandle(self.ev)


if __name__ == "__main__":
    print("PeriPage printers via usbprint:", paths())
