<p align="center"><img src="docs/banner.jpg" alt="WANT TO SAVE YOUR GARBAGE PRINTER FROM LANDFILL?? 100% FREE! Stops halfway? Out of paper when it isn't? You may be entitled to a working printer!" width="100%"></p>

# Bearprint 🐾 for PeriPage A4 printers

### HAVE YOU OR A LOVED ONE BEEN INJURED BY A PORTABLE THERMAL PRINTER?

Did it **stop halfway through your stencil?** Did it tell you it was **OUT OF PAPER** with paper *still in it?* Is it sitting in a drawer right now, *staring at you?*

**Don't bin it.** Folks, the hardware is fine. **The app is the problem.** Bearprint replaces the official app, talks to the printer directly over USB, and prints whole stencils, reliably, every time.*

**FREE · OPEN SOURCE · WORK IN PROGRESS** · *operators are not standing by*

<sub>*Tested on the PeriPage A4 mini. "Every time" is an 80s-advert figure of speech. See the [disclaimer](#disclaimer).</sub>

![A 720 mm wide Ouija board design, split automatically across 8 sheets with alignment crosses](docs/split-sheets.png)

*That's a 720 × 410 mm design split across 8 sheets automatically, with overlap and alignment crosses so they tape together cleanly. Try getting THAT out of the official app.*

## ⚖️ Here's what we can do for you

| The official app did THIS to you | Bearprint fights back |
|---|---|
| Stops printing before the page is finished | Lays the design out inside the area the printer *can* actually print, so nothing gets cut off |
| "Out of paper" with paper still in it | Knows why it happens and works around it, plus one-click **Eject** for sheets the printer has given up on |
| Big design? Shrink it or tough luck | **Splits big designs across as many sheets as needed**, with overlap and alignment crosses so you can tape them together, like proper stencil software |
| Prints come out the wrong size | Dimensionally accurate: what you set in mm is what prints |
| Phone app only | Use it from any browser on your Wi-Fi: iPad, iPhone, Android, Windows, Linux, Mac |

**But wait, there's more!**

## 📺 Features

- **Auto-split across sheets.** Set the final width in mm and it previews every sheet. Overlap and alignment crosses are adjustable.
- **Auto-rotate** picks whichever orientation needs the fewest sheets.
- **Stencil-ready lines.** Threshold control, line thickening (+1/+2 dots, since 1-dot lines print faint), mirror and invert.
- **Light / medium / dark** density.
- **Safety margin and corner marks**, so you can see the printable area on every sheet and allow for loading error.
- **Auto-eject** after printing.
- **Roll mode** prints one long continuous page (experimental).
- **Calibration** for printable length and the top margin the printer loses, so you can tune it to your unit.
- Optional **desktop app window** on macOS, Windows and Linux.

![Bearprint in dark mode with the built-in step-by-step guide](docs/getting-started-dark.png)

*Dark mode, with the built-in how-to on the empty screen.*

## 🔎 The shocking truth about why these printers "don't work"

After a lot of poking at the firmware, the cause turned out to be simple:

- **The paper sensor sits about 45 mm before the print head.** As soon as the end of the sheet passes the sensor, the firmware decides it's out of paper (error `ER2`) and **ignores every feed and print command after that**. That one design flaw causes both the "stops early" bug and the false "out of paper" bug.
- No setting overrides it (about 80 commands tried). But every paper-status query nudges the motor forward a little, so the **Eject** button sends a few hundred of them to push a stuck sheet out. Ugly, but it works.
- Pages are sent in the printer's native compressed page format, so prints are accurate: 8 dots/mm (203 dpi), 1648 dots across.

The practical rule: the last ~45 mm of each sheet can't be printed. Bearprint plans around that for you.

## 📞 Get yours today! (Setup)

### Download (no Python needed)

Grab the zip for your system from [Releases](../../releases), unzip, plug the printer in over USB and run **Bearprint**.

- **macOS:** opens in its own window. The app isn't signed, so the first time macOS blocks it: open **System Settings → Privacy & Security** and click **Open Anyway**.
- **Windows:** a console window shows the address and the tool opens in your browser. Close the console to quit. SmartScreen may warn about an unknown app: **More info → Run anyway**. No driver install needed. Allow it through the firewall when asked so other devices can reach it.
- **Linux:** same as Windows: run `./Bearprint` from a terminal. Needs the USB permission step below.

### Run from source

You need Python 3 and the printer plugged in over USB. libusb comes bundled (`libusb-package`), so there's nothing else to install on macOS.

**macOS / Linux**

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python server.py
```

**Windows** (PowerShell)

```powershell
py -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python server.py
```

It shows an address like `http://192.168.1.20:8040`. Open it on any phone, tablet or computer on the same Wi-Fi.

- **Linux:** USB devices are root-only by default. Either run with `sudo`, or allow your user once:
  ```bash
  echo 'SUBSYSTEM=="usb", ATTR{idVendor}=="09c5", ATTR{idProduct}=="0200", MODE="0666"' | sudo tee /etc/udev/rules.d/99-peripage.rules && sudo udevadm control --reload && sudo udevadm trigger
  ```
  The kernel's `usblp` printer driver is detached automatically. Untested.
- **Windows:** no driver install needed. Bearprint talks to the printer through Windows' own USB printer driver (`usbprint_win.py`). Allow Python through the firewall when asked so other devices can reach it. If you already switched the printer to WinUSB with Zadig, that still works too. Untested on real hardware: please report back.
- **Is it talking?** `python pp.py` (inside the venv) prints the firmware, serial and battery level.
- **Own window instead of a browser tab:** `pip install pywebview`, then run `python app.py`. Without pywebview, `app.py` opens your browser instead.
- **Port 8040 taken?** Set `BEARPRINT_PORT`, e.g. `BEARPRINT_PORT=8050 python server.py`.
- **Build the download yourself:** `pip install pyinstaller && pyinstaller bearprint.spec`, which puts it in `dist/`. It has to be built on each OS. The GitHub Action in `.github/workflows/build.yml` builds all three and attaches them to a release when you push a `v*` tag.

**Security:** there's no login. Anyone on your Wi-Fi can print. That's fine at home, but never expose port 8040 to the internet.

## Tested hardware

Developed and tested on a **PeriPage A40, sold as the "PeriPage A4 mini"** (firmware V3.6.8, USB ID `09c5:0200`) on macOS.

## Printers that might work

**None of these are tested yet.** They're listed because there's evidence they share the A4 mini's hardware or command set. The whole PeriPage range seems to use the same USB bridge (`09c5:0200`) and the same `10 ff …` commands. If you have one, please [report back](../../issues/new).

**Likely to work as-is (same A4 width, same PeriPage protocol)**

| Printer | Why we think so |
|---|---|
| PeriPage A40+ | Supported alongside the A40 by other open-source PeriPage drivers |
| MUNBYN PeriPage A40 (ITP01) | Rebadged A40, uses the PeriPage app |
| Jadens-branded PeriPage A40 | Same Windows driver hardware ID as the PeriPage A40 |
| Bisofice A4 portable printer (A40) | Sold as an A40 and uses the PeriPage app (seller's claim) |
| PeriPage / PPG P40, P40W, P80 | Same PeriPage driver package. "HD" versions may have a different resolution |
| PeriPage P90 / P91 tattoo printer | PeriPage brand and app with USB. Resolution unconfirmed |

**Same protocol, narrower paper (needs a width change)**

| Printer | Notes |
|---|---|
| PeriPage A6 / A6+ | Same USB ID and commands, confirmed by [realchonk/ppa6](https://github.com/realchonk/ppa6). Prints 384 or 576 dots wide in row mode |
| PeriPage A9 / A9s / A9 Pro / A9 Max | Same PeriPage app and driver family |

**Probably different inside (would need porting)**

Phomemo M08F, Itari A886 (Phomemo app), VEVOR MHT-P8008 ("TattooPrinter" app), Jadens PD-A4 / JD-166. These use different apps and, as far as we can tell, different command sets. If you have one and want to help port it, open an issue.

## 🖨️ Want your printer supported? Having problems?

[Open an issue](../../issues/new) with:

1. Printer brand, model and where you bought it (a link helps)
2. Its USB ID: on Mac run `system_profiler SPUSBDataType`, on Linux `lsusb`, on Windows look in Device Manager under the device's Hardware IDs
3. What happened: what you printed, what came out, any error, and a photo if you can

"It works on my model X" reports are just as useful as bug reports. They're how the list above grows.

## 🤖 Full disclosure: this app is slop coded

Bearprint was **slop coded**: written mostly by an AI coding assistant (Claude), steered by a frustrated person with a printer and a stack of wasted stencil paper. The reverse engineering is real and so are the test prints, but nobody has carefully reviewed every line. Expect rough edges. Read the code before you trust it, and pull requests that make it less sloppy are very welcome.

## Disclaimer

This is an unofficial, community project. It isn't affiliated with or endorsed by PeriPage or any printer maker. It sends commands to your printer that the manufacturer never documented. **Use it at your own risk: I'm not responsible for any damage to your printer, paper, skin or anything else.** It's only been tested on PeriPage A4 mini hardware.

## Files

| File | What it is |
|---|---|
| `server.py` | Print server and web UI host (port 8040) |
| `index.html` | The stencil tool that runs in the browser |
| `pp.py` | Minimal USB driver: page mode, density, feed, eject |
| `usbprint_win.py`, `test_usbprint_win.py` | Windows transport through the built-in printer driver (no Zadig), and its check |
| `app.py` | Desktop launcher: own window with pywebview, otherwise opens the browser |
| `bearprint.spec`, `.github/workflows/build.yml` | Packaging (PyInstaller) and the CI that builds Windows/macOS/Linux downloads |
| `setup.py` | Dev-only macOS alias app (py2app `-A`), runs the code in this folder |
| `edgebar.py` | Test page that measures where your printer stops |
| `bear.svg`, `make_icons.sh` | The paw icon, and the script that turns it into `icon.icns` (macOS) and `icon.ico` (Windows) |
| `research/` | Bluetooth probing notes and the raw command scan, for anyone digging further |

## Credits

The page format comes from [paul43210/peripage-a40](https://github.com/paul43210/peripage-a40) (MIT). Thanks also to the other people reverse-engineering PeriPage printers: [realchonk/ppa6](https://github.com/realchonk/ppa6), [bitrate16/peripage-python](https://github.com/bitrate16/peripage-python) and [eliasweingaertner/peripage-A6-bluetooth](https://github.com/eliasweingaertner/peripage-A6-bluetooth). Everything else came from trial, error and a lot of wasted stencil paper.

## ♻️ Help keep these out of landfill

If this got your printer working, **star the repo** and share it wherever people complain about these printers. Every star saves a printer.*

<sub>*It does not. But it helps people find this.</sub>

MIT licensed.
