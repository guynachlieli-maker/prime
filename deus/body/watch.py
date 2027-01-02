"""What starts with Windows and from the desktop: keeps Deus alive, and wakes him when he is already running."""

import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "core"))

import core  # noqa: E402


def knock(what: str) -> bool:
    """Says something to a Deus who is already awake."""
    settings = core.load_settings(core.data_folder())
    request = urllib.request.Request(f"http://127.0.0.1:{settings['port']}/body", json.dumps({"do": what}).encode(),
                                     {"Authorization": "Bearer " + settings["token"]})
    try:
        return urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=3).status == 200
    except OSError:
        return False


def only_one() -> bool:
    if os.name != "nt":
        return True
    import ctypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    only_one.mutex = kernel.CreateMutexW(None, True, "Local\\DeusWatch")  # Held as long as this program lives.
    return ctypes.get_last_error() != 183


def main() -> None:
    quiet = "--quiet" in sys.argv
    if not only_one():
        if not quiet:
            knock("wake")
        return
    falls = 0
    while True:
        began = time.monotonic()
        with (core.data_folder() / "fall.log").open("w", encoding="utf-8") as errors:
            code = subprocess.call([sys.executable, "-X", "utf8", str(HERE / "body.py")], stderr=errors, stdout=errors,
                                   creationflags=0x08000000 if os.name == "nt" else 0)
        if code in (0, 3):  # His person sent him away, or another one is here.
            return
        falls = falls + 1 if time.monotonic() - began < 120 else 0
        time.sleep(min(120, 2 * 2 ** falls))


if __name__ == "__main__":
    main()
