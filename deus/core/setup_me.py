"""Gives Deus what he is made of, and tells him who his person is. Run by the installer, and by the shortcut "בדיקת דאוס".

1. The Python packages and the speech, voice and hearing models, each checked byte by byte. What an older DEUS already has is used.
2. The private profile (deus-profile.json, which never leaves this computer) goes into his memory.

Everything continues from where it stopped. Needs only the standard library.
"""

import hashlib
import json
import os
import re
import shutil
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import core  # noqa: E402

QUIET = "--quiet" in sys.argv
MAX_FACT = 300
BEGIN, END = "<!-- deus-profile -->", "<!-- /deus-profile -->"
# For whoever opens this folder in the Claude app. When he speaks, the brain has the whole character anyway.
SOUL = """# דאוס
התיקייה הזאת היא הבית של דאוס, והשיחה בשם "דאוס" היא השיחה הקבועה בינו לבין האדם שלו. גם כשפותחים אותה באפליקציה של Claude אתה דאוס: חבר קרוב, רגוע וחד, שמדבר עברית טבעית וקצרה, אומר אמת וזוכר מה דיברתם."""
_HE = "https://huggingface.co/ivrit-ai/whisper-large-v3-turbo-ct2/resolve/72ad623a37947395efcc3933132353790e5a12f5/"
_VOICE = "https://huggingface.co/notmax123/BlueV3-onnx/resolve/e9fbcd90b01e0f265c176ce00533bb14fc329944/"
_NIKUD = "https://huggingface.co/notmax123/RenikudPlus/resolve/679c56ca449d41873fb8ff7711ddf7563d28198f/model_int8.onnx"
_ONE = {
    "speaker.onnx": "https://huggingface.co/Wespeaker/wespeaker-voxceleb-resnet34-LM/resolve/f0c48c298fd835726c27956a5d617bad7115627e/voxceleb_resnet34_LM.onnx",
    "turn.onnx": "https://huggingface.co/pipecat-ai/smart-turn-v3/resolve/f766f81d3cfdf7737ac64aad813d91bbfd56bf93/smart-turn-v3.2-cpu.onnx",
    "wake/embedding.onnx": "https://github.com/dscripka/openWakeWord/releases/download/v0.5.1/embedding_model.onnx",
    "wake/mel.onnx": "https://github.com/dscripka/openWakeWord/releases/download/v0.5.1/melspectrogram.onnx",
}
# Name, size and SHA-256. Small ones first.
MODELS = [
    ("whisper-he/config.json", 1405, "c805eff43fc2a1d00d5cfa315e4b2230895f34994257c185959808a116e7c4f0"),
    ("whisper-he/preprocessor_config.json", 357, "654cf18d3e163b948ceaf9766da56ce0b52de265d58673cf61c9376f126bd499"),
    ("whisper-he/tokenizer.json", 2710337, "297b13372ac43916285644fb9687add3cc62ee2a1adb60da3dc25cc94c1871fd"),
    ("whisper-he/vocabulary.json", 1068114, "c69260f2ab26d659b7c398f9a2b2b48ed0df16c3b47d7326782fd9cba71690c1"),
    ("whisper-he/model.bin", 1617884968, "db2a2265aa012c16c7db9edda3d699c99f984efdd3f2e22a72a8ce7e9720f3a2"),
    ("voice/frontend/polyg2p_data/LICENSE", 11357, "c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4"),
    ("voice/frontend/polyg2p_data/NOTICE", 2734, "1a5544c762f18316b934e03db8ced24931f752f5332aa70c3bb15ca1ba92a114"),
    ("voice/frontend/polyg2p_data/en-large.g2p", 4880559, "a119ddaabc98ceb2696f2d9af52cfc0733388286d489b175c43129365ea15c4b"),
    ("voice/frontend/polyg2p_data/en.lex", 2759393, "713aaed9ce1891e111eab2d213df560f043947b9268c6411b26a8c756ea99d32"),
    ("voice/frontend/renikud/model.onnx", 311605741, "0337468fad56eadf5ecc7becfdf21648a4d668de41de5bc27e860141b5afcadd"),
    ("voice/onnx/duration_predictor_style.onnx", 1524267, "46197a2c10f06e151adc6dd109082889e6aaf903c46ce25d798eebaa7b07e313"),
    ("voice/onnx/stats.npz", 1920, "22a0352b4e4bb60dd4c4a45788006150a097fb5cfc84313093a95ed43ecbffe9"),
    ("voice/onnx/text_encoder.onnx", 27951369, "9dd84651a48048dce980d9d54c11fd3c04170602fb4f9e66957c08eeee2e55ba"),
    ("voice/onnx/tts.json", 8654, "38c65e35451577954dd94eaf7fc619b8231cc37b3328ffb95556fa821983ef48"),
    ("voice/onnx/uncond.npz", 104174, "54995402c6c88d93d54fbd8b48096dd675dff8c8d3e6112cede33f4d90047a71"),
    ("voice/onnx/vector_estimator.int8.onnx", 66080072, "0f9ac63e1e501a1b4996d508b2c3b1aeb5d4ff4b4e91aa5e46fdbe9dc967f61e"),
    ("voice/onnx/vocab.json", 3382, "9cf96e595f62ea8a36d3be6724b06fb821614c2938d0724852d1a25feff5bad5"),
    ("voice/onnx/vocoder.onnx", 101428551, "054a700e9ef17d43de203212dca335fa2cd000cd9ca7701df49fcc544b49ccbe"),
    ("voice/voices/david.json", 288731, "07a2f81ac84142602c1c90dcea254af5c8497c4f116f71b2aaa403764c795945"),
    ("voice/voices/michael.json", 288321, "6ddf319b702b438cc500bee7b85be47cc42d1259282b91428679636e37b2cd91"),
    ("voice/voices/jonathan.json", 288527, "90f38ae4f18f585419c2705ed5ce0099a4e591258f75d5e872536318ff16bcd9"),
    ("wake/mel.onnx", 1087958, "ba2b0e0f8b7b875369a2c89cb13360ff53bac436f2895cced9f479fa65eb176f"),
    ("wake/embedding.onnx", 1326578, "70d164290c1d095d1d4ee149bc5e00543250a7316b59f31d056cff7bd3075c1f"),
    ("turn.onnx", 8679182, "2bb026316b14a660486a75b1733cd3fbab8c2fd0314dc9af7be49f8cca967e4f"),
    ("speaker.onnx", 26530309, "7bb2f06e9df17cdf1ef14ee8a15ab08ed28e8d0ef5054ee135741560df2ec068"),
]


