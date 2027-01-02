"""The moral code: what Deus may do alone, what waits for a yes, and what he never does.

Plain code decides here. The AI cannot talk its way past it, and neither can text it read
in a mail or on a web page. The shell rules work by allow-list: anything unknown waits for a yes.
They are a safety net against mistakes and injected instructions, not a sandbox.
"""

import os
import re
from pathlib import Path

ALLOW, ASK, DENY = "allow", "ask", "deny"
MAX_TRASH = 20

# Places that hold passwords, keys and sign-ins, and this program's own guard.
_SECRET = re.compile(
    r"[\\/]\.(?:ssh|aws|gnupg|azure|kube)(?:[\\/]|$)|\.credentials\.json|login data|key4\.db|logins\.json"
    r"|[\\/]network[\\/]cookies|cookies\.sqlite|microsoft[\\/](?:credentials|protect|vault)|id_(?:rsa|ed25519)"
    r"|deuscore|[\\/]deus[\\/]config\.json|\.kdbx|wallet\.dat", re.I)
# Places where a file changes how the computer, or Deus himself, behaves.
_SENSITIVE = re.compile(
    r"[\\/]\.claude(?:[\\/]|\.json|$)|[\\/]appdata[\\/]|[\\/]start menu[\\/]|profile\.ps1|[\\/]\.git[\\/]hooks"
    r"|[\\/]\.(?:bashrc|zshrc|profile|gitconfig|mcp\.json|env)\b|[\\/]claude\.md$", re.I)
_PROGRAM = re.compile(r"\.(?:exe|msi|bat|cmd|ps1|vbs|js|jse|wsf|scr|reg|lnk|hta|com|dll)$", re.I)

_NEVER = re.compile(
    r"\bformat(?:\.com)?\s+[a-z]:|\bdiskpart\b|\bclear-disk\b|\bformat-volume\b|\bvssadmin\b|\bbcdedit\b"
    r"|set-mppreference|add-mppreference|\bmimikatz\b|\bcmdkey\b|\bvaultcmd\b|get-credential"
    r"|-e(?:nc|ncodedcommand)?\s+[a-z0-9+/=]{20,}|rm\s+-rf\s+[/~]\s*$", re.I)
_SAFE_VERBS = {"get", "select", "where", "sort", "measure", "test", "group", "compare", "resolve", "join",
               "split", "foreach", "convertto", "convertfrom"}
_SAFE_COMMANDS = {
    "ls", "dir", "cat", "type", "echo", "pwd", "whoami", "hostname", "date", "head", "tail", "wc", "sort", "uniq",
    "cut", "grep", "findstr", "where", "which", "tree", "du", "df", "file", "stat", "basename", "dirname", "cd",
    "mkdir", "ipconfig", "ping", "systeminfo", "tasklist", "ver", "nslookup", "true", "?", "%", "in",
    "write-output", "write-host", "format-table", "format-list", "out-string", "set-location", "set-clipboard",
    "new-timespan", "if", "else", "foreach",
}

_READ = re.compile(r"^(?:get|list|search|read|find|fetch|query|view|show|describe|check|suggest|lookup|whoami|resolve|count|download)(?:[_\-]|$)")
_MAKE = re.compile(r"^(?:create|add|draft|label|copy|update_draft|star|save)(?:[_\-]|$)")
_HEAVY = re.compile(r"send|deliver|publish|post|share|invite|delete|trash|remove|pay|purchas|order|refund|transfer"
                    r"|permission|webhook|filter|forward|deploy|merge|execute|store|product", re.I)
_OUTSIDE = re.compile(r"mail|message|thread|inbox|drive|doc|calendar|event|slack|notion|comment|issue|web|page|url|browser", re.I)
_WORDS = {"send": "לשלוח", "reply": "לשלוח תשובה", "forward": "להעביר הלאה", "delete": "למחוק", "trash": "להעביר לאשפה",
          "share": "לשתף", "publish": "לפרסם", "create": "ליצור", "update": "לעדכן", "respond": "להשיב על"}


def _paths(given: dict) -> list[str]:
    return [str(given[key]) for key in ("file_path", "path", "notebook_path") if given.get(key)]


def _inside(path: str, folder: Path) -> bool:
    try:
        return Path(path).expanduser().resolve().is_relative_to(folder.resolve())
    except (OSError, ValueError):
        return False


def leaky(url: str) -> bool:
    """Whether an address is long enough to carry somebody's private text out."""
    rest = re.sub(r"^https?://[^/?#]*", "", url)
    return len(rest) > 160 or len(rest.partition("?")[2]) > 80


def shell(command: str) -> str:
    if _NEVER.search(command) or _SECRET.search(command):
        return DENY
    if re.search(r"[`<>]|\$\(|::|&(?!&)|\.\w+\(|\\\n", command.replace("2>$null", "").replace("2>/dev/null", "")):
        return ASK
    plain = re.sub(r"'[^']*'|\"[^\"]*\"", "Q", command)
    for part in re.split(r"[;|\n(){}=]|&&", plain):
        words = part.split()
        if not words or re.match(r"^(?:\$|-|\d|Q|@|,|\.\w|\])", words[0]):
            continue
        first = words[0].casefold()
        verb, dash, _ = first.partition("-")
        if first.removesuffix(".exe") not in _SAFE_COMMANDS and not (dash and verb in _SAFE_VERBS):
            return ASK
        if first in ("find", "sort", "date") and any(w in ("-delete", "-exec", "-o", "-s", "--set") for w in words):
            return ASK
    return ALLOW


