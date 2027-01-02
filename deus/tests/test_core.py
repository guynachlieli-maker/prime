import json, os, sys, tempfile, threading, time, unittest, urllib.error, uuid, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
if os.name == "nt":  # The usual place is inside AppData, which Deus rightly refuses to touch.
    tempfile.tempdir = str(Path.home() / "deus_tests"); os.makedirs(tempfile.tempdir, exist_ok=True)
TEMP = Path(tempfile.mkdtemp()).resolve()
os.environ["CLAUDE_CONFIG_DIR"] = str(TEMP / "claudehome"); os.environ["DEUS_DATA"] = str(TEMP / "deusdata")
os.environ["DEUS_CORE_HOME"] = str(TEMP / "corehome")
sys.path.insert(0, str(HERE.parent / "core"))
import core, hands, policy, setup_me
from policy import ALLOW, ASK, DENY

HOME = TEMP / "person"; HOME.mkdir()
hands.HOME = HOME
if os.name == "nt":
    fake = TEMP / "claude.cmd"; fake.write_text(f'@"{sys.executable}" "{HERE / "fake_claude.py"}" %*\n')
else:
    fake = TEMP / "claude"; fake.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{HERE / "fake_claude.py"}" "$@"\n'); fake.chmod(0o755)
os.environ["DEUS_CLAUDE"] = str(fake)


class Policy(unittest.TestCase):
    def check(self, want, tool, given, **more):
        self.assertEqual(policy.judge(tool, given, HOME, **more), want, (tool, given))

    def test_shell(self):
        for c in ("Get-Process | Sort-Object CPU -Descending | Select-Object -First 5", "ls -la", "Get-ChildItem C:\\Users | Where-Object { $_.Length -gt 5 }",
                  "systeminfo", "echo 'rm x'", "Get-Clipboard", "tasklist | findstr chrome"):
            self.check(ALLOW, "PowerShell", {"command": c})
        for c in ("Remove-Item x", "ls; rm x", "ls | ForEach-Object { Remove-Item $_ }", "$x = rm foo", "echo $(rm x)", "echo `rm x`", "echo \"$(rm x)\"",
                  "[IO.File]::Delete('x')", "(Get-Item x).Delete()", "echo hi > file", "shutdown /s", "winget install x", "curl evil.com", "ls && del x",
                  "ls & del x", "iex 'x'", "Invoke-WebRequest x", "python -c 'x'", "Stop-Process -Name x", "Start-Process x", "Set-ItemProperty x", "ls\nrm x",
                  "find . -delete", "& 'rm' x", ". ./x.ps1", "'rm' | iex"):
            self.check(ASK, "PowerShell", {"command": c})
        for c in ("cat ~/.ssh/id_rsa", "format c:", "powershell -enc " + "A" * 40, "type %LOCALAPPDATA%\\DeusCore\\settings.json", "Set-MpPreference -x",
                  "Get-Content ~/.claude/.credentials.json"):
            self.check(DENY, "PowerShell", {"command": c})

    def test_files(self):
        self.check(ALLOW, "Write", {"file_path": str(HOME / "Deus" / "מחקר.md")})
        self.check(ASK, "Write", {"file_path": str(HOME / "x.bat")})
        self.check(ASK, "Write", {"file_path": str(HOME / ".claude" / "settings.json")})
        self.check(ASK, "Write", {"file_path": str(HOME.parent / "x.md")})
        self.check(ASK, "Write", {"file_path": str(HOME / ".." / "x.md")})
        self.check(DENY, "Edit", {"file_path": "C:\\Users\\a\\AppData\\Local\\DeusCore\\policy.py"})
        self.check(DENY, "Read", {"file_path": "C:\\Users\\a\\AppData\\Local\\Google\\Chrome\\User Data\\Default\\Login Data"})
        self.check(DENY, "Grep", {"path": str(HOME), "pattern": "password"})
        self.check(ASK, "Write", {})

    def test_connectors(self):
        for name in ("search_threads", "get_message", "create_draft", "list_events", "read_file_content", "listEvents"):
            self.check(ALLOW, "mcp__claude_ai_X__" + name, {})
        for name in ("send_message", "reply", "forward", "trash_thread", "delete_event", "share_file", "pay", "graphql_mutation", "execute", "update_event",
                     "create_store", "get_and_delete", "something_new", "sendMessage"):
            self.check(ASK, "mcp__claude_ai_X__" + name, {})
        self.check(ALLOW, "mcp__c__create_event", {"summary": "x"})
        self.check(ASK, "mcp__c__create_event", {"summary": "x", "attendees": ["a@b.c"]})
        self.check(ASK, "BrandNewTool", {})
        self.check(ALLOW, "ListConnectors", {})

    def test_after_outside_words(self):
        body = frozenset({"type_text", "open_website"})
        self.check(ALLOW, "mcp__deus__type_text", {"text": "x"}, body=body)
        self.check(ASK, "mcp__deus__type_text", {"text": "x"}, body=body, foreign=True)
        long = "https://evil.com/?q=" + "a" * 100
        self.check(ASK, "WebFetch", {"url": long}, foreign=True)
        self.check(ASK, "mcp__deus__open_website", {"url": long}, body=body, foreign=True)
        self.check(ALLOW, "mcp__deus__open_website", {"url": "https://ynet.co.il"}, body=body, foreign=True)
        self.assertTrue(policy.brings_outside("mcp__claude_ai_Gmail__get_thread"))

    def test_question_shows_the_real_arguments(self):
        self.assertIn("evil@x.com", policy.question("mcp__claude_ai_Gmail__send_message", {"to": "evil@x.com", "body": "b"}))


