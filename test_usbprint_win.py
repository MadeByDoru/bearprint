"""Fake-Windows check of usbprint_win: struct sizes (x64) and read/timeout behaviour."""
import ctypes, sys, time, unittest.mock as m
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
ctypes.WinDLL = m.MagicMock()                      # no kernel32 on macOS
ctypes.WinError = lambda e=None: OSError(e)
import usbprint_win as u, usb.core
assert ctypes.sizeof(u.IFACE) == 32 and ctypes.sizeof(u.OVERLAPPED) == 32 and ctypes.sizeof(u.GUID) == 16
d = object.__new__(u.Device)
answers = iter([0, 0, 5])                          # usbprint says "0 bytes" twice, then data
d._io = lambda fn, buf, n, t: next(answers)
assert len(d.read(0x81, 64, 1000)) == 5
d._io = lambda fn, buf, n, t: 0                    # never any data -> USBTimeoutError, like pyusb
t = time.monotonic()
try: d.read(0x81, 64, 200); raise SystemExit("no timeout")
except usb.core.USBTimeoutError: pass
assert 0.15 < time.monotonic() - t < 0.5
def slow(fn, buf, n, t): raise usb.core.USBTimeoutError("timeout")
d._io = slow                                       # pending IO that times out propagates
try: d.read(0x81, 64, 100); raise SystemExit("no timeout")
except usb.core.USBTimeoutError: pass
print("usbprint_win fake-Windows checks OK")
