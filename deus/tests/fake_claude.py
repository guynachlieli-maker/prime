"""Stands in for Claude Code where nobody is signed in: same streams, same gate, same tools."""
import json, os, pathlib, sys, urllib.request
sys.stdin.reconfigure(encoding="utf-8"); sys.stdout.reconfigure(encoding="utf-8")
arg = lambda name: json.load(open(sys.argv[sys.argv.index(name) + 1], encoding="utf-8"))
if "--mcp-config" not in sys.argv:  # The small judge.
    for line in sys.stdin:
        print(json.dumps({"type": "result", "result": "לא" if "אמא" in json.loads(line)["message"]["content"].split("המשפט:")[-1] else "כן"}), flush=True)
    sys.exit()
mcp = arg("--mcp-config")["mcpServers"]["deus"]; gate = arg("--settings")["hooks"]["PreToolUse"][0]["hooks"][0]

def post(url, body, headers):
    r = urllib.request.Request(url, json.dumps(body).encode(), headers | {"Content-Type": "application/json"})
    return json.loads(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=60).read())

def use(tool, given):
    d = post(gate["url"], {"tool_name": tool, "tool_input": given}, gate["headers"])["hookSpecificOutput"]
    if d["permissionDecision"] != "allow":
        return d["permissionDecisionReason"]
    if not tool.startswith("mcp__deus__"):
        return "ran " + tool
    return post(mcp["url"], {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool[11:], "arguments": given}},
                mcp["headers"])["result"]["content"][0]["text"]

if "--session-id" in sys.argv or "--resume" in sys.argv:  # Saved, as Claude Code does.
    talk = sys.argv[sys.argv.index("--session-id" if "--session-id" in sys.argv else "--resume") + 1]
    place = pathlib.Path(os.environ["CLAUDE_CONFIG_DIR"], "projects", "x"); place.mkdir(parents=True, exist_ok=True)
    with open(place / (talk + ".jsonl"), "a") as file: file.write(" ".join(a for a in sys.argv if a in ("--session-id", "--resume")) + "\n")

for line in sys.stdin:
    message = json.loads(line)
    if message["type"] == "control_request":
        continue
    content = message["message"]["content"]
    if isinstance(content, str):
        print(json.dumps({"type": "result", "result": "", "is_error": False}), flush=True); continue
    words = content[-1]["text"]; text = "\n".join(part.get("text", "") for part in content)
    if "[המשתמש אישר" in text:
        answer = use("PowerShell", {"command": "Remove-Item x"})
    elif words.startswith("USE "):
        _, tool, given = words.split(" ", 2)
        answer = use(tool, json.loads(given))
    elif words == "SLOW":
        import time; time.sleep(8); answer = "slow done"
    else:
        answer = "ECHO " + text
    if os.environ.get("SIM") and not words.startswith(("USE ", "SLOW")):
        if "סיפור" in words: answer = "היה היה ים גדול וכחול. " * 6
        elif answer.startswith("ECHO"): answer = "שמעתי אותך אומר: " + words
        for piece in answer.split(" "):
            print(json.dumps({"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": piece + " "}}}), flush=True)
    print(json.dumps({"type": "result", "result": answer, "is_error": False}), flush=True)