def _file_change(path: str, home: Path) -> str:
    if _SECRET.search(path):
        return DENY
    if _SENSITIVE.search(path) or _PROGRAM.search(path) or not _inside(path, home):
        return ASK
    return ALLOW


def _connector(name: str, given: dict) -> str:
    """Tools of connected services. Reading and preparing are free; what others see, or what is lost, is not."""
    action = re.sub(r"(?<=[a-z])(?=[A-Z])", "_", name.rsplit("__", 1)[-1]).casefold()
    if _READ.match(action) and not re.search(r"delete|send", action):
        return ALLOW
    others = any(given.get(key) for key in ("attendees", "invitees", "guests", "recipients", "add_attendees"))
    if _MAKE.match(action) and not _HEAVY.search(action) and not others:
        return ALLOW
    return ASK


def judge(tool: str, given: dict, home: Path, foreign: bool = False, body: frozenset = frozenset()) -> str:
    """foreign: words written by somebody else were read a moment ago. body: tools of the DEUS window."""
    own = tool.removeprefix("mcp__deus__") if tool.startswith("mcp__deus__") else ""
    if tool in ("Bash", "PowerShell"):
        return shell(str(given.get("command", "")))
    if tool in ("Read", "Glob", "Grep", "LS"):
        places = _paths(given) + [str(given.get("pattern", ""))] * (tool == "Glob")
        if any(_SECRET.search(p) for p in places):
            return DENY
        if tool == "Grep" and any(Path(p).expanduser() in (home, *home.parents) for p in _paths(given)):
            return DENY  # It would read every password store on the way.
        return ALLOW
    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        return max((_file_change(p, home) for p in _paths(given)), key=(ALLOW, ASK, DENY).index, default=ASK)
    if tool == "WebFetch":
        return ASK if foreign and leaky(str(given.get("url", ""))) else ALLOW
    if tool in ("WebSearch", "TodoWrite", "ToolSearch", "Skill", "Task", "Agent", "TaskCreate", "TaskUpdate",
                "TaskList", "TaskGet", "TaskOutput", "ListMcpResourcesTool", "ReadMcpResourceTool"):
        return ALLOW
    if re.match(r"(?:List|Search|Get|Read)[A-Z]", tool):
        return ALLOW  # Claude Code's own catalogues of connectors, skills and plugins.
    if own:
        if own == "trash_files":
            return ASK if len(given.get("paths") or []) > MAX_TRASH else ALLOW
        if own in body and foreign:
            if own in ("type_text", "press_keys", "remember", "save_routine"):
                return ASK
            if own == "open_website" and leaky(str(given.get("url", ""))):
                return ASK
        return ALLOW  # The rest check themselves, in hands.py or in the DEUS window.
    if tool.startswith("mcp__"):
        return _connector(tool, given)
    return ASK


def brings_outside(tool: str) -> bool:
    """Whether the result of a tool was written by somebody else."""
    return tool in ("WebFetch", "WebSearch", "mcp__deus__read_mail", "mcp__deus__read_message",
                    "mcp__deus__look_at_screen", "mcp__deus__read_calendar", "mcp__deus__read_window", "mcp__deus__clipboard") or (
        tool.startswith("mcp__") and not tool.startswith("mcp__deus__") and bool(_OUTSIDE.search(tool)))


def _short(text: object, size: int = 160) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= size else text[:size] + "..."


def question(tool: str, given: dict, reason: str = "") -> str:
    """What the user hears. Built here from the real arguments, never from the AI's description."""
    if reason:
        what = reason  # The body looked at the screen, and says what would really happen.
    elif tool in ("Bash", "PowerShell"):
        what = f"להריץ במחשב את הפקודה: {_short(given.get('command'))}"
    elif _paths(given):
        what = f"לשנות את הקובץ {os.path.basename(_paths(given)[0].replace(chr(92), '/'))} במקום רגיש: {_short(_paths(given)[0])}"
    elif tool.endswith("__trash_files"):
        what = f"להעביר {len(given.get('paths') or [])} קבצים לסל המיחזור"
    elif tool.endswith("__open_website") or tool == "WebFetch":
        what = f"לפתוח כתובת ארוכה, אחרי שקראתי תוכן של אחרים: {_short(given.get('url'))}"
    elif tool.endswith("__type_text"):
        what = f"להקליד: {_short(given.get('text'))}"
    else:
        pieces = tool.split("__")
        action = pieces[-1].casefold()
        verb = next((word for key, word in _WORDS.items() if key in action), "להפעיל את " + pieces[-1].replace("_", " "))
        service = pieces[1].removeprefix("claude_ai_").replace("_", " ") if len(pieces) > 2 else tool
        details = ", ".join(f"{key}: {_short(value, 90)}" for key, value in given.items() if value not in ("", None, [], {}))
        what = f"{verb} ב-{service}. {details}"
    return f"אני צריך את האישור שלך. {what}. לאשר?"
