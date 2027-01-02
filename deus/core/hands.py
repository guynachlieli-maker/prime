"""Hands for files: find, move, recycle and undo. Nothing is overwritten and nothing is lost."""

import json
import os
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

from policy import MAX_TRASH, _SECRET, _SENSITIVE

HOME = Path.home()
QUIET = {"creationflags": 0x08000000} if os.name == "nt" else {}
_SKIP = {"appdata", "node_modules", ".git", ".cache", "$recycle.bin", "venv"}


class Hands:
    def __init__(self, folder: Path, home: Path = HOME):
        self.folder, self.home = folder, home
        self.log_path = folder / "actions.jsonl"
        self.undo_path = folder / "undo.json"

    # -- The open record: Deus never says "I have no such record" -------------

    def log(self, tool: str, given: object, verdict: str) -> None:
        line = {"at": time.strftime("%Y-%m-%d %H:%M:%S"), "tool": tool.removeprefix("mcp__deus__"),
                "verdict": verdict, "details": json.dumps(given, ensure_ascii=False)[:400]}
        if self.log_path.exists() and self.log_path.stat().st_size > 2_000_000:
            os.replace(self.log_path, self.log_path.with_suffix(".old.jsonl"))
        with self.log_path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(line, ensure_ascii=False) + "\n")

    def what_i_did(self, count: int = 20) -> dict:
        if not self.log_path.exists():
            return {"actions": []}
        lines = self.log_path.read_text(encoding="utf-8").splitlines()
        return {"actions": [json.loads(line) for line in lines[-min(100, max(1, int(count))):]]}

    # -- Files ---------------------------------------------------------------

    def _check(self, path: str) -> Path:
        full = Path(os.path.expandvars(path)).expanduser()
        full = (full if full.is_absolute() else self.home / full).resolve()
        home = self.home.resolve()
        if full == home or not full.is_relative_to(home) or full.parent == home and full.name.casefold() in (
                "desktop", "documents", "downloads", "pictures", "music", "videos", "onedrive", "appdata"):
            raise ValueError(f"outside the user's own files: {path}")
        if _SECRET.search(str(full)) or _SENSITIVE.search(str(full)):
            raise ValueError(f"a protected place: {path}")
        return full

    def find_files(self, words: str = "", folder: str = "", newer_than_days: int = 0, larger_than_mb: int = 0) -> dict:
        root = Path(folder).expanduser() if folder else self.home
        root = (root if root.is_absolute() else self.home / root).resolve()
        if not root.is_relative_to(self.home.resolve()):
            return {"error": "outside the user's own files"}
        wanted, found, began = words.casefold().split(), [], time.monotonic()
        oldest = time.time() - newer_than_days * 86400 if newer_than_days else 0
        for place, folders, files in os.walk(root):
            folders[:] = [f for f in folders if f.casefold() not in _SKIP and not f.startswith(".")]
            for name in files:
                if wanted and not all(w in name.casefold() for w in wanted):
                    continue
                path = os.path.join(place, name)
                try:
                    info = os.stat(path)
                except OSError:
                    continue
                if info.st_mtime >= oldest and info.st_size >= larger_than_mb * 1_000_000 and not _SECRET.search(path):
                    found.append((info.st_mtime, info.st_size, path))
            if time.monotonic() - began > 20:
                break
        found.sort(reverse=True)
        return {"total": len(found), "files": [
            {"path": p, "mb": round(size / 1e6, 2), "changed": time.strftime("%Y-%m-%d %H:%M", time.localtime(t))}
            for t, size, p in found[:200]]}

    def move_files(self, moves: list) -> dict:
        """All the moves are checked before the first one happens."""
        plan, targets = [], set()
        for move in moves:
            source, target = self._check(move["from"]), self._check(move["to"])
            if not source.exists():
                raise ValueError(f"not found: {source}")
            if target.is_dir():
                target = target / source.name
            if target.exists() or target in targets:
                raise ValueError(f"already exists, and nothing was moved: {target}")
            targets.add(target)
            plan.append((source, target))
        done = []
        try:
            for source, target in plan:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(source, target)
                done.append([str(source), str(target)])
        finally:
            if done:
                self._remember({"moves": done})
        return {"moved": len(done), "undo": "undo_last returns everything to its place"}

    def backup(self, path: str) -> None:
        """Keep the old version of a file that is about to change."""
        source = Path(path)
        if source.is_file() and source.stat().st_size < 50_000_000:
            folder = self.folder / "backups"
            folder.mkdir(exist_ok=True)
            copy = folder / f"{uuid.uuid4().hex[:12]}-{source.name[-80:]}"
            shutil.copy2(source, copy)
            self._remember({"restore": [str(copy), str(source)]})
            for old in folder.iterdir():
                if old.stat().st_ctime < time.time() - 30 * 86400:
                    old.unlink(missing_ok=True)

    def trash_files(self, paths: list) -> dict:
        checked = [self._check(p) for p in paths]
        missing = [str(p) for p in checked if not p.exists()]
        if missing:
            raise ValueError(f"not found, and nothing was moved: {missing[:5]}")
        recycle([str(p) for p in checked])
        return {"recycled": len(checked), "note": "they wait in the Recycle Bin and can be restored from there"}

    def _remember(self, step: dict) -> None:
        steps = json.loads(self.undo_path.read_text(encoding="utf-8")) if self.undo_path.exists() else []
        self.undo_path.write_text(json.dumps((steps + [step])[-50:], ensure_ascii=False), encoding="utf-8")

    def undo_last(self) -> dict:
        steps = json.loads(self.undo_path.read_text(encoding="utf-8")) if self.undo_path.exists() else []
        if not steps:
            return {"error": "there is nothing to undo"}
        step, skipped, count = steps.pop(), [], 0
        if "restore" in step:
            shutil.copy2(*step["restore"])
            count = 1
        for source, target in reversed(step.get("moves", [])):
            if Path(target).exists() and not Path(source).exists():
                Path(source).parent.mkdir(parents=True, exist_ok=True)
                shutil.move(target, source)
                count += 1
                parent = Path(target).parent
                if parent != self.home and not any(parent.iterdir()):
                    parent.rmdir()  # The folder that the move had made.
            else:
                skipped.append(target)
        self.undo_path.write_text(json.dumps(steps, ensure_ascii=False), encoding="utf-8")
        return {"returned": count, "skipped": skipped}


