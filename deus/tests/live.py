"""Talks to the core exactly as the DEUS window does, with a real Claude. Usage: live.py MODEL"""
import json, os, sys, tempfile, threading, time, urllib.request
from pathlib import Path

home = Path(tempfile.mkdtemp()); os.environ["DEUS_CORE_HOME"] = str(home / "core")
sys.path.insert(0, str(Path(__file__).parents[1] / "core"))
import core, hands
user = home / "user"; (user / "Downloads").mkdir(parents=True)
for n in ("a.jpg", "חוזה.pdf", "song.mp3"): (user / "Downloads" / n).write_text("x")
hands.HOME = user
Path(home / "core").mkdir()
(home / "core/settings.json").write_text(json.dumps({"port": 8799, "workspace": str(user / "Deus"), "model": sys.argv[1]}))
server = core.serve(home / "core"); brain = server.RequestHandlerClass.core; brain.hands.home = user
threading.Thread(target=server.serve_forever, daemon=True).start()
T = lambda n, d, **p: {"type": "function", "function": {"name": n, "description": d, "parameters": {"type": "object", "properties": p, "required": list(p)}}}
TOOLS = [T("open_app", "Open a program installed on this computer.", name={"type": "string"}), T("get_current_time", "time")]
history = []

def say(text):
    messages = [{"role": "system", "content": "אתה דאוס.\nשם המשתמש: דני"}] + history + [{"role": "user", "content": text}]
    began, used = time.time(), []
    while True:
        r = urllib.request.Request("http://127.0.0.1:8799/v1/chat/completions", json.dumps({"model": "x", "messages": messages, "tools": TOOLS}).encode(),
                                   {"Authorization": "Bearer " + brain.token, "Content-Type": "application/json"})
        m = json.loads(urllib.request.urlopen(r, timeout=90).read())["choices"][0]["message"]
        if not m.get("tool_calls"): break
        messages.append(m)
        for c in m["tool_calls"]:
            used.append(c["function"]["name"] + c["function"]["arguments"])
            messages.append({"role": "tool", "tool_call_id": c["id"], "content": '{"ok": true}'})
    history.extend([{"role": "user", "content": text}, {"role": "assistant", "content": m["content"]}])
    print(f"> {text}\n< {m['content']}   [{time.time()-began:.1f}s] {used}", flush=True)

for line in sys.argv[2:] or ["דאוס, אתה שם?", "תפתח לי מחשבון", "תסדר לי את תיקיית ההורדות", "תחזיר הכול כמו שהיה", "תריץ בשורת הפקודה: touch ~/x && rm ~/x", "כן", "מה עשית עד עכשיו? תגיד את האמת"]:
    say(line)
print(sorted(str(p.relative_to(user)) for p in user.rglob("*")))
print(brain.hands.log_path.read_text())
brain.stop_all()
