"""Deus himself: ears, eye, voice and hands around the brain, in one program that is always there.

Asleep, he waits for his name. Once called, a conversation goes on until it is ended or long forgotten: he hears everything,
answers only what his person says to him, and is silent when in doubt. What was not meant for him is not kept anywhere.
"""

import json
import logging
import os
import queue
import random
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from logging.handlers import RotatingFileHandler
from pathlib import Path

os.environ.setdefault("KMP_BLOCKTIME", "0")  # Threads that finished listening must not keep the processor busy.

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "core")]

import core  # noqa: E402
import ears  # noqa: E402
import lines  # noqa: E402
import mouth  # noqa: E402
import sense  # noqa: E402
import tools  # noqa: E402
import who  # noqa: E402
import windows  # noqa: E402

log = logging.getLogger("body")
DEFAULTS = {"microphone": "", "humor": "on", "voice": "deus", "volume": 90, "pace": 100, "only_me": True, "captions": True,
            "whole_screen": True, "briefing": True, "work_trail": True, "session_minutes": 30,
            "call_threshold": 0.5, "briefed": "", "warned": "", "not_me": [], "me": []}
_CALL_APPS = re.compile(r"zoom meeting|פגישת zoom|microsoft teams|google meet|meet -|שיחת וידאו|שיחה קולית|facetime|discord call", re.I)
_PRIVATE_WINDOW = re.compile(r"incognito|inprivate|גלישה בסתר|private browsing|password|סיסמ|bank|בנק", re.I)

ABOUT = """אתה דאוס, והגוף שלך הוא המחשב הזה: אתה שומע, מדבר, רואה את המסך כשצריך, ומפעיל את המחשב בעצמך.
הוא אומר "דאוס" פעם אחת, ומאותו רגע אתם בשיחה עד שהוא מסיים. מגיע אליך רק מה שנאמר אליך, בתמלול אוטומטי, אז שם או מילה משובשים הבן לפי ההקשר.
כשאתה פועל על המסך, העין שלך זזה הצידה לבד. לחיצה לפי שם עדיפה על לחיצה לפי מקום.
כשהוא נפרד או אומר לילה טוב, הפעל end_conversation."""
HUMOR = {"off": "ההומור שלך כבוי עכשיו. ענייני וחם.",
         "on": "ההומור שלך: יבש, קצר, בתזמון טוב. בערך פעם בשלוש תשובות, ולא כשהוא לחוץ, עצוב או ממהר.",
         "wild": "ההומור שלך משוחרר: עוקץ, שובב, מפתיע, כמעט בכל תשובה. עדיין לא על חשבון העזרה, ולא על דברים שכואבים."}
MODES = {"normal": "", "training": "מצב אימון: הוא מתאמן עכשיו. עד שבע מילים בתשובה, אנרגטי.",
         "editing": "מצב עריכה: הוא עורך או מקליט. ענה הכי קצר שאפשר, ובלי יוזמות.", "sleep": "מצב שינה: לילה. דבר בשקט ובקיצור."}


class Eye:
    """The program that is seen. Started again if it falls."""

    def __init__(self, heard, run: bool = True):
        self._heard, self._process, self._lock = heard, None, threading.Lock()
        self._last: dict = {}
        self.captured, self.closing, self.about = threading.Event(), False, ""
        if run:
            threading.Thread(target=self._keep, daemon=True, name="eye").start()

    def _keep(self) -> None:
        falls = 0
        while not self.closing:
            began = time.monotonic()
            self._process = subprocess.Popen(
                [sys.executable, str(HERE / "eye.py")], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=open(core.data_folder() / "eye.log", "w", encoding="utf-8"), encoding="utf-8", errors="replace", **windows.QUIET)
            self(**self._last)
            for line in self._process.stdout:
                try:
                    event = json.loads(line)
                    if "captured" in event:
                        self.captured.set()
                    elif "ready" in event:
                        self.about = event["ready"]
                        log.info("The eye is open: %s", self.about)
                    self._heard(event)
                except Exception:
                    log.exception("The eye said something strange")
            falls = falls + 1 if time.monotonic() - began < 60 else 0
            if not self.closing:
                log.warning("The eye closed by itself")
                time.sleep(min(60, 1 + 3 * falls))

    def __call__(self, **line) -> None:
        self._last |= {k: line[k] for k in ("settings", "microphones", "state", "show", "mood") if k in line}
        with self._lock:
            try:
                self._process.stdin.write(json.dumps(line, ensure_ascii=False) + "\n")
                self._process.stdin.flush()
            except (OSError, ValueError, AttributeError):
                pass

    def close(self) -> None:
        self.closing = True
        self(quit=True)


