"""What the desktop shortcut runs: the brain first, then the DEUS window."""

import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import core  # noqa: E402


def awake(port: int) -> bool:
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        return b'"deus"' in opener.open(f"http://127.0.0.1:{port}/health", timeout=2).read()
    except OSError:
        return False


def wake(port: int) -> None:
    if not awake(port):
        subprocess.Popen([sys.executable, str(HERE / "core.py")], creationflags=0x00000008 | 0x08000000, close_fds=True)
        for _ in range(40):
            if awake(port):
                break
            time.sleep(0.25)


def main() -> None:
    wake(core.load_settings(core.data_folder())["port"])
    window = Path(os.environ["LOCALAPPDATA"]) / "Programs/DEUS/DEUS.exe"
    if window.exists() and "--brain-only" not in sys.argv:
        subprocess.Popen([str(window)], cwd=window.parent)


if __name__ == "__main__":
    main()
