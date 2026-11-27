"""Probe specific BLE characteristics one at a time with reconnects; watch USB for reboots."""
import asyncio, time, usb.core
from bleak import BleakScanner, BleakClient
FW = bytes.fromhex("10fffe01"+"00"*12+"10ff20f1")
TESTS = [("0000ff02", "fw", FW), ("0000fff2", "fw", FW), ("0000fff2", "AT", b"AT\r\n"),
         ("0000ff82", "1byte00", b"\x00"), ("0000ff82", "fw", FW)]
def usb_up(): return usb.core.find(idVendor=0x09C5) is not None
async def one(uuid, name, payload):
    d = await BleakScanner.find_device_by_name("PeriPage_A40_BLE", timeout=15)
    if d is None: print(uuid, name, "printer not advertising", flush=True); return
    got, disc = [], []
    async with BleakClient(d, disconnected_callback=lambda c: disc.append(time.time())) as c:
        chars = {ch.uuid[:8]: ch for s in c.services for ch in s.characteristics}
        for u, ch in chars.items():
            if {"notify","indicate"} & set(ch.properties):
                try: await c.start_notify(ch, lambda h, data, u=u: got.append((u, bytes(data))))
                except Exception: pass
        ch = chars[uuid]
        try: await c.write_gatt_char(ch, payload, response="write" in ch.properties)
        except Exception as e: print(uuid, name, "write-err", e)
        await asyncio.sleep(1.5)
    ups = [usb_up() for _ in range(6) if not time.sleep(0.5)]
    print(f"{uuid} {name:8} notif={[(u, x.hex(' ')) for u, x in got] or '-'} bt_dropped={bool(disc)} usb={''.join('U' if x else '_' for x in ups)}", flush=True)
async def main():
    for t in TESTS:
        await one(*t); await asyncio.sleep(3)
asyncio.run(main())
