"""A whole conversation without a microphone: made voices speak to Deus, and what he does is checked. Usage: sim.py MODELS [PART]"""
import json, os, queue, sys, tempfile, threading, time
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
models, part = Path(sys.argv[1]).resolve(), sys.argv[2] if len(sys.argv) > 2 else "all"
home = Path(tempfile.mkdtemp()); (home / "core").mkdir()
real = os.environ.get("SIM_CLAUDE")
if not real:
    fake = home / ("claude.cmd" if os.name == "nt" else "claude")
    fake.write_text(f'@"{sys.executable}" -X utf8 "{ROOT / "tests/fake_claude.py"}" %*\n' if os.name == "nt"
                    else f'#!/bin/sh\nexec "{sys.executable}" "{ROOT / "tests/fake_claude.py"}" "$@"\n'); fake.chmod(0o755)
    os.environ["CLAUDE_CONFIG_DIR"] = str(home / "conf")
os.environ.update(SIM="1", DEUS_CLAUDE=real or str(fake), DEUS_CORE_HOME=str(home / "core"), DEUS_DATA=str(home / "old"))
(home / "core/settings.json").write_text(json.dumps({"port": 8790 + os.getpid() % 200, "workspace": str(home / "Deus"), **({"model": "sonnet"} if real else {})}))
sys.path[:0] = [str(ROOT / "body"), str(ROOT / "core")]
import body, core, mouth, ears  # noqa: E402
import logging; logging.basicConfig(level=logging.INFO, format="      %(name)s %(message)s", stream=sys.stdout); logging.getLogger("faster_whisper").setLevel(40); logging.getLogger("body").setLevel(10)
server = core.serve(home / "core"); threading.Thread(target=server.serve_forever, daemon=True).start()
deus = body.Body(home / "core", server.RequestHandlerClass.core, models, devices=False, show=False)
began = time.time(); deus.start(); print("awake in", round(time.time() - began, 1))
time.sleep(3)
engine = deus.mouth.voice
from scipy.signal import resample_poly
def person(name):
    style = engine._load([str(models / f"voice/voices/{name}.json")])
    def voice(text):
        sound, rate = engine._engine.synthesize(text, lang="he", style=style)
        return (resample_poly(sound, 160, rate // 100) * 15000).astype(np.int16)
    return voice
me, other = person("daniel"), person("noa")
to_say, played, clock = queue.Queue(), [], [0]
spoken = []; line_was = deus.mouth.on_line
def on_line(line): spoken.append(line); print("   דאוס:", line); line_was(line)
deus.mouth.on_line = on_line
rng = np.random.default_rng(0)
def room():
    """Real time: 10 ms out of the speaker, and 10 ms into the microphone, with an echo of him in it."""
    now, echo, at = np.zeros(0, np.int16), [np.zeros(160)] * 8, time.monotonic()
    while True:
        out = deus.speaker.pull().astype(float)
        echo.append(out.reshape(160, 3).mean(1) * 0.3)
        if not len(now) and not to_say.empty(): now = to_say.get()
        piece, now = now[:160], now[160:]
        mic = np.pad(piece.astype(float), (0, 160 - len(piece))) + echo.pop(0) + rng.normal(0, 25, 160)
        deus.hear(np.clip(mic, -32768, 32767).astype(np.int16))
        at += 0.01; time.sleep(max(0, at - time.monotonic()))
threading.Thread(target=room, daemon=True).start()
failed = []
sound = me("תזכיר לי מחר בבוקר לקחת את התיק."); [deus.listen(sound) for _ in range(2)]; slow = min(5, max(1, deus.listen.took / 1.3)); print("understanding a sentence takes", round(deus.listen.took, 1), flush=True)
def check(name, good): print("OK  " if good else "FAIL", name, flush=True); failed.extend([] if good else [name])
def hear(voice, text, wait=9, until=None):
    print("אומר:" if voice is me else "אחר:", text, flush=True)
    sound = voice(text); before = len(spoken); to_say.put(sound); ended = time.time() + len(sound) / 16000
    while time.time() < ended + wait * slow:
        if until and until(): break
        time.sleep(0.05)
    return round(time.time() - ended, 1), spoken[before:]
said = lambda n: (lambda: len(spoken) > n)
quiet = lambda: [time.sleep(0.4), deus.mouth.wait(20), time.sleep(0.5)]
if part == "first":
    threading.Thread(target=deus.begin_lesson, daemon=True).start(); time.sleep(1); deus.mouth.wait(40); time.sleep(.6)
    for line in body.lines.LESSON: hear(me, line, 1.6)
    for line in body.lines.CALLS: hear(me, line + ".", 1.6)
    time.sleep(1); check("he learned the voice in one go", deus.lesson is None and deus.voices.print is not None)
    print("threshold", deus.settings["call_threshold"], "usual", deus.voices.usual); quiet()
    n = len(spoken); hear(other, "מה השעה?", 4); check("and a stranger is not answered", len(spoken) == n)
    hear(me, "מה השעה?", 8, said(n)); check("his person is", len(spoken) > n)
else: deus.voices.learn([me(line) for line in body.lines.LESSON], [me(line + ".") for line in body.lines.CALLS]); print("usual likeness", round(deus.voices.usual, 2))
if part in ("all", "wake"):
    hear(me, "אמא, מה יש לאכול היום בצהריים?", 3); check("asleep, he ignores ordinary talk", not deus.session and not spoken)
    hear(other, "היי דאוס.", 4); check("another voice does not wake him", not deus.session)
    took, lines_ = hear(me, "דאוס.", 8, said(len(spoken))); check(f"his name wakes him ({took}s)", deus.session and bool(lines_)); quiet()
    took, lines_ = hear(me, "מה יש לי מחר ביומן?", 10, said(len(spoken))); check(f"no name is needed afterwards ({took}s)", any("ECHO" in x or "מחר" in x for x in lines_) or bool(lines_)); quiet()
    n = len(spoken); hear(other, "תביא לי את המפתחות של האוטו.", 5); check("another person is not answered", len(spoken) == n)
    took, lines_ = hear(me, "לילה טוב דאוס.", 8, lambda: not deus.session); check("good night ends it", not deus.session); quiet()
if part in ("all", "talk"):
    hear(me, "היי דאוס, ספר לי סיפור ארוך על הים.", 10, said(len(spoken))); time.sleep(1.0); check("called and asked in one breath", deus.session and deus.mouth.busy)
    took, _ = hear(me, "רגע, עזוב, תגיד לי משהו אחר לגמרי בבקשה.", 5, lambda: False); check("he was interrupted", any("עזוב" in t or "אחר" in t for t, _ in deus.heard)); quiet()
    took, lines_ = hear(me, "מה השעה?", 6, said(len(spoken))); check(f"the time, without thinking ({took}s)", bool(lines_)); quiet()
    print("heard:", deus.heard)
if part in ("all", "real"):
    first = lambda: len(spoken) > n
    for ask in ["היי דאוס, מה שלומך היום?", "יש לי משחק בדמינטון מחר ואני קצת לחוץ.", "תזכיר לי בעוד שעה לשתות מים.", "ומה עשית עכשיו בעצם?"]:
        n = len(spoken); hear(me, ask, 25, first); quiet()
    print("reminders:", deus.reminders.store.value); check("a reminder was made", bool(deus.reminders.store.value))
print("failed:", failed); os._exit(bool(failed))
