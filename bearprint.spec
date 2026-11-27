# PyInstaller build: `pyinstaller bearprint.spec` -> dist/Bearprint.app (macOS) or dist/Bearprint[.exe].
# Must be built on each OS. Install pywebview first for a windowed app; without it, it opens the browser.
import sys
mac = sys.platform == "darwin"

a = Analysis(["app.py"], datas=[("index.html", "."), ("bear.svg", ".")])
pyz = PYZ(a.pure)
if mac:   # onedir inside a .app bundle, no console
    exe = EXE(pyz, a.scripts, exclude_binaries=True, name="Bearprint", console=False)
    app = BUNDLE(COLLECT(exe, a.binaries, a.datas, name="Bearprint"), name="Bearprint.app", icon="icon.icns",
                 bundle_identifier="local.bearprint")
else:     # single file; console stays open showing the address, close it to quit
    exe = EXE(pyz, a.scripts, a.binaries, a.datas, name="Bearprint", console=True,
              icon="icon.ico" if sys.platform == "win32" else None)   # Linux executables have no embedded icon