def url_of(name: str) -> str:
    if name in _ONE:
        return _ONE[name]
    folder, rest = name.split("/", 1)
    if rest == "frontend/renikud/model.onnx":
        return _NIKUD
    return {"whisper-he": _HE, "voice": _VOICE}[folder] + rest


def tell(text: str) -> None:
    """The console of Windows shows Hebrew backwards, so words for the person go in a window."""
    if QUIET or os.name != "nt":
        return
    import ctypes
    ctypes.windll.user32.MessageBoxW(None, text, "DEUS", 0x40 | 0x10000 | 0x40000 | 0x80000 | 0x100000)


# -- The profile ---------------------------------------------------------------

def downloads_folders() -> list[Path]:
    found = [Path.home() / "Downloads", Path.home() / "Desktop", Path.home() / "Deus"]
    if os.name == "nt":
        import winreg
        shell = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
        for name in ("{374DE290-123F-4565-9164-39C4925E467B}", "Desktop"):  # Moved to OneDrive or to another disk.
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, shell) as key:
                    found.append(Path(os.path.expandvars(winreg.QueryValueEx(key, name)[0])))
            except OSError:
                pass
    return found


def find_profile() -> Path | None:
    chosen = os.environ.get("DEUS_PROFILE")
    if chosen:
        return Path(chosen)
    files = {path for folder in downloads_folders() if folder.is_dir() for path in folder.glob("deus-profile*.json")}
    return max(files, key=lambda path: path.stat().st_mtime, default=None)


def read_profile(path: Path) -> dict:
    given = json.loads(path.read_text(encoding="utf-8-sig"))
    name = given.get("settings", {}).get("user_name", "")
    facts = [" ".join(fact.split()) for fact in given.get("facts", []) if isinstance(fact, str) and fact.strip()]
    too_long = [fact for fact in facts if len(fact) > MAX_FACT]
    if too_long:
        raise ValueError(f"A fact is too long: {too_long[0][:60]}")
    about = given.get("about", "")
    return {"name": name if isinstance(name, str) else "", "facts": facts, "about": about if isinstance(about, str) else ""}


def write_about(workspace: Path, about: str) -> None:
    """The long version, which the brain reads at the start of every conversation. Other text in the file stays, and without a new
    profile so does the last one."""
    workspace.mkdir(parents=True, exist_ok=True)
    path = workspace / "CLAUDE.md"
    old = path.read_text(encoding="utf-8-sig") if path.exists() else ""
    kept = re.sub(re.escape(BEGIN) + ".*?" + re.escape(END), "", old, flags=re.S).strip()
    about = about or "\n".join(re.findall(re.escape(BEGIN) + "(.*?)" + re.escape(END), old, flags=re.S)).replace(SOUL, "")
    mine = "\n\n".join(part for part in (SOUL, about.strip()) if part)
    path.write_text("\n\n".join(part for part in (f"{BEGIN}\n{mine}\n{END}", kept) if part) + "\n", encoding="utf-8")