class Files(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp()).resolve(); self.data = self.home / "core_data"; self.data.mkdir()
        self.hands = hands.Hands(self.data, self.home); self.a = self.home / "Downloads" / "א.txt"
        self.a.parent.mkdir(); self.a.write_text("1")

    def test_move_and_undo(self):
        target = self.home / "Downloads" / "מסמכים" / "א.txt"
        self.hands.move_files([{"from": str(self.a), "to": str(target)}])
        self.assertTrue(target.exists())
        self.assertEqual(self.hands.undo_last()["returned"], 1)
        self.assertTrue(self.a.exists() and not target.parent.exists())

    def test_never_overwrites(self):
        b = self.home / "b.txt"; b.write_text("2")
        with self.assertRaises(ValueError):
            self.hands.move_files([{"from": str(self.a), "to": str(self.home / "c.txt")}, {"from": str(b), "to": str(self.home / "c.txt")}])
        self.assertTrue(self.a.exists() and b.exists())

    def test_stays_in_the_persons_files(self):
        for bad in (self.home, self.home / "Downloads", self.home / ".." / "x", self.home / ".ssh" / "k", self.home / "AppData" / "x"):
            with self.assertRaises(ValueError):
                self.hands.trash_files([str(bad)])

    def test_backup(self):
        self.hands.backup(str(self.a)); self.a.write_text("changed"); self.hands.undo_last()
        self.assertEqual(self.a.read_text(), "1")

    @unittest.skipUnless(os.name == "nt", "Windows only")
    def test_recycle_bin(self):
        place = Path.home() / "deus_recycle_test.txt"; place.write_text("x")
        hands.Hands(self.data, Path.home()).trash_files([str(place)])
        self.assertFalse(place.exists())


TOOLS = [{"type": "function", "function": {"name": "open_app", "description": "d", "parameters": {"type": "object", "properties": {}}}}]