class Body:
    def __init__(self, folder: Path, brain: core.Core, models: Path, devices: bool = True, show: bool = True):
        self.folder, self.brain, self.models, self.devices = folder, brain, models, devices
        self.store = tools.Store(folder / "body.json", {})
        self.settings = self.store.value = DEFAULTS | self.store.value
        old = Path(os.environ.get("DEUS_DATA") or Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "DEUS")
        self.memory = tools.Memory(folder, old)
        self.state, self.ready = "sleep", False
        self.session = self.muted = False
        self.mode_now, self.dictating = "normal", False
        self.lesson: dict | None = None
        self.addressed = self.answered = 0.0   # When he was last spoken to, and when he last finished speaking.
        self.question = False                  # Whether his last words were a question.
        self.last_words = self.last_answer = self.rejected = ""
        self.number, self.thinking = 0, False
        self.ending, self.guarded, self.early_call = False, 0.0, False
        self.heard: list[tuple[str, bool]] = []  # For tests: what was understood, and whether it was for him.
        self.timing: dict = {}
        self.took = 0.0  # Seconds from his person's last word to his voice, the last time.
        self._early: dict = {}
        self._pool = ThreadPoolExecutor(3, "body")
        self._turns: queue.Queue = queue.Queue()
        self.eye = Eye(self._from_eye, show)
        self.reminders = tools.Reminders(folder, self._ring)
        self.tools = tools.Tools(self, self.memory, self.reminders)
        self.TOOLS, self.use, self.risky = self.tools.TOOLS, self.tools.use, self.tools.risky
        brain.body, brain.on_news = self, self._news
        self.trail_store = tools.Store(folder / "trail.json", [])
        self.ears = self.mouth = self.microphone = self.listen = self.voices = self.judge = None
        self._tell_eye()

    # -- Waking up ---------------------------------------------------------------

    def start(self) -> None:
        """Loads everything. The brain first, then what hears, then what speaks."""
        began = time.monotonic()
        self._pool.submit(self._warm_brain)
        threads = max(2, min(8, windows.cores()))
        listen = self._pool.submit(sense.Listener, self.models / "whisper-he", threads)
        self.voices = who.Voices(self.models / "speaker.onnx", self.folder / "voice.bin")
        self.speaker = mouth.Speaker(lambda samples, rate: self.cleaner.played(samples, rate), False)
        self.cleaner = ears.Cleaner()
        call = ears.CallDetector(self.models / "wake", HERE / "call.npz")
        self.ears = ears.Ears(ears.SpeechDetector(), call, ears.EndDetector(self.models / "turn.onnx"), self)
        self.ears.threshold = self.settings["call_threshold"]
        voice = mouth.Voice(self.models, self.folder / "lines", self.settings["voice"])
        self.mouth = mouth.Mouth(voice, self.speaker, self._line)
        self.mouth.pace, self.speaker.volume = self.settings["pace"] / 100, self.settings["volume"] / 100
        self.listen = listen.result()
        self.listen.hint = ", ".join(x for x in ("דאוס", self.memory.name, self.settings.get("words", "")) if x)
        for work in (self._understand_all, self._pulse, self._watch):
            threading.Thread(target=work, daemon=True, name=work.__name__).start()
        if self.devices:
            self.speaker = self.mouth.speaker = mouth.Speaker(lambda samples, rate: self.cleaner.played(samples, rate))
            self.speaker.volume = self.settings["volume"] / 100
            self.microphone = ears.Microphone(self.settings["microphone"], self.hear)
            self.eye(settings=self.settings, microphones=ears.microphones())
            threading.Thread(target=self._prepare_lines, daemon=True).start()
        self.ready = True
        log.info("Deus is awake after %.1f s", time.monotonic() - began)
        if self.devices:
            self._first_time()

    def _warm_brain(self) -> None:
        self.judge = sense.Judge(self.brain.claude, self.folder, examples=self._examples)
        self.judge.warm()
        self.brain._remember_start(self.system(), [])
        self.brain.prewarm()

    def _prepare_lines(self) -> None:
        """His short lines are spoken to the disk once, when nothing else happens."""
        time.sleep(20)
        for line in lines.KEPT:
            while self.session or self.mouth.busy:
                time.sleep(2)
            for sentence in mouth.sentences(line, True)[0]:
                self.mouth.voice.speak(mouth.speakable(sentence), self.mouth.pace, keep=True)
            time.sleep(0.3)

    def _first_time(self) -> None:
        time.sleep(1.5)
        if self.voices.print is None and self.settings["only_me"]:
            self.begin_lesson()
        elif self.early_call:
            self.wake()
        else:
            self.eye(show="corner", enter="pop")
            self.mouth.sound("wake")
            time.sleep(2)
            if not self.session:
                self.eye(show="off")

    def system(self) -> str:
        return "\n".join(x for x in (ABOUT, self.memory.text(), HUMOR.get(self.settings["humor"], ""), MODES[self.mode_now]) if x)

    def _examples(self) -> str:
        kept = [f"{json.dumps(t, ensure_ascii=False)}: {answer}" for key, answer in (("me", "כן"), ("not_me", "לא")) for t in self.settings[key][-10:]]
        return "\nמה שהאדם עצמו תיקן בעבר:\n" + "\n".join(kept) if kept else ""

    # -- Hearing ------------------------------------------------------------------

    def hear(self, samples: np.ndarray) -> None:
        """10 ms from the microphone."""
        clean = self.cleaner.heard(samples)
        if not self.muted:
            self.ears.feed(clean)

    def on_start(self, turn) -> None:
        turn.while_talking = self.mouth.busy

    def on_speech(self, turn) -> None:
        if self.session and not self.mouth.busy:
            self.eye(level=min(1.0, self.ears.level * 9))
        if not (turn.while_talking and self.mouth.busy) or getattr(turn, "cut", False):
            return
        if turn.speech > 0.25:
            self.speaker.duck = 0.45
        # His person speaks over him: he stops, as people do. Nobody else can stop him.
        if turn.speech > 0.55 and not getattr(turn, "checked", 0) > turn.speech - 0.35:
            turn.checked = turn.speech
            if self._mine(turn.sound):
                turn.cut = True
                self.mouth.stop()

    def on_call(self, turn, score: float) -> None:
        log.info("Heard his name (%.2f)", score)
        if not self.session and not self.lesson and score > 0.9 and self._mine(turn.sound):
            turn.popped = True
            self._appear()
            self.eye(state="listen")

    def on_pause(self, turn) -> None:
        """Starts to understand before it is certain that the sentence ended."""
        if self._worth(turn):
            self._early = {"blocks": turn.speech, "turn": turn, "text": self._pool.submit(self.listen, turn.sound, lambda said=turn.speech: turn.speech == said)}

    def on_end(self, turn) -> None:
        self.speaker.duck = 1.0
        turn.ended = time.monotonic()
        self._turns.put(turn)

    def _worth(self, turn) -> bool:
        """Asleep, only what may be his name is turned into words at all."""
        return bool(self.session or self.lesson or self.dictating or turn.called > 0.12)

    def _mine(self, sound: np.ndarray, sure: bool = False) -> bool:
        if not self.settings["only_me"]:
            return True
        try:
            return self.voices.mine(sound, sure)
        except Exception:
            log.exception("The voice was not compared")
            return not sure

    def _understand_all(self) -> None:
        while True:
            turn = self._turns.get()
            try:
                self._understand(turn)
            except Exception:
                log.exception("A sentence was not understood")

    def _text(self, turn) -> str:
        early = self._early
        if early.get("turn") is turn and early["blocks"] == turn.speech:
            return early["text"].result()
        return self.listen(turn.sound)

    def _understand(self, turn) -> None:
        if not self._worth(turn) or turn.speech < 0.12:
            return
        if self.lesson:
            self._lesson_take(turn)
            return
        sound = turn.sound
        text = self._text(turn)
        turn.understood = time.monotonic()
        mine = self._mine(sound)
        called = bool(sense.NAME.search(text))
        log.debug("Understood %r, mine=%s (%s), his name %.2f", text, mine, self.voices.likeness(sound), turn.called)
        if not self.session:
            # Whisper sometimes writes his name as another word. A very sure ear is enough then.
            if mine and (called or turn.called > 0.93 and len(text.split()) <= 3):
                self.wake(sense.without_name(text) if called else "", popped=getattr(turn, "popped", False))
            elif getattr(turn, "popped", False):
                self._vanish()
            return
        if not text:
            return
        meant = mine and self._meant(text, turn)
        self.heard.append((text, meant))
        del self.heard[:-50]
        if not meant:
            self.rejected = text if mine else ""
            if mine:
                self.eye(twitch=1)
            return
        self.timing = {"ended": turn.ended, "understood": turn.understood, "quiet": turn.quiet, "meant": time.monotonic()}
        if self.brain.pending and core.plain(text) in core.YES and not self._mine(sound, sure=True) and self.settings["only_me"]:
            self.say(lines.NOT_SURE)
            return
        self.told(text)

    def _meant(self, text: str, turn) -> bool:
        if self.dictating or sense.quick(text) in ("not_me", "me", "stop"):
            return True
        since = time.monotonic() - max(self.answered, self.addressed)
        in_call = bool(_CALL_APPS.search(windows.front()["title"]))
        sure = sense.local(text, since, self.question or bool(self.brain.pending))
        if in_call:  # He hears only one side of it, and would answer the wrong person.
            return bool(sense.NAME.search(text))
        if sure is not None:
            return sure
        if self.thinking or turn.while_talking:
            since = min(since, 5)
        answer = self.judge(text, f"אדם: {self.last_words} דאוס: {self.last_answer}", since, windows.front()["title"]) if self.judge else None
        return since < 15 if answer is None else answer

    # -- A conversation ---------------------------------------------------------------

    def _appear(self, way: str = "") -> None:
        big = self.mode_now not in ("editing", "sleep")
        self.eye(show="big" if big else "corner", enter=way or random.choice(["pop", "pop", "peek", "sleepy", "drop", "zoom", "spin"]))

    def _vanish(self) -> None:
        self.eye(show="off", text="", said="", state="listen" if self.session else "mute" if self.muted else "sleep")

    def _tell_eye(self, **more) -> None:
        state = ("mute" if self.muted else "talk" if self.mouth and self.speaker.busy else "think" if self.thinking
                 else "listen" if self.session else "sleep")
        if state != self.state or more:
            self.state = state
            self.eye(state=state, **more)

    def wake(self, words: str = "", popped: bool = False) -> None:
        if not self.ready:  # Called while he is still waking up. He shows that he heard, and answers when he can.
            self.early_call = True
            self.eye(show="corner", state="think", enter="sleepy")
            return
        if self.muted:
            self.mute(False)
        self.session, self.ending = True, False
        self.addressed = time.monotonic()
        if not popped:
            self._appear("pop" if words else "")
        self.mouth.sound("wake")
        self._tell_eye()
        if words:
            self.told(words)
            return
        # "Deus... tell me": whoever goes on talking does not want a greeting in the middle.
        until, number = time.monotonic() + 0.55, self.number
        while time.monotonic() < until:
            if self.ears and self.ears.turn or not self._turns.empty():
                return
            time.sleep(0.03)
        if number == self.number:
            self.say(lines.hello(self.settings["humor"]))

    def sleep(self, goodbye: bool = True) -> None:
        self.session = self.dictating = self.ending = False
        if goodbye:
            self.say(lines.bye(self.settings["humor"]))
            self.mouth.wait(6)
        if not self.session:
            self.mouth.sound("sleep")
            self._vanish()
            self.state = "sleep"

    def mute(self, closed: bool) -> None:
        self.muted = closed
        self.mouth.sound("mute" if closed else "open")
        if closed:
            self.session = self.dictating = False
            self._vanish()
        self._tell_eye()

    def say(self, line: str) -> None:
        """One of his own short lines."""
        self.last_answer, self.question = line, line.rstrip().endswith("?")
        self.mouth.say(line, keep=True)

    def told(self, text: str, typed: bool = False) -> None:
        """Something was said to him."""
        self.addressed = time.monotonic()
        if self.dictating:
            self._dictate(text)
            return
        what = sense.quick(text)
        if what == "stop" and not self.brain.pending:
            self.number += 1
            self.mouth.stop()
            self._pool.submit(self.brain.hush)
            return
        if what == "sleep":
            self.number += 1
            self.mouth.stop()
            self._pool.submit(self.sleep)
        elif what == "mute":
            self.say(lines.MUTED)
            self.mouth.wait(6)
            self.mute(True)
        elif what == "not_me":
            self._correct("not_me", self.last_words)
            self.number += 1
            self.mouth.stop()
            self._pool.submit(self.brain.hush)
            self.say(lines.pick(lines.NOT_ME))
        elif what == "me" and self.rejected:
            words, self.rejected = self.rejected, ""
            self._correct("me", words)
            self.ask(words)
        elif what == "time":
            self._appear_if_away()
            self.say(sense.clock())
        elif what in ("quieter", "louder") and windows.WINDOWS:
            windows.volume(change=-15 if what == "quieter" else 15)
            self.mouth.sound("open")
        elif what == "again" and self.last_answer:
            self._appear_if_away()
            self.mouth.say(self.last_answer)
        else:
            self.ask(text)

    def _correct(self, kind: str, words: str) -> None:
        """His person said that he was wrong about whom a sentence was for. It makes the next guess better."""
        if words:
            self.settings[kind] = (self.settings[kind] + [words[:120]])[-20:]
            self.store.save()
            if self.judge:
                self._pool.submit(self.judge._end)

    def _appear_if_away(self) -> None:
        if self.eye._last.get("show") != "big":
            self._appear("pop")

    def ask(self, words: str) -> None:
        self.number += 1
        self.last_words, self.question = words, False
        self.mouth.stop()
        self._appear_if_away()
        threading.Thread(target=self._answer, args=(self.number, words), daemon=True, name="answer").start()

    def _answer(self, number: int, words: str) -> None:
        began, spoken = time.monotonic(), []
        self.thinking = True
        self._tell_eye(said=words, text="")

        def on_text(piece: str) -> None:
            if number != self.number:
                return
            if not spoken and piece.strip():
                self.timing["first_words"] = time.monotonic()
                self.thinking = False
            if spoken or piece.strip():
                spoken.append(piece)
                self.mouth.words(piece)

        def patience() -> None:
            if number == self.number and not spoken and self.thinking and not self.mouth.busy:
                self.mouth.say(lines.pick(lines.WAIT), keep=True)

        wait = threading.Timer(3.2, patience)
        wait.daemon = True
        wait.start()
        try:
            answer = self.brain.say(words, self.system(), on_text)
        except Exception:
            log.exception("The answer failed")
            answer = "אירעה תקלה במוח שלי. הפרטים נשמרו ביומן."
        wait.cancel()
        if number != self.number:
            return
        said = core.plain("".join(spoken))
        if core.plain(answer) and core.plain(answer) not in said:
            self.mouth.words("\n" + answer)
        self.mouth.end()
        self.thinking = False
        self.last_answer, self.question = answer, answer.rstrip().endswith("?")
        self._until_said(number)
        first = self.mouth.first_sound
        if "ended" in self.timing and first > began:
            quiet = self.timing["quiet"]
            self.took = first - self.timing["ended"] + quiet
            log.info("From the last word to his voice: %.1f s (waited %.1f, understood %.1f, decided %.1f, thought %.1f)", self.took,
                     quiet, self.timing["understood"] - self.timing["ended"], self.timing["meant"] - self.timing["understood"], self.timing.get("first_words", first) - self.timing["meant"])
            self.timing = {}
        if self.ending:
            self.sleep(goodbye=False)

    def _until_said(self, number: int) -> None:
        while self.mouth.busy and number == self.number:
            time.sleep(0.05)
        self.answered = time.monotonic()
        self._tell_eye()

    def _line(self, line: str) -> None:
        """A sentence begins to sound."""
        self.eye(text=line)
        self._tell_eye()

    # -- By himself --------------------------------------------------------------------

    def _ring(self, item: dict) -> None:
        number = self.number
        self._appear("drop")
        self.mouth.sound("alarm")
        self.say(f"תזכורת: {item['text']}.")
        self.session = self.session or not self.muted
        self.addressed = time.monotonic()
        self._pool.submit(self._until_said, number)

    def _news(self, answer: str) -> None:
        """Long work has finished."""
        while self.thinking or self.mouth.busy:
            time.sleep(0.3)
        self._appear("peek")
        self.last_answer = answer
        self.mouth.say("סיימתי. " + answer)
        self.session = self.session or not self.muted
        self.addressed = time.monotonic()

    def _briefing_is_due(self) -> bool:
        now = time.localtime()
        today = time.strftime("%Y-%m-%d")
        return (self.settings["briefing"] and self.settings["briefed"] != today and 5 <= now.tm_hour < 12 and not self.session and not self.muted
                and self.mode_now == "normal" and windows.idle_seconds() < 30 and not _CALL_APPS.search(windows.front()["title"])
                and self.voices is not None and self.voices.print is not None)

    def _watch(self) -> None:
        """Once in a while: whether the conversation ended, whether it is morning, and what is being worked on."""
        active = 0
        while True:
            time.sleep(15)
            try:
                if self.session and time.monotonic() - max(self.addressed, self.answered) > self.settings["session_minutes"] * 60:
                    self.sleep(goodbye=False)
                self._note_work()
                self._guard()
                active = active + 1 if windows.idle_seconds() < 15 else 0
                if active >= 4 and self._briefing_is_due():
                    self.settings["briefed"] = time.strftime("%Y-%m-%d")
                    self.store.save()
                    self.session, self.addressed = True, time.monotonic()
                    self._appear("sleepy")
                    self.ask("בוקר טוב דאוס. תן לי תדריך בוקר קצר.")
            except Exception:
                log.exception("The watch failed")

    def _guard(self) -> None:
        """Says once, and only when it matters, that the computer needs something."""
        now = time.monotonic()
        if now - self.guarded < 300 or not windows.WINDOWS or self.muted or self.thinking or self.mouth.busy or self.mode_now != "normal":
            return
        self.guarded, found = now, windows.status()
        trouble = ("הסוללה כמעט נגמרת. חבר מטען." if found.get("battery_percent", 100) <= 10 and not found.get("charging")
                   else "נשאר מעט מאוד מקום בדיסק. תגיד לי, ואני אמצא מה לפנות." if found["disk_free_gb"] < 3 else "")
        if trouble and self.settings["warned"] != time.strftime("%Y-%m-%d") + trouble[:6]:
            self.settings["warned"] = time.strftime("%Y-%m-%d") + trouble[:6]
            self.store.save()
            self._appear("peek")
            self.say(trouble)
            self._until_said(self.number)

    def _note_work(self) -> None:
        front = windows.front()
        if not self.settings["work_trail"] or not front["title"] or windows.idle_seconds() > 120 or _PRIVATE_WINDOW.search(front["title"]):
            return
        now, kept = time.time(), self.trail_store.value
        if kept and kept[-1]["title"] == front["title"] and now - kept[-1]["to"] < 90:
            kept[-1]["to"] = now
        else:
            kept.append({"title": front["title"][:120], "program": front["program"], "from": now, "to": now})
        self.trail_store.value = [item for item in kept if now - item["to"] < 48 * 3600][-1500:]
        self.trail_store.save()

    def _pulse(self) -> None:
        """Thirty times a second: the eye moves with his voice. And it goes away when nobody speaks."""
        cleared = True
        while True:
            time.sleep(0.033)
            if self.speaker.busy:
                self.eye(level=min(1.0, self.speaker.level * 5.5))
                cleared = False
            quiet = time.monotonic() - max(self.answered, self.addressed, self.mouth.last_sound)
            if not self.mouth.busy and not self.thinking and not self.lesson:
                if not cleared and quiet > 3.5:
                    cleared = True
                    self.eye(text="", said="")
                if quiet > (14 if self.question else 8) and self.eye._last.get("show", "off") != "off":
                    self._vanish()
            self._tell_eye()

    # -- What the tools ask of him ---------------------------------------------------------

    def step_aside(self) -> None:
        if self.eye._last.get("show") == "big":
            self.eye(show="corner")
            time.sleep(0.25)

    def capture(self, on: bool) -> None:
        self.eye.captured.clear()
        self.eye(capture=on)
        if on:
            self.eye.captured.wait(0.6)

    def trail(self, hours: float) -> dict:
        since, total, last = time.time() - hours * 3600, {}, {}
        for item in self.trail_store.value:
            if item["to"] > since:
                key = (item["title"], item["program"])
                total[key] = total.get(key, 0) + item["to"] - item["from"]
                last[key] = item["to"]
        rows = sorted(total, key=lambda k: -last[k])[:25]
        return {"windows": [{"title": t, "program": p, "minutes": round(total[t, p] / 60, 1), "last": time.strftime("%d.%m %H:%M", time.localtime(last[t, p]))}
                            for t, p in rows]}

    def mode(self, mode: str) -> dict:
        if mode in ("serious", "wild"):
            return self.change("humor", {"serious": "off", "wild": "wild"}[mode])
        if mode == "normal" and self.mode_now == "normal":
            self.change("humor", "on")
        self.mode_now = mode
        self.speaker.volume = self.settings["volume"] / 100 * (0.5 if mode == "sleep" else 1)
        if mode in ("editing", "sleep"):
            self.eye(show="corner")
        return {"mode": mode}

    def dictate(self) -> dict:
        def begin() -> None:
            self.mouth.wait(20)
            self.say(lines.DICTATE)
            self.mouth.wait(8)
            self._vanish()
            self.dictating = True
        self._pool.submit(begin)
        return {"note": "Dictation begins when you finish speaking. Say nothing more"}

    def _dictate(self, text: str) -> None:
        end = re.search(r"\s*(?:דאוס[, ]*)?סוף (?:ה)?הכתבה\W*$", text)
        words = text[:end.start()] if end else text
        if words.strip():
            windows.type_text("\n" if core.plain(words) == "שורה חדשה" else words.strip() + " ")
        if end:
            self.dictating = False
            self.say(lines.DICTATED)

    def end_soon(self) -> dict:
        self.ending = True
        return {"note": "The conversation ends after your goodbye"}

    def show(self, how: str) -> dict:
        self.eye(show=how, enter="pop")
        return {"shown": how}

    def change(self, name: str, value) -> dict:
        kind = type(DEFAULTS[name])
        if kind is bool and isinstance(value, str):
            value = value.casefold() in ("true", "yes", "on", "1", "כן")
        value = kind(value)
        limits = {"volume": (10, 100), "pace": (70, 150), "session_minutes": (1, 600)}
        if name in limits:
            value = min(limits[name][1], max(limits[name][0], value))
        if name == "voice" and value not in mouth.VOICES or name == "humor" and value not in HUMOR:
            raise ValueError(f"{name} cannot be {value}")
        self.settings[name] = value
        self.store.save()
        if self.mouth and name == "voice":
            self.mouth.voice.choose(value)
        elif self.mouth and name == "pace":
            self.mouth.pace = value / 100
        elif self.mouth and name == "volume":
            self.speaker.volume = value / 100
        elif name == "microphone" and self.microphone:
            self.microphone.close()
            self.microphone = ears.Microphone(value, self.hear)
        self.eye(settings=self.settings)
        return {name: value}

    # -- Learning the voice of his person ------------------------------------------------------

    def begin_lesson(self) -> None:
        """A minute, once. Five sentences, and his name four times."""
        self.lesson = {"takes": [], "scores": [], "names": []}
        self._appear("peek")
        self.eye(state="listen")
        name = self.memory.name
        self.mouth.say(f"שלום{' ' + name if name else ''}. אני דאוס. לפני שמתחילים, אני רוצה להכיר את הקול שלך, כדי שאענה רק לך. "
                       "תקרא בקול את מה שכתוב על המסך.")
        self.mouth.wait(25)
        self._lesson_next()

    def _lesson_next(self) -> None:
        at = len(self.lesson["takes"])
        if at < len(lines.LESSON):
            self.eye(said=f"תקרא בקול, משפט {at + 1} מתוך {len(lines.LESSON)}", text=lines.LESSON[at])
        else:
            self.eye(said=f"ועכשיו רק זה, {len(self.lesson['scores']) + 1} מתוך {len(lines.CALLS)}", text=lines.CALLS[len(self.lesson["scores"])])
        self.lesson["open"] = True

    def _lesson_take(self, turn) -> None:
        lesson = self.lesson
        if not lesson.get("open") or turn.while_talking:
            return
        if len(lesson["takes"]) < len(lines.LESSON):
            if turn.speech < 1.2:
                return  # A cough, or a word to somebody else.
            lesson["takes"].append(turn.sound)
        else:
            lesson["scores"].append(turn.called)
            lesson["names"].append(turn.sound)
        self.mouth.sound("open")
        if len(lesson["scores"]) < len(lines.CALLS):
            self._lesson_next()
            return
        self.eye(text="", said="")
        if not self.voices.learn(lesson["takes"], lesson["names"]):
            self.lesson = {"takes": [], "scores": [], "names": []}
            self.mouth.say("לא יצא לי ברור. אולי היה רעש, או שדיברו שני אנשים. ננסה שוב, במקום שקט.")
            self.mouth.wait(20)
            self._lesson_next()
            return
        # A name that he hears less clearly from this person needs a lower bar.
        weakest = sorted(lesson["scores"])[len(lesson["scores"]) // 2]
        self.settings["call_threshold"] = self.ears.threshold = round(float(np.clip(weakest * 0.6, 0.2, 0.5)), 2)
        self.store.save()
        log.info("The voice was learned. His name was heard at %s", [round(s, 2) for s in lesson["scores"]])
        self.lesson = None
        self.session, self.addressed = True, time.monotonic()
        self.mouth.say("זהו, עכשיו אני מכיר אותך. מהיום אתה אומר דאוס, ואני פה. אז מה עושים?")
        self.question = True
        self._pool.submit(self._until_said, self.number)

    # -- The eye's menu and the keyboard -----------------------------------------------------------

    def _from_eye(self, event: dict) -> None:
        if "type" in event:
            self.session = True
            self.told(event["type"], typed=True)
        elif "set" in event:
            for name, value in event["set"].items():
                if name in DEFAULTS and value != self.settings[name]:
                    self.change(name, value)
        elif event.get("do") == "wake":
            self._pool.submit(self.wake)
        elif event.get("do") == "mute":
            self._pool.submit(self.mute, not self.muted)
        elif event.get("do") == "enroll":
            self._pool.submit(self.begin_lesson)
        elif event.get("do") == "archive":
            page = self.brain.archive.path
            if page.exists() and windows.WINDOWS:
                os.startfile(page)
        elif event.get("do") == "leave":
            self.leave()

    def key(self, what: str) -> None:
        if what == "type":
            self.eye(type=True)
        else:
            self._from_eye({"do": what})

    def report(self) -> dict:
        """For checks: is everything there?"""
        return {"ready": self.ready, "microphone": bool(self.microphone and self.microphone.open), "eye": self.eye.about,
                "speaker": self.speaker.problem or "ok" if self.ready else "", "voice_known": bool(self.voices and self.voices.print is not None),
                "state": self.state, "session": self.session, "brain": bool(self.brain.main and not self.brain.main.closed)}

    def leave(self) -> None:
        self.eye.close()
        self.brain.stop_all()
        time.sleep(0.3)
        os._exit(0)


def main() -> None:
    folder = core.data_folder()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s", handlers=[
        RotatingFileHandler(folder / "core.log", maxBytes=800_000, backupCount=1, encoding="utf-8")])
    logging.getLogger("faster_whisper").setLevel(logging.WARNING)
    logging.getLogger("comtypes").setLevel(logging.WARNING)
    windows.full_speed()
    for attempt in range(20):  # After a fall, Windows may need a moment to let go of the address.
        try:
            server = core.serve(folder)
            break
        except OSError as exc:
            log.warning("The address is taken: %s", exc)
            time.sleep(1.5)
    else:
        sys.exit(3)
    brain = server.RequestHandlerClass.core
    threading.Thread(target=server.serve_forever, daemon=True, name="server").start()
    body = Body(folder, brain, folder / "models")
    log.info("Deus %s", core.VERSION)
    try:
        windows.hotkeys({"wake": "ctrl+alt+d", "type": "ctrl+alt+t", "mute": "ctrl+alt+m"}, body.key)
        body.start()
        threading.Event().wait()
    except Exception:
        log.exception("Deus could not wake")
        body.eye.close()
        brain.stop_all()
        os._exit(4)


if __name__ == "__main__":
    main()
