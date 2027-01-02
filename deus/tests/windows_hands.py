"""The hands on a real Windows, in his own Python: every action is done, and its result is looked at."""
import faulthandler, json, os, subprocess, sys, tempfile, time, traceback
from pathlib import Path
faulthandler.dump_traceback_later(150, exit=True)
home = Path(os.environ["LOCALAPPDATA"]) / "DeusCore"
sys.path[:0] = [str(home / "body"), str(home / "core")]
import tools, who, windows
Path("evidence").mkdir(exist_ok=True); failed = []
def check(name, do):
    began = time.time()
    try: good = do()
    except Exception: traceback.print_exc(); good = False
    print("OK  " if good else "FAIL", f"{time.time() - began:.1f}s", name, good if good is not True else "", flush=True); failed.extend([] if good else [name])
class Body:
    step_aside = capture = lambda *_: None
hand = tools.Tools(Body(), None, None)
def use(tool, /, **given): return json.loads(hand.use(tool, given)[0]["text"])
check("the voiceprint is locked to this user", lambda: who.unlock(who.lock(b"secret")) == b"secret" and b"secret" not in who.lock(b"secret"))
check("weather", lambda: use("weather", city="תל אביב")["now"])
check("status", lambda: use("computer_status")["disk_free_gb"] > 0)
check("clipboard", lambda: use("clipboard", text="שלום דאוס") and use("clipboard")["text"] == "שלום דאוס")
check("YouTube", lambda: tools.first_video("yoasobi idol"))
check("open a program", lambda: use("open_app", name="notepad"))
time.sleep(4); print([(w["title"], w["program"]) for w in windows.windows()])
check("bring to the front", lambda: "otepad" in use("window", action="front", name="notepad")["front"])
front = windows.front(); print("in front:", front)
if "otepad" not in front["title"] + front["program"]:  # Typing into whatever else is there could stop this whole computer.
    print("failed:", failed + ["no window to type into"], flush=True); os._exit(1)
check("type Hebrew", lambda: use("type_text", text="שלום, אני דאוס. 123")["typed"] == 19)
time.sleep(1)
check("read the window", lambda: "אני דאוס" in use("read_window")["text"])
check("what can be pressed", lambda: [c["name"] for c in windows.controls()][:12])
check("the name under a point", lambda: (lambda c: windows.name_at(c["x"], c["y"]))(next(c for c in windows.controls() if c["kind"] in ("MenuItem", "Button"))))
check("see the screen", lambda: len(hand.use("look_at_screen", {})[1]["data"]) > 5000)
use("press_keys", keys="ctrl+a"); use("press_keys", keys="ctrl+c"); time.sleep(.5); typed = use("clipboard")["text"]
print("arrived:", ascii(typed), ascii(windows.read_window()[:80]))
check("keys, and every letter arrived", lambda: typed.strip() == "שלום, אני דאוס. 123")
check("long text", lambda: use("type_text", text="א" * 300)["typed"] == 300 and time.sleep(.5) is None and "ההה" not in use("clipboard")["text"])
check("press by name", lambda: use("click", name="File")["clicked"]); use("press_keys", keys="esc")
check("arrange", lambda: use("window", action="minimize", name="notepad"))
check("cores", lambda: f"{windows.cores()} of {os.cpu_count()}")
check("idle time", lambda: windows.idle_seconds() >= 0)
def sound():
    try: return use("volume", level=30)["volume"] == 30
    except ValueError as exc: return f"no sound card here ({exc})"
check("volume", sound)
subprocess.run(["taskkill", "/IM", "notepad.exe", "/F"], capture_output=True)
faulthandler.cancel_dump_traceback_later(); print("failed:", failed); sys.stdout.flush(); os._exit(bool(failed))