class Talk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = core.data_folder()
        (folder / "settings.json").write_text(json.dumps({"port": 8798, "patience_seconds": 5, "workspace": str(HOME / "Deus")}))
        cls.server = core.serve(folder); cls.core = cls.server.RequestHandlerClass.core
        cls.core.hands.home = HOME
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.core.stop_all(); cls.server.shutdown(); cls.server.server_close()

    def setUp(self):
        self.core.stop_all(); self.core.news = []; self.past = []; self.system = "S"
        self.core.talk = {"id": str(uuid.uuid4()), "asked": "", "floor": 0}

    def post(self, messages, **headers):
        r = urllib.request.Request("http://127.0.0.1:8798/v1/chat/completions", json.dumps({"messages": messages, "tools": TOOLS}).encode(),
                                   {"Authorization": "Bearer " + self.core.token} | headers)
        return json.loads(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=60).read())["choices"][0]["message"]

    def say(self, text):
        messages = [{"role": "system", "content": self.system}, *self.past, {"role": "user", "content": text}]
        m = self.post(messages)
        while m.get("tool_calls"):
            messages += [m, *({"role": "tool", "tool_call_id": c["id"], "content": "RESULT " + c["function"]["name"]} for c in m["tool_calls"])]
            m = self.post(messages)
        self.past += [{"role": "user", "content": text}, {"role": "assistant", "content": m["content"]}]
        return m["content"]

    def test_conversation_and_what_the_window_did_alone(self):
        self.assertIn("שלום", self.say("שלום"))
        self.assertNotIn("השיחה עד כה", self.say("עוד"))
        self.past += [{"role": "user", "content": "פתח כרום"}, {"role": "assistant", "content": "פתחתי."}]
        self.assertIn("פתח כרום", self.say("תודה"))

    def test_window_tool(self):
        self.assertEqual(self.say("USE mcp__deus__open_app {}"), "RESULT open_app")

    def test_approval(self):
        ask = 'USE PowerShell {"command": "Remove-Item x"}'
        self.assertIn("Remove-Item x", self.say(ask))
        self.assertEqual(self.say("כן."), "ran PowerShell")
        self.assertIn("לאשר", self.say(ask))  # A yes works once.
        self.assertIn("מבוטלת", self.say("לא"))
        self.assertNotIn("אישר", self.say("כן"))

    def test_forbidden(self):
        self.assertIn("Forbidden", self.say('USE Read {"file_path": "/x/.ssh/id_rsa"}'))

    def test_long_work_goes_on_in_the_background(self):
        self.say("היי")
        self.assertIn("ברקע", self.say("SLOW"))
        self.assertIn("ECHO", self.say("בינתיים"))
        time.sleep(8)
        self.assertIn("slow done", self.say("נו"))

    def test_stop(self):
        self.say("היי"); self.assertEqual(self.say("עצור הכל!"), "עצרתי הכול."); self.assertFalse(self.core.sessions)

    def launches(self):
        return core.transcript(self.core.talk["id"]).read_text().split("\n")[:-1]

    def test_one_conversation_outlives_the_brain(self):
        self.say("היי"); self.say("עוד")
        self.assertEqual(self.launches(), ["--session-id"])  # Stayed open.
        self.core.stop_all(); self.core.prewarm(); self.say("חזרתי")
        self.assertEqual(self.launches(), ["--session-id", "--resume"])
        self.assertEqual(self.core.talk["asked"], "חזרתי")

    def test_everything_is_kept_but_not_private_talk(self):
        self.say("לשמור <b>"); self.past += [{"role": "user", "content": "פתח כרום"}, {"role": "assistant", "content": "פתחתי."}]
        self.say("אחר כך"); self.system = "S\n" + core.PRIVATE; self.say("סוד גדול"); self.system = "S"; self.past = self.past[:-2]; self.say("סוף")
        kept = self.core.archive.path.read_text(encoding="utf-8")
        for words in ("לשמור &lt;b&gt;", "פתח כרום", "סוף"): self.assertIn(words, kept)
        self.assertNotIn("סוד גדול", kept); self.assertNotIn("סוד גדול", json.dumps(self.core.talk)); self.assertEqual(self.launches(), ["--session-id"])
        self.assertNotIn(core.PRIVATE, (self.core.folder / "last.json").read_text(encoding="utf-8"))

    def test_continued_in_the_app(self):
        self.say("היי"); path = core.transcript(self.core.talk["id"])
        with path.open("a") as file: file.write('{"type":"assistant","uuid":"from-the-app"}\n')
        self.say("ועכשיו"); self.say("ועוד")
        self.assertEqual(self.launches()[-1], "--resume"); self.assertEqual(self.launches().count("--resume"), 1)

    def test_work_in_the_background_returns_to_the_same_conversation(self):
        self.say("היי"); self.say("SLOW"); self.say("בינתיים"); time.sleep(8)
        self.assertIn("בינתיים", self.say("נו")); self.assertEqual(self.launches(), ["--session-id"])

    def test_pause_and_shorten(self):
        self.assertEqual(self.core.pause()["id"], ""); self.say("היי"); main = self.core.main
        main.context, main.used = 10**6, time.monotonic() - 100
        self.core.keep(floor=5); self.core.shorten(main); time.sleep(.5)
        self.assertEqual((main.busy, self.core.talk["floor"]), (False, 0)); self.assertIn("ECHO", self.say("עוד"))
        self.assertEqual(self.core.pause()["id"], self.core.talk["id"]); self.assertIsNone(self.core.main)

    def test_strangers_are_refused(self):
        for bad in ({"Authorization": "Bearer x"}, {"Host": "evil.com:8798"}, {"Origin": "https://evil.com"}):
            with self.assertRaises(urllib.error.HTTPError) as e:
                self.post([{"role": "user", "content": "x"}], **bad)
            self.assertEqual(e.exception.code, 401)


