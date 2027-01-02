import json, os, sys, tempfile, threading, time, unittest, urllib.error, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
if os.name == "nt":  # The usual place is inside AppData, which Deus rightly refuses to touch.
    tempfile.tempdir = str(Path.home() / "deus_tests"); os.makedirs(tempfile.tempdir, exist_ok=True)
TEMP = Path(tempfile.mkdtemp()).resolve()
os.environ["DEUS_CORE_HOME"] = str(TEMP / "corehome")
sys.path.insert(0, str(HERE.parent / "core"))
import core, hands, policy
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
        self.core.stop_all(); self.core.news = []; self.past = []

    def post(self, messages, **headers):
        r = urllib.request.Request("http://127.0.0.1:8798/v1/chat/completions", json.dumps({"messages": messages, "tools": TOOLS}).encode(),
                                   {"Authorization": "Bearer " + self.core.token} | headers)
        return json.loads(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=60).read())["choices"][0]["message"]

    def say(self, text):
        messages = [{"role": "system", "content": "S"}, *self.past, {"role": "user", "content": text}]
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

    def test_strangers_are_refused(self):
        for bad in ({"Authorization": "Bearer x"}, {"Host": "evil.com:8798"}, {"Origin": "https://evil.com"}):
            with self.assertRaises(urllib.error.HTTPError) as e:
                self.post([{"role": "user", "content": "x"}], **bad)
            self.assertEqual(e.exception.code, 401)


if __name__ == "__main__":
    unittest.main()
