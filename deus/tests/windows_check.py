"""After a real installation: is everything in place, running and connected?"""
import json, os, subprocess, sys, urllib.request
from pathlib import Path

local = Path(os.environ["LOCALAPPDATA"]); home = Path.home()
Path("evidence").mkdir(exist_ok=True)
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pillow", "requests"], check=True)
from PIL import ImageGrab
try:
    ImageGrab.grab().save("evidence/screen.png")
except OSError as exc:
    print("no screenshot:", exc)
for log in (local / "DEUS/deus.log", local / "DeusCore/core.log"):
    print("==", log.name, "\n", log.read_text(encoding="utf-8")[-2500:] if log.exists() else "missing")
failed = []
def check(name, good):
    print("OK  " if good else "FAIL", name); failed.extend([] if good else [name])

settings = json.loads((local / "DeusCore/settings.json").read_text(encoding="utf-8"))
config = json.loads((local / "DEUS/config.json").read_text(encoding="utf-8-sig"))
check("the window is running", "DEUS.exe" in subprocess.run("tasklist", capture_output=True, text=True).stdout)
check("the window read our settings and encrypted the key", config["provider"] == "openai" and config["api_keys"]["openai"].startswith("dpapi:"))
check("the window points at the brain", config["base_urls"]["openai"].endswith(f":{settings['port']}/v1"))
check("shortcuts", (home / "Desktop/בדיקת דאוס.lnk").exists() and (home / "Desktop/דאוס.lnk").exists() and (home / "Desktop/חיבור דאוס.lnk").exists())
check("starts with Windows", (Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs/Startup/דאוס.lnk").exists())
check("skills", (home / "Deus/.claude/skills/morning/SKILL.md").exists())
check("settings from the profile", (config["user_name"], config["muted"], config["wake_word"], config["stt_provider"]) == ("דנה", False, True, "local"))
import sqlite3
check("memory from the profile", ("דנה גרה בדוגמה.",) in sqlite3.connect(local / "DEUS/history.db").execute("SELECT content FROM facts").fetchall())
check("the long version", "הכול על דנה" in (home / "Deus/CLAUDE.md").read_text(encoding="utf-8"))
sys.path.insert(0, "deus/core")
import setup_me
check("ears and voice are complete", not setup_me.missing(local / "DEUS"))
print(subprocess.run([str(home / ".local/bin/claude.exe"), "--version"], capture_output=True, text=True).stdout)
body = {"messages": [{"role": "system", "content": "S"}, {"role": "user", "content": "שלום"}], "tools": []}
request = urllib.request.Request(f"http://127.0.0.1:{settings['port']}/v1/chat/completions", json.dumps(body).encode(),
                                 {"Authorization": "Bearer " + settings["token"]})
said = json.loads(urllib.request.urlopen(request, timeout=90).read())["choices"][0]["message"]["content"]
print(said)
check("the character and its references are there", (local / "DeusCore/core/references.md").exists())
check("the window says Claude Code", config["models"]["openai"] == "Claude Code")
check("the shortcut to the conversation", (home / "Desktop/השיחה עם דאוס.lnk").exists())
check("the speed report", (home / "Deus/דוח מהירות.txt").exists())
check("the archive of all conversations", "שלום" in (home / "Deus/כל השיחות עם דאוס.html").read_text(encoding="utf-8"))
pause = urllib.request.Request(f"http://127.0.0.1:{settings['port']}/pause", b"{}", {"Authorization": "Bearer " + settings["token"]})
talk = json.loads(urllib.request.urlopen(pause, timeout=30).read()); print(talk)
check("the conversation can be let go", talk["folder"] == str(home / "Deus"))
if talk["id"]:
    # Where the app is missing, as here, this shows only that Claude Code accepts the way we ask.
    window = subprocess.Popen([str(home / ".local/bin/claude.exe"), "--desktop", "--resume", talk["id"]], cwd=talk["folder"], creationflags=subprocess.CREATE_NEW_CONSOLE)
    try:
        print("open in the app:", window.wait(25))
    except subprocess.TimeoutExpired:
        print("open in the app: still open")
        try: ImageGrab.grab().save("evidence/app.png")
        except OSError as exc: print("no screenshot:", exc)
        window.kill()
check("the real Claude Code starts, and asks to sign in", "חיבור דאוס" in said)
sys.exit(bool(failed))
