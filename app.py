"""Desktop app: runs the print server and shows the stencil tool in its own window (pywebview),
or in the default browser if pywebview isn't installed. Other devices on the Wi-Fi can print
while it's running. Closing the window (or this console) quits."""
import threading, time, webbrowser
import server

url = f"http://localhost:{server.PORT}/?v={int(time.time())}"   # fresh URL: never show a cached old page
try:
    import webview
except ImportError:
    webview = None

if webview:
    threading.Thread(target=server.serve, daemon=True).start()
    webview.create_window("Bearprint", url, width=1200, height=860, min_size=(420, 500))
    webview.start()
else:
    threading.Timer(1, webbrowser.open, [url]).start()
    print("Close this window to quit.")
    server.serve()
