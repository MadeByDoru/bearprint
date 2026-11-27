"""Minimal PeriPage A40 USB driver (native compressed page mode).
Page format from paul43210/peripage-a40 (MIT). Run directly to query device info."""
import sys, time, zlib
import usb.core, usb.util
try:
    import libusb_package                                    # bundled libusb: no brew / DLL install needed
    BACKEND = libusb_package.get_libusb1_backend()
except ImportError:
    BACKEND = None                                           # fall back to a system libusb

OUT, IN = 0x02, 0x81
WIDTH = 1648            # dots; 203 dpi -> 206 mm
DOTS_PER_MM = 8         # measured: 180 mm printed within a hairline
dev = None


def connect():
    global dev
    if isinstance(dev, usb.core.Device):
        usb.util.dispose_resources(dev)                      # release the old handle, or macOS denies the new one
    elif dev is not None:
        dev.close()
    dev = None
    if sys.platform == "win32":                              # Windows' own printer driver: no Zadig needed
        import usbprint_win
        found = usbprint_win.paths()
        if found:
            dev = usbprint_win.Device(found[0])
            return
    # elsewhere, or a Windows printer switched to WinUSB with Zadig
    dev = usb.core.find(idVendor=0x09C5, idProduct=0x0200, backend=BACKEND)
    if dev is None:
        raise RuntimeError("printer not found on USB")
    try:
        if dev.is_kernel_driver_active(0):
            dev.detach_kernel_driver(0)                      # Linux: usblp grabs printers by default
    except (NotImplementedError, usb.core.USBError):
        pass                                                 # macOS/Windows: no kernel driver to detach
    dev.set_configuration()


def cmd(hexstr, timeout=500):
    """Send hex bytes, return whatever the printer answers (b'' if nothing).
    Note: status queries (e.g. 10ff03 paper) make the motor tick; don't poll."""
    dev.write(OUT, bytes.fromhex(hexstr))
    out = b""
    try:
        while True:
            out += bytes(dev.read(IN, 512, timeout))
    except usb.core.USBTimeoutError:
        pass
    return out


def send(data, chunk=4096, delay=0.005):
    for i in range(0, len(data), chunk):
        dev.write(OUT, data[i:i + chunk], timeout=5000)
        time.sleep(delay)


def reset():
    send(bytes.fromhex("10fffe01") + b"\0" * 12)


def feed_cmds(mm):
    """ESC J forward feed; at most 255 dots (~32 mm) per command."""
    dots, out = round(mm * DOTS_PER_MM), b""
    while dots > 0:
        out += bytes([0x1B, 0x4A, min(dots, 255)])
        dots -= 255
    return out


def feed(mm):
    """Only moves paper while the sensor sees paper; with no paper (ER2) the firmware ignores it."""
    reset()
    time.sleep(0.5)                                          # commands right after a reset can be dropped
    send(feed_cmds(mm))


def wait_idle(timeout=90):
    """Ask the firmware version and block until it answers; assumes the printer answers in order,
    i.e. only once the page before it has finished printing. Returns seconds waited."""
    t = time.time()
    dev.write(OUT, bytes.fromhex("10ff20f1"))
    try:
        dev.read(IN, 64, int(timeout * 1000))
    except usb.core.USBTimeoutError:
        pass
    return time.time() - t


def eject(checks=250):
    """Push out a sheet whose tail has passed the paper sensor. Feed commands are ignored then
    (printer thinks it's out of paper), but each paper-status query nudges the motor forward.
    Measured: 180 queries cleared a stuck sheet. ~25 s."""
    feed(300)                                                # moves it only if the sensor still sees paper
    q = bytes.fromhex("10ff0300")
    for i in range(checks):
        dev.write(OUT, q)
        time.sleep(0.03)
        try:
            dev.read(IN, 64, 20)
        except usb.core.USBTimeoutError:
            pass
        if i % 10 == 9:
            time.sleep(0.5)                                  # same burst pattern as the measurement


def page_block(img):
    """PIL image, WIDTH wide -> '1f' compressed page block."""
    bw = img.convert("L").convert("1")                       # Floyd-Steinberg if grey
    bitmap = bytes(b ^ 0xFF for b in bw.tobytes())           # ink=1
    co = zlib.compressobj(9, zlib.DEFLATED, -15)
    d = co.compress(bitmap) + co.flush()
    return (b"\x1f\x00\x00" + bytes([WIDTH // 8]) + bw.height.to_bytes(2, "big") + (len(d) + 4).to_bytes(4, "big")
            + d + zlib.adler32(bitmap).to_bytes(4, "big") + b"\x1d\x0c")


def print_image(img, density=2, black_mark=False):
    """density 0/1/2 = light/medium/dark."""
    reset()
    send(bytes.fromhex(f"10ff1000{density:02x}"))
    job = bytes.fromhex("1fb210") if black_mark else b""
    send(job + bytes.fromhex("10ff8001") + b"\0" * 12 + page_block(img) + bytes.fromhex("10fffe45"))


if __name__ == "__main__":
    connect()
    if isinstance(dev, usb.core.Device):                     # not available through Windows' usbprint
        raw = bytes(dev.ctrl_transfer(0xA1, 0, 0, 0, 1024))  # IEEE-1284 device id
        print("1284 id:", raw[2:].rstrip(b"\0"))
    reset()
    for name, q in [("firmware", "10ff20f1"), ("serial", "10ff20f2"), ("name", "10ff3011"),
                    ("hardware", "10ff3010"), ("battery", "10ff50f1")]:
        print(f"{name:9} {cmd(q)!r}")
