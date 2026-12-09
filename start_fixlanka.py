"""Local launcher for the original FixLanka app, in mock AI mode by default."""
import os
import pathlib
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import venv
import webbrowser

ROOT = pathlib.Path(__file__).resolve().parent
os.chdir(ROOT)
if sys.version_info < (3, 10):
    sys.exit('Please install Python 3.11 or later from python.org.')
ENV = ROOT / '.venv'
PYTHON = ENV / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
if not PYTHON.exists():
    print('Creating local Python environment...', flush=True)
    venv.EnvBuilder(with_pip=True).create(ENV)
check = subprocess.run([str(PYTHON), '-c', 'import fastapi, uvicorn, sqlalchemy, pydantic_settings, multipart, PIL, httpx'], capture_output=True)
if check.returncode:
    print('Installing required packages (first run needs internet)...', flush=True)
    subprocess.check_call([str(PYTHON), '-m', 'pip', 'install', '-r', 'requirements-demo.txt'])
if not (ROOT / '.env').exists():
    shutil.copyfile(ROOT / '.env.example', ROOT / '.env')
with socket.socket() as s:
    try:
        s.bind(('127.0.0.1', 8000))
        port = 8000
    except OSError:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
url = f'http://127.0.0.1:{port}/'
print(f'FixLanka: {url}\nKeep this window open while using the website. Ctrl+C stops it.', flush=True)
server = subprocess.Popen([str(PYTHON), '-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', str(port)])

def open_when_ready():
    for _ in range(120):
        if server.poll() is not None:
            return
        try:
            with urllib.request.urlopen(url + 'api/health', timeout=1) as response:
                if response.status == 200:
                    break
        except Exception:
            time.sleep(0.5)
    else:
        print('Server is not ready. Check the terminal for errors.', flush=True)
        return
    try:
        if sys.platform == 'darwin':
            if subprocess.run(['open', '-a', 'Google Chrome', url], capture_output=True).returncode == 0:
                return
        elif os.name == 'nt':
            paths = [pathlib.Path(os.environ.get(key, '')) / 'Google/Chrome/Application/chrome.exe' for key in ('PROGRAMFILES', 'PROGRAMFILES(X86)', 'LOCALAPPDATA') if os.environ.get(key)]
            for path in paths:
                if path.is_file():
                    subprocess.Popen([str(path), url]); return
        else:
            chrome = shutil.which('google-chrome') or shutil.which('chromium')
            if chrome:
                subprocess.Popen([chrome, url]); return
        webbrowser.open(url)
    except Exception:
        print('Open this URL in Chrome manually: ' + url, flush=True)

threading.Thread(target=open_when_ready, daemon=True).start()
try:
    sys.exit(server.wait())
except KeyboardInterrupt:
    if server.poll() is None:
        server.terminate()
        server.wait()
