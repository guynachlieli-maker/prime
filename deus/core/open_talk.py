"""The shortcut "השיחה עם דאוס": opens the one lasting conversation in the Claude app.

If the app is not installed, it opens in a terminal window instead.
"""

import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import core  # noqa: E402
import start  # noqa: E402


def tell(text: str) -> None:
    if os.name == "nt":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, text, "DEUS", 0x40 | 0x10000 | 0x40000 | 0x80000 | 0x100000)
    else:
        print(text)


def let_go(settings: dict) -> dict:
    request = urllib.request.Request(f"http://127.0.0.1:{settings['port']}/pause", b"{}", {"Authorization": "Bearer " + settings["token"]})
    return json.loads(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=15).read())


def main() -> None:
    settings = core.load_settings(core.data_folder())
    start.wake(settings["port"])
    talk = let_go(settings)
    if talk.get("busy"):
        tell("דאוס באמצע עבודה. נסה שוב כשיסיים.")
        return
    if not talk["id"]:
        tell("עוד אין שיחה. דבר קודם עם דאוס פעם אחת, ואז פתח את הקיצור הזה.")
        return
    claude = core.find_claude()
    opened = subprocess.run([claude, "--desktop", "--resume", talk["id"]], cwd=talk["folder"], stdin=subprocess.DEVNULL,
                            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90, **core.hands_module.QUIET)
    (core.data_folder() / "open-talk.log").write_text(f"{opened.returncode}\n{opened.stdout}\n{opened.stderr}", encoding="utf-8")
    if opened.returncode:
        tell("האפליקציה של Claude לא נפתחה, אז אני פותח את השיחה בחלון רגיל.\n\n" + (opened.stderr or opened.stdout).strip()[-300:])
        subprocess.Popen([claude, "--resume", talk["id"]], cwd=talk["folder"], creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        tell(f"לא הצלחתי לפתוח את השיחה.\n\n{exc}")