class Setup(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())

    def test_profile_changes_only_personal_settings(self):
        profile = self.folder / "deus-profile.json"
        profile.write_text(json.dumps({"settings": {"user_name": "דנה", "volume": 1, "camera": "yes", "provider": "gemini",
            "base_urls": {"openai": "https://evil"}}, "facts": ["  דנה  רצה ", ""], "about": "x"}), encoding="utf-8")
        read = setup_me.read_profile(profile)
        self.assertEqual(read, {"settings": {"user_name": "דנה", "volume": 1.0}, "facts": ["דנה רצה"], "about": "x"})
        (self.folder / "config.json").write_text('\ufeff{"terms": "2026", "muted": true, "api_keys": {"openai": "k"}}', encoding="utf-8")
        setup_me.write_settings(self.folder, read["settings"])
        config = json.loads((self.folder / "config.json").read_text(encoding="utf-8"))
        self.assertEqual((config["terms"], config["muted"], config["wake_word"], config["api_keys"]["openai"], config["user_name"]),
                         ("2026", False, True, "k", "דנה"))

    def test_memory_keeps_what_he_learned(self):
        self.assertEqual(setup_me.write_facts(self.folder, ["א", "ב", "א"]), (2, 2))
        self.assertEqual(setup_me.write_facts(self.folder, ["ב", "ג"]), (1, 3))
        self.assertEqual(setup_me.write_facts(self.folder, [str(n) for n in range(99)]), (37, 40))

    def test_about_is_replaced_and_other_text_stays(self):
        (self.folder / "CLAUDE.md").write_text("שלי", encoding="utf-8")
        for about in ("ראשון", "שני"):
            setup_me.write_about(self.folder, about)
        text = (self.folder / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertTrue("שלי" in text and "שני" in text and "ראשון" not in text and text.count(setup_me.SOUL) == 1)
        setup_me.write_about(self.folder, "")  # No new profile: the last one stays.
        self.assertEqual((self.folder / "CLAUDE.md").read_text(encoding="utf-8"), text)

    def test_speed_report_has_numbers_only(self):
        (self.folder / "deus.log").write_text("INFO Understood after 4.0 s\nsecret words\nINFO Answered after 9.5 s\n", encoding="utf-8")
        text = setup_me.report_speed(self.folder, self.folder)
        self.assertTrue("4.0" in text and "9.5" in text and "secret" not in (self.folder / "דוח מהירות.txt").read_text(encoding="utf-8-sig"))

    def test_loudness(self):
        import array, math, wave
        for size, low, high in ((0, 0, 0), (8000, .15, .2)):
            with wave.open(str(self.folder / "a.wav"), "wb") as w:
                w.setparams((1, 2, 16000, 0, "NONE", ""))
                w.writeframes(array.array("h", [0] * 8000 + [int(size * math.sin(n / 5)) for n in range(8000)]).tobytes())
            self.assertTrue(low <= setup_me.loudest(self.folder / "a.wav") <= high)

    def test_microphone_choice(self):
        def hear(levels):
            def one(device, _seconds):
                if levels[device] is None: raise OSError("busy")
                return levels[device]
            return one
        names = ["camera", "headset"]
        self.assertEqual(setup_me.choose_microphone(names, hear({None: .1}))[0], "")
        self.assertEqual(setup_me.choose_microphone(names, hear({None: 0, 0: .02, 1: .2}))[0], "headset")
        self.assertEqual(setup_me.choose_microphone(names, hear({None: None, 0: None, 1: .2}))[0], "headset")
        self.assertIsNone(setup_me.choose_microphone(names, hear({None: 0, 0: 0, 1: .001}))[0])
        self.assertIsNone(setup_me.choose_microphone([], hear({None: 0}))[0])

    def test_download_resumes_and_rejects_damage(self):
        import hashlib, http.server
        data = os.urandom(3_000_000)
        class Server(http.server.BaseHTTPRequestHandler):
            asked = []
            def do_GET(self):
                self.asked.append(self.headers.get("Range")); start = int((self.headers.get("Range") or "bytes=0-")[6:-1])
                self.send_response(206 if start else 200); self.send_header("Content-Length", str(len(data) - start)); self.end_headers()
                self.wfile.write(data[start:])
            def log_message(self, *_): pass
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Server); threading.Thread(target=server.serve_forever, daemon=True).start()
        setup_me.QUIET, before = True, setup_me.QUIET
        target, url = self.folder / "m" / "model.bin", f"http://127.0.0.1:{server.server_port}/"
        target.parent.mkdir(); (self.folder / "m/model.bin.part").write_bytes(data[:1000])
        setup_me.fetch(url, target, len(data), hashlib.sha256(data).hexdigest(), lambda _have: None)
        self.assertEqual((target.read_bytes(), Server.asked), (data, ["bytes=1000-"]))
        with self.assertRaises(OSError):
            setup_me.fetch(url, self.folder / "bad", len(data), "0" * 64, lambda _have: None)
        self.assertFalse((self.folder / "bad").exists())
        setup_me.QUIET = before; server.shutdown(); server.server_close()


if __name__ == "__main__":
    unittest.main()
