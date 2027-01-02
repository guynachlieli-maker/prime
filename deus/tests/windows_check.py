"""After a real installation on Windows: is everything in place, running, seen and able to act?"""
import ctypes, json, os, subprocess, sys, time, urllib.request
from pathlib import Path

local, home = Path(os.environ["LOCALAPPDATA"]) / "DeusCore", Path.home()
Path("evidence").mkdir(exist_ok=True)
failed = []
def check(name, good, *more):
    print("OK  " if good else "FAIL", name, *more, flush=True); failed.extend([] if good else [name])

settings = json.loads((local / "settings.json").read_text(encoding="utf-8"))
def post(path, body):
    request = urllib.request.Request(f"http://127.0.0.1:{settings['port']}{path}", json.dumps(body).encode(), {"Authorization": "Bearer " + settings["token"]})
    return json.loads(urllib.request.urlopen(request, timeout=90).read())
report = {}
for _ in range(60):
    try:
        report = post("/body", {})
        if report["ready"]: break
    except OSError as exc: report = {"ready": False, "error": str(exc)}
    time.sleep(2)
print(report)
for name in ("core.log", "eye.log", "fall.log"):
    path = local / name; print("==", name, "\n", path.read_text(encoding="utf-8", errors="replace")[-3500:] if path.exists() else "missing")
check("he is awake", report.get("ready")); check("the eye is open", bool(report.get("eye")), report.get("eye"))
for name in ("דאוס", "חיבור דאוס", "בדיקת דאוס", "השיחה עם דאוס"): check("shortcut " + str(len(name)), (home / f"Desktop/{name}.lnk").exists())
import winreg
with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run") as key: check("starts with Windows", "watch.py" in winreg.QueryValueEx(key, "Deus")[0])
memory = json.loads((local / "memory.json").read_text(encoding="utf-8"))
check("memory from the profile", memory["name"] == "דנה" and "דנה גרה בדוגמה." in memory["facts"])
check("the long version", "הכול על דנה" in (home / "Deus/CLAUDE.md").read_text(encoding="utf-8"))
check("skills", len(list((home / "Deus/.claude/skills").glob("*/SKILL.md"))) == 12)
check("the speed report", (home / "Deus/דוח מהירות.txt").exists())

# A second click on the shortcut wakes the one who runs. With nobody signed in, he says what to do.
python = str(local / "python/pythonw.exe")
subprocess.run([python, str(local / "body/watch.py")], timeout=60); time.sleep(2.5)
check("a click on the shortcut wakes him", post("/body", {})["session"])
subprocess.run([str(local / "python/python.exe"), "-c", "from PIL import ImageGrab; import base64,io; i=ImageGrab.grab().convert('RGB'); i.save('evidence/eye.png'); i.thumbnail((960,960)); b=io.BytesIO(); i.save(b,'JPEG',quality=70); print('PICTURE '+base64.b64encode(b.getvalue()).decode())"])
running = subprocess.run(["powershell", "-NoProfile", "-Command", f"(Get-CimInstance Win32_Process | Where-Object {{ $_.ExecutablePath -like '{local}\\python\\*' }} | ForEach-Object CommandLine) -join \"`n\""], capture_output=True, text=True).stdout
print(running); check("only one of him", running.count("body.py") == 1 and running.count("eye.py") == 1)
body = {"messages": [{"role": "system", "content": "S"}, {"role": "user", "content": "שלום"}], "tools": []}
said = post("/v1/chat/completions", body)["choices"][0]["message"]["content"]
check("the real Claude Code starts, and asks to sign in", "חיבור דאוס" in said, said)

# He falls, and gets up.
subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*body.py*' -and $_.Name -eq 'pythonw.exe' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"])
time.sleep(4); up = False
for _ in range(40):
    try: up = post("/body", {})["ready"]
    except OSError: pass
    if up: break
    time.sleep(1.5)
check("when he falls he gets up by himself", up)
print("failed:", failed); sys.exit(bool(failed))