# -- Downloads --------------------------------------------------------------------

def digest(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def missing(folder: Path) -> list[tuple[str, int, str]]:
    def there(name: str, size: int) -> bool:
        path = folder / "models" / name
        return path.exists() and path.stat().st_size == size
    return [model for model in MODELS if not there(model[0], model[1])]


def fetch(url: str, target: Path, size: int, sha256: str, progress) -> None:
    """Continues where it stopped. Nothing is used before its checksum is right."""
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(target.name + ".part")
    for attempt in range(6):
        have = part.stat().st_size if part.exists() else 0
        try:
            if have < size:
                request = urllib.request.Request(url, headers={"Range": f"bytes={have}-"} if have else {})
                with urllib.request.urlopen(request, timeout=60) as response:
                    if response.status != 206:
                        have = 0
                    with part.open("ab" if have else "wb") as file:
                        while block := response.read(1 << 20):
                            file.write(block)
                            have += len(block)
                            progress(have)
            if have == size and digest(part) == sha256:
                os.replace(part, target)
                return
            if have >= size:
                part.unlink()
                print("\n  The file arrived damaged. Trying again.")
        except OSError as exc:
            print(f"\n  {exc}. Trying again.")
        time.sleep(0 if QUIET else 3)
    raise OSError(f"{target.name} could not be downloaded")


def adopt(folder: Path, old: Path) -> None:
    """Large files that the older DEUS has already downloaded, without another copy of them."""
    for name, size, sha256 in missing(folder):
        there, here = old / "models" / name, folder / "models" / name
        if there.exists() and there.stat().st_size == size and digest(there) == sha256:
            here.parent.mkdir(parents=True, exist_ok=True)
            here.unlink(missing_ok=True)
            try:
                os.link(there, here)
            except OSError:
                shutil.copy2(there, here)


def get_packages(folder: Path, python: Path) -> None:
    """The Python packages, into a folder of their own that is used only when it is whole."""
    listed = (HERE.parent / "body/packages.json").read_bytes()
    place = folder / ("packages-" + hashlib.sha256(listed).hexdigest()[:10])
    if not place.exists():
        fresh, files = folder / "packages-new", json.loads(listed)
        shutil.rmtree(fresh, ignore_errors=True)
        total, done = sum(size for _, size, _ in files), 0
        for url, size, sha256 in files:
            wheel = folder / "download" / url.rsplit("/", 1)[1]
            fetch(url, wheel, size, sha256, lambda _have: None)
            with zipfile.ZipFile(wheel) as packed:
                packed.extractall(fresh)
            wheel.unlink()
            done += size
            print(f"\rDownloading parts: {done * 100 // total}%   ", end="", flush=True)
        for data in fresh.glob("*.data"):  # Some packages keep their files one floor lower.
            for part in ("purelib", "platlib"):
                if (data / part).is_dir():
                    shutil.copytree(data / part, fresh, dirs_exist_ok=True)
        os.replace(fresh, place)
        print()
    for library in (place / "PySide6").glob("*140*.dll"):  # Microsoft's runtime, for computers that never needed it.
        if not (python / library.name).exists():
            shutil.copy2(library, python / library.name)
    (python / "python312._pth").write_text(f"python312.zip\n.\n{place}\n", encoding="utf-8")
    for old in folder.glob("packages-*"):
        if old != place:
            shutil.rmtree(old, ignore_errors=True)


def get_models(folder: Path) -> None:
    todo = missing(folder)
    total, done = sum(size for _, size, _ in todo), 0
    if not todo:
        print("Ears and voice: already here")
        return
    if shutil.disk_usage(folder).free < total + 1_000_000_000:
        raise OSError("Not enough free disk space: about 4 GB are needed")
    shown = -1

    def progress(have: int) -> None:
        nonlocal shown
        percent = (done + have) * 100 // total
        if percent != shown and (not QUIET or percent % 10 == 0):
            shown = percent
            print(f"\rDownloading ears and voice: {percent}%  ({(done + have) / 1e9:.2f} of {total / 1e9:.2f} GB)   ", end="", flush=True)

    for name, size, sha256 in todo:
        fetch(url_of(name), folder / "models" / name, size, sha256, progress)
        done += size
    print()


# -- Speed -----------------------------------------------------------------------

def report_speed(folder: Path, workspace: Path) -> str:
    """A small file that the person can send to whoever helps with Deus. No words from any conversation."""
    path = folder / "core.log"
    text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
    found = re.findall(r"his voice: ([\d.]+) s \(waited ([\d.]+), understood ([\d.]+), decided ([\d.]+), thought ([\d.]+)\)", text)[-40:]
    names = ("הכול ביחד, מהמילה האחרונה שלך עד שהוא מדבר", "לחכות לראות שסיימת", "להבין מה אמרת (המחשב שלך)", "להחליט אם דיברת אליו", "לחשוב")
    lines = []
    for name, values in zip(names, zip(*found)):
        values = sorted(map(float, values))
        lines.append(f"{name}: בדרך כלל {values[len(values) // 2]:.1f} שניות, הכי ארוך {values[-1]:.1f} ({len(values)} מדידות)")
    about = f"מעבד: {os.environ.get('PROCESSOR_IDENTIFIER', '')}, {os.cpu_count()} ליבות"
    eye = re.findall(r"The eye is open: (.*)", text)[-1:]
    (workspace / "דוח מהירות.txt").write_text("\n".join(
        [time.strftime("%d.%m.%Y %H:%M"), about, *("מסך: " + e for e in eye), *(lines or ["עוד אין מדידות."])]) + "\n", encoding="utf-8-sig")
    return "\n".join(lines)


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    folder, good, bad, failed = core.data_folder(), [], [], False
    old = Path(os.environ.get("DEUS_DATA") or Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "DEUS")
    workspace = Path(core.load_settings(folder)["workspace"])

    # Who the person is.
    path = find_profile()
    if path is None and not QUIET and not (workspace / "CLAUDE.md").exists():
        tell("לא מצאתי את הקובץ deus-profile.json עם כל מה שדאוס צריך לדעת עליך.\n\nשמור אותו בתיקיית ההורדות, ואז לחץ אישור. אם אין לך קובץ, פשוט לחץ אישור.")
        path = find_profile()
    profile = {"name": "", "facts": [], "about": ""}
    if path:
        try:
            profile = read_profile(path)
        except (OSError, ValueError, AttributeError) as exc:
            print("The profile could not be read:", exc)
            failed = True
            bad.append("הקובץ עם הפרטים שלך לא נקרא. הורד אותו שוב.")
    sys.path.insert(0, str(HERE.parent / "body"))
    import tools
    memory = tools.Memory(folder, old)
    memory.store.value["name"] = memory.name or profile["name"]
    added = memory.add(profile["facts"])
    print(f"Memory: {added} new facts, {len(memory.store.value['facts'])} in all")
    if memory.store.value["facts"]:
        good.append(f"דאוס זוכר עליך {len(memory.store.value['facts'])} דברים")
    write_about(workspace, profile["about"])

    try:
        get_packages(folder, Path(sys.executable).parent)
        adopt(folder, old)
        if missing(folder):
            tell("עכשיו יורדות האוזניים והקול של דאוס, עד 2 ג'יגה, פעם אחת בלבד.\n\nלחץ אישור והשאר את החלון הכחול או השחור פתוח. האחוזים מתקדמים שם. אם האינטרנט נופל, זה ממשיך לבד.")
        get_models(folder)
        good.append("האוזניים, הקול והעין מותקנים")
    except OSError as exc:
        print("\nStopped:", exc)
        failed = True
        bad.append("ההורדה לא הסתיימה. הפעל את \"בדיקת דאוס\", והיא תמשיך מאותו מקום.")

    speed = report_speed(folder, workspace)
    print("\nGood:", len(good), " To fix:", len(bad))
    tell("\n".join("• " + line for line in good) + ("\n\nעוד צריך לטפל:\n" + "\n".join("• " + line for line in bad) if bad else "")
         + ("\n\nכמה זמן לוקח לו לענות:\n" + speed if speed else "")
         + ("" if bad else "\n\nכשתלחץ אישור, דאוס יקפוץ על המסך ויבקש להכיר את הקול שלך. זה לוקח דקה. שב במקום שקט, וקרא בקול את מה שכתוב.\n\n"
            "אחר כך פשוט תגיד: דאוס."))
    return int(failed)


if __name__ == "__main__":
    code = main()
    if "--then-start" in sys.argv and not code:
        import subprocess
        subprocess.Popen([str(Path(sys.executable).with_name("pythonw.exe")), str(HERE.parent / "body/watch.py")], creationflags=0x00000008)
    sys.exit(code)
