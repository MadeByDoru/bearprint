"""Builds 'Bearprint.app' (alias mode: runs the code in this folder, so edits apply without rebuilding).
Build: .venv/bin/python setup.py py2app -A"""
from setuptools import setup
setup(app=["app.py"], name="Bearprint", options={"py2app": {
    "iconfile": "icon.icns",
    "plist": {"CFBundleName": "Bearprint", "CFBundleIdentifier": "local.bearprint"}}})
