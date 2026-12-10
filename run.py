"""
SkillLink Application Launcher
Launches the Flask Web Dashboard and REST API Server.
"""
import sys
import webbrowser
import threading
import time
from app import app
import config

def open_browser():
    time.sleep(1.2)
    url = f"http://{config.SERVER_HOST}:{config.SERVER_PORT}"
    print(f"\n=======================================================")
    print(f"  SkillLink Web Dashboard is LIVE at: {url}")
    print(f"=======================================================\n")
    try:
        webbrowser.open(url)
    except Exception:
        pass

if __name__ == "__main__":
    threading.Thread(target=open_browser, daemon=True).start()
    app.run(host=config.SERVER_HOST, port=config.SERVER_PORT, debug=False)
