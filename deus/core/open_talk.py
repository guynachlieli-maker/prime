"""The shortcut "השיחה עם דאוס": opens the one lasting conversation in the Claude app.

If the app is not installed, it opens in a terminal window instead.
"""

import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "body")]

import core  # noqa: E402
import watch  # noqa: E402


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
    if not watch.knock(""):
        subprocess.Popen([sys.executable, str(HERE.parent / "body/watch.py"), "--quiet"], close_fds=True)
        for _ in range(60):
            time.sleep(0.5)
            if watch.knock(""):
                break
    talk = let_go(settings)
    if talk.get("busy"):
        tell("דאוס באמצע עבודה. נסה שוב כשיסיים.")
        return
    if not talk["id"]:
        tell("עוד אין שיחה. דבר קודם עם דאוס פעם אחת, ואז פתח את הקיצור הזה.")
        return
    claude = core.find_claude()
    # Claude Code opens the app only from a real console window, which closes by itself.
    console = {"cwd": talk["folder"], "creationflags": getattr(subprocess, "CREATE_NEW_CONSOLE", 0)}
    code = subprocess.run([claude, "--desktop", "--resume", talk["id"]], **console).returncode
    (core.data_folder() / "open-talk.log").write_text(str(code), encoding="utf-8")
    if code:
        tell("האפליקציה של Claude לא נפתחה, אז אני פותח את השיחה בחלון רגיל.\n\nאם האפליקציה לא מותקנת, אפשר להוריד אותה מ-claude.com/download ולנסות שוב.")
        subprocess.Popen([claude, "--resume", talk["id"]], **console)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        tell(f"לא הצלחתי לפתוח את השיחה.\n\n{exc}")
