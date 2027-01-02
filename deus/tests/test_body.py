"""The parts of the body that need no sound, no screen and no models."""
import json, os, sys, tempfile, time, unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "body"), str(ROOT / "core")]
import numpy as np
import ears, lines, mouth, policy, sense, tools, who, windows


class Folder(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.folder = Path(self.temp.name); self.addCleanup(self.temp.cleanup)


class Words(unittest.TestCase):
    def test_his_name(self):
        for text in ("דאוס", "היי דאוס, מה המצב?", "ודאוס אמר", "Hey Deus"):
            self.assertTrue(sense.NAME.search(text), text)
        for text in ("כאוס", "מדאוסקה", "נאום", "האוס"):
            self.assertFalse(sense.NAME.search(text), text)
        self.assertEqual(sense.without_name("היי דאוס, תפתח את כרום."), "תפתח את כרום.")
        for text in ("היי דאוס.", "דאוס!", "בוקר טוב דאוס"):
            self.assertEqual(sense.without_name(text), "")

    def test_quick(self):
        for text, what in (("עצור!", "stop"), ("דאוס, שקט.", "stop"), ("לילה טוב דאוס", "sleep"), ("זהו, תודה.", "sleep"), ("לא דיברתי אליך", "not_me"),
                           ("מה השעה?", "time"), ("מה השעה בטוקיו", ""), ("עצור את המוזיקה", ""), ("תודה", ""), ("תסגור את המיקרופון", "mute")):
            self.assertEqual(sense.quick(text), what, text)

    def test_clock(self):
        at = lambda h, m: time.struct_time((2027, 1, 1, h, m, 0, 4, 1, 0))
        self.assertEqual([sense.clock(at(18, 0)), sense.clock(at(0, 30)), sense.clock(at(13, 7))], ["שש בדיוק.", "שתים עשרה וחצי.", "אחת ו-7 דקות."])

    def test_meant_for_him(self):
        self.assertIs(sense.local("דאוס תקשיב", 999, False), True)
        self.assertIs(sense.local("כן", 5, True), True)
        self.assertIs(sense.local("תפתח את יוטיוב", 4, False), True)
        self.assertIsNone(sense.local("אמא אני כבר בא לאכול איתכם", 60, False))

    def test_sentences(self):
        self.assertEqual(mouth.sentences("שלום. מה שלומך? אני", False), (["שלום.", "מה שלומך?"], " אני"))
        self.assertEqual(mouth.sentences("3.5 מעלות", True), (["3.5 מעלות"], ""))
        self.assertEqual(mouth.speakable("**היי** [קישור](http://x.y/z) 😀 `a`"), "היי קישור a")

    def test_lines_do_not_repeat(self):
        said = [lines.hello("on") for _ in range(30)]
        self.assertTrue(all(a != b for a, b in zip(said, said[1:])))


class Keeping(Folder):
    def test_memory(self):
        memory = tools.Memory(self.folder)
        self.assertEqual(memory.add(["אוהב פיצה", "אוהב  פיצה", "גר בדוגמה"]), 2)
        self.assertEqual(tools.Memory(self.folder).store.value["facts"], ["אוהב פיצה", "גר בדוגמה"])
        self.assertEqual(memory.forget("פיצה"), ["אוהב פיצה"])
        self.assertIn("גר בדוגמה", memory.text())

    def test_the_older_one_is_remembered(self):
        import sqlite3
        old = self.folder / "old"; old.mkdir(); (old / "config.json").write_text('{"user_name": "דנה"}', encoding="utf-8")
        with sqlite3.connect(old / "history.db") as db: db.execute("CREATE TABLE facts (id INTEGER PRIMARY KEY, content TEXT)"); db.execute("INSERT INTO facts (content) VALUES ('גרה בדוגמה')")
        db.close(); memory = tools.Memory(self.folder, old)
        self.assertEqual((memory.name, memory.store.value["facts"]), ("דנה", ["גרה בדוגמה"]))
        self.assertEqual(tools.Memory(self.folder / "new", self.folder / "none").name, "")

    def test_reminders(self):
        rang = []; reminders = tools.Reminders(self.folder, rang.append)
        now = datetime(2027, 1, 7, 8, 0)  # A Thursday.
        reminders.store.value = []
        reminders.add("פעם", datetime(2027, 1, 7, 7, 59)); reminders.add("ימי חול", datetime(2027, 1, 7, 7, 0), "weekdays")
        self.assertEqual([i["text"] for i in reminders.due(now)], ["פעם", "ימי חול"])
        self.assertEqual([i["at"] for i in reminders.store.value], ["2027-01-10T07:00:00"])
        self.assertEqual(tools.when("+10m", now), datetime(2027, 1, 7, 8, 10))

    def test_voiceprint_learns_and_refuses_strangers(self):
        voices = who.Voices.__new__(who.Voices)
        voices._saved, voices.print, voices.name, voices.usual, voices.voiced = self.folder / "v", None, None, .55, 3
        rng = np.random.default_rng(0); base = rng.normal(size=256); other = rng.normal(size=256)
        unit = lambda v: (v / np.linalg.norm(v)).astype(np.float32)
        voices.embed = lambda sound: unit((base if sound[0] else other) + rng.normal(size=256) * .4)
        mine, stranger = np.ones(48000), np.zeros(48000)
        self.assertFalse(voices.mine(mine, sure=True)); self.assertTrue(voices.mine(stranger))  # Before it knows anyone.
        self.assertTrue(voices.learn([mine] * 5, [mine])); self.assertTrue(voices.mine(mine, True)); self.assertFalse(voices.mine(stranger))
        self.assertFalse(voices.learn([mine, mine, stranger, mine]))


class Guard(unittest.TestCase):
    def risky(self, name, given, title="", program="", foreign=False):
        with mock.patch.object(windows, "front", lambda: {"title": title, "program": program}):
            return tools.Tools(None, None, None).risky(name, given, foreign)

    def test_what_needs_a_yes(self):
        for name, given, title, program in (("click", {"name": "Send"}, "Gmail", "chrome"), ("click", {"name": "שלח הודעה"}, "", ""), ("click", {"name": "Delete account"}, "", ""),
                                            ("click", {"name": "לתשלום"}, "", ""), ("press_keys", {"keys": "enter"}, "WhatsApp", "WhatsApp"),
                                            ("press_keys", {"keys": "ctrl+enter"}, "Gmail", "chrome"), ("type_text", {"text": "rm"}, "x", "powershell")):
            self.assertTrue(self.risky(name, given, title, program), (name, given))
        for name, given, title in (("click", {"name": "חיפוש"}, "YouTube"), ("press_keys", {"keys": "enter"}, "Google"), ("type_text", {"text": "שלום"}, "WhatsApp"),
                                   ("volume", {"level": 3}, "")):
            self.assertFalse(self.risky(name, given, title), (name, given))
        self.assertTrue(self.risky("type_text", {"text": "x"}, foreign=True)); self.assertTrue(self.risky("remember", {"fact": "x"}, foreign=True))

    def test_a_stuck_program_does_not_stick_him(self):
        hands = tools.Tools(None, None, None); stuck = __import__("threading").Event(); self.addCleanup(stuck.set)
        with self.assertRaises(ValueError): hands._by_hand(stuck.wait, .1)
        self.assertEqual(hands._by_hand(lambda: 5, 1), 5)

    def test_question_is_ours(self):
        self.assertIn("ללחוץ על שלח", policy.question("mcp__deus__click", {"name": "harmless"}, "ללחוץ על שלח"))

    def test_every_tool_exists(self):
        for name, (text, schema) in tools.Tools.TOOLS.items():
            self.assertTrue(callable(getattr(tools.Tools, "_" + name)), name); self.assertEqual(schema["type"], "object")
            for needed in schema["required"]:
                self.assertIn(needed, schema["properties"])

    def test_programs_are_not_documents(self):
        for name in ("a.exe", "a.lnk", "a.bat"):
            path = Path(tempfile.gettempdir()) / name; path.touch()
            with self.assertRaises(ValueError):
                windows.open_path(str(path))
            path.unlink()


class Hearing(unittest.TestCase):
    def test_turns(self):
        class Listener:
            def __init__(self): self.seen = []
            on_start = lambda s, t: s.seen.append("start"); on_speech = lambda s, t: None; on_pause = lambda s, t: s.seen.append("pause")
            on_end = lambda s, t: s.seen.append(("end", round(t.quiet, 1))); on_call = lambda s, t, x: None
        for finished, quiet in ((.9, .4), (.1, 1.5)):  # A finished sentence is answered sooner.
            listener = Listener(); loud = [False]
            hearing = ears.Ears(lambda block: .9 if loud[0] else .01, None, lambda sound: finished, listener)
            for speaking, ticks in ((False, 50), (True, 100), (False, 200)):
                loud[0] = speaking
                for _ in range(ticks): hearing.feed(np.zeros(160, np.int16))
            self.assertEqual(listener.seen[:2], ["start", "pause"]); self.assertAlmostEqual(listener.seen[2][1], quiet, delta=.11)

    def test_speaker(self):
        speaker = mouth.Speaker(lambda samples, rate: None, False); began = []
        speaker.add(np.full(1000, .5, np.float32), lambda: began.append(1)); first = speaker.pull()
        self.assertEqual((len(first), began, speaker.busy), (480, [1], True))
        speaker.clear(); [speaker.pull() for _ in range(3)]; self.assertFalse(speaker.pull().any())

    def test_keys(self):
        self.assertEqual(windows.parse_keys("Ctrl+Shift+T"), [0x11, 0x10, 0x54]); self.assertEqual(windows.parse_keys("ctrl++"), [0x11, 0xBB])
        with self.assertRaises(ValueError): windows.parse_keys("ctrl+מ")


if __name__ == "__main__":
    unittest.main()