def recycle(paths: list[str]) -> None:
    if os.name != "nt":
        raise OSError("the Recycle Bin exists only on Windows")
    import ctypes
    from ctypes import wintypes

    class Operation(ctypes.Structure):
        _fields_ = [("hwnd", wintypes.HWND), ("func", wintypes.UINT), ("source", ctypes.c_void_p),
                    ("target", ctypes.c_void_p), ("flags", ctypes.c_ushort), ("aborted", wintypes.BOOL),
                    ("names", ctypes.c_void_p), ("title", wintypes.LPCWSTR)]

    names = ctypes.create_unicode_buffer("\0".join(paths) + "\0")
    # Delete, to the bin, silently. WANTNUKEWARNING refuses rather than deleting for good.
    job = Operation(None, 3, ctypes.cast(names, ctypes.c_void_p), None, 0x40 | 0x10 | 0x4 | 0x400 | 0x4000, False, None, None)
    code = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(job))
    if code or job.aborted:
        raise OSError(f"the Recycle Bin refused ({code})")


_TOAST = r"""
[void][Windows.UI.Notifications.ToastNotificationManager,Windows.UI.Notifications,ContentType=WindowsRuntime]
$x=[Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent(1)
$t=$x.GetElementsByTagName('text');[void]$t.Item(0).AppendChild($x.CreateTextNode('DEUS'));[void]$t.Item(1).AppendChild($x.CreateTextNode($env:DEUS_TOAST))
$id='{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($id).Show([Windows.UI.Notifications.ToastNotification]::new($x))
"""


def notify(text: str) -> None:
    if os.name == "nt":
        subprocess.Popen(["powershell.exe", "-NoProfile", "-Command", _TOAST],
                         env=os.environ | {"DEUS_TOAST": text[:200]}, **QUIET)
    else:
        print("notify:", text, file=sys.stderr)


_TEXT, _NUMBER = {"type": "string"}, {"type": "integer"}


def _schema(required: list, **properties) -> dict:
    return {"type": "object", "properties": properties, "required": required}


TOOLS = {
    "find_files": ("Find files in the user's folders by words in the name, folder, age or size. Newest first.", _schema(
        [], words=_TEXT, folder=_TEXT, newer_than_days=_NUMBER, larger_than_mb=_NUMBER)),
    "move_files": ("Move or rename files. Never overwrites, creates missing folders, and undo_last reverses it. Use this "
                   "rather than the shell.", _schema(["moves"], moves={"type": "array", "items": _schema(
                       ["from", "to"], **{"from": _TEXT, "to": _TEXT})})),
    "trash_files": (f"Move files to the Recycle Bin. More than {MAX_TRASH} at once waits for the user's yes. The only way to "
                    "delete.", _schema(["paths"], paths={"type": "array", "items": _TEXT})),
    "undo_last": ("Reverse the last file move, or restore the last file that was changed.", _schema([])),
    "what_i_did": ("The true record of every action, including refused ones. Use it whenever the user asks what you did. "
                   "Never deny something that is in it.", _schema([], count=_NUMBER)),
    "notify": ("Show a Windows notification.", _schema(["text"], text=_TEXT)),
}
