"""Makes Deus hear, and tells him who his person is. Run by the installer, and by the shortcut "בדיקת דאוס".

1. The private profile (deus-profile.json, which never leaves this computer) goes into DEUS's settings and memory.
2. The microphone is tried for real, and the one that hears best is chosen.
3. The speech and voice files that DEUS needs are downloaded into its own folder, each checked byte by byte.

DEUS must be closed: it writes its settings back while it is open. Needs only the standard library.
"""

import array
import hashlib
import json
import math
import os
import re
import shutil
import sqlite3
import sys
import time
import urllib.request
import wave
from contextlib import closing
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import core  # noqa: E402

QUIET = "--quiet" in sys.argv
HEARD = 0.01  # Loudness of ordinary speech near a microphone is well above this, and room noise is below it.
MAX_FACTS, MAX_FACT = 40, 150  # DEUS's own limits.
BEGIN, END = "<!-- deus-profile -->", "<!-- /deus-profile -->"
# For whoever opens this folder in the Claude app. Behind the window, the brain has the whole character anyway.
SOUL = """# דאוס
התיקייה הזאת היא הבית של דאוס, והשיחה בשם "דאוס" היא השיחה הקבועה בינו לבין האדם שלו. גם כשפותחים אותה באפליקציה של Claude אתה דאוס: חבר קרוב, רגוע וחד, שמדבר עברית טבעית וקצרה, אומר אמת וזוכר מה דיברתם."""
# A profile may set only these. Never an address, a key or a provider.
PERSONAL = {"user_name": str, "mail_address": str, "speaker": str, "volume": float, "speech_rate": int, "camera": bool,
            "interrupt": bool, "always_on_top": bool}
# Without these DEUS is deaf, or forgets.
NEEDED = {"stt_provider": "local", "wake_word": True, "muted": False, "private": False, "local_only": False}

_HE = "https://huggingface.co/ivrit-ai/whisper-large-v3-turbo-ct2/resolve/72ad623a37947395efcc3933132353790e5a12f5/"
_WAKE = "https://huggingface.co/Systran/faster-whisper-tiny.en/resolve/0d3d19a32d3338f10357c0889762bd8d64bbdeba/"
_VOICE = "https://huggingface.co/notmax123/BlueV3-onnx/resolve/e9fbcd90b01e0f265c176ce00533bb14fc329944/"
_NIKUD = "https://huggingface.co/notmax123/RenikudPlus/resolve/679c56ca449d41873fb8ff7711ddf7563d28198f/model_int8.onnx"
# The same files, sizes and SHA-256 as the button in DEUS's settings (v1.12.1). Small ones first.
MODELS = [
    ("whisper-wake/config.json", 2317, "14b1b421a90349bc551b881461426b561a874049cb9e4c4864f2ca384f6a7cc5"),
    ("whisper-wake/tokenizer.json", 2128466, "929c5252409436dce1b38a75d1abbcb5e132d170d8e324e4e04ed915fa2d22df"),
    ("whisper-wake/vocabulary.txt", 422309, "ff77588746d3a2595d32ab5b69ffd7b95ce2441ac57533cb66fc3eb575a115cf"),
    ("whisper-wake/model.bin", 75537502, "1a5afae06a4db91c975c9a9d78be5cc110ee4ea022ad57d55492e4550e936b2a"),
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
    ("voice/voices/adam.json", 288306, "6b296fe8cb515aca19c5e6accdfc755fe9450867cdd2c4a223414b8e7a734d03"),
    ("voice/voices/david.json", 288731, "07a2f81ac84142602c1c90dcea254af5c8497c4f116f71b2aaa403764c795945"),
    ("voice/voices/michael.json", 288321, "6ddf319b702b438cc500bee7b85be47cc42d1259282b91428679636e37b2cd91"),
    ("voice/voices/noa.json", 287992, "34fea6e7746dc16399640604c8de87564bd759659ee91c536c1d30a3e9bab49d"),
]


def url_of(name: str) -> str:
    folder, rest = name.split("/", 1)
    if rest == "frontend/renikud/model.onnx":
        return _NIKUD
    return {"whisper-he": _HE, "whisper-wake": _WAKE, "voice": _VOICE}[folder] + rest


def deus_folder() -> Path:
    folder = Path(os.environ.get("DEUS_DATA") or Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "DEUS")
    folder.mkdir(parents=True, exist_ok=True)
    return folder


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
    settings = {}
    for name, kind in PERSONAL.items():
        value = given.get("settings", {}).get(name)
        if kind is float and type(value) is int:
            value = float(value)
        if type(value) is kind:
            settings[name] = value
    facts = [" ".join(fact.split()) for fact in given.get("facts", []) if isinstance(fact, str) and fact.strip()]
    too_long = [fact for fact in facts if len(fact) > MAX_FACT]
    if too_long:
        raise ValueError(f"A fact is too long: {too_long[0][:60]}")
    about = given.get("about", "")
    return {"settings": settings, "facts": facts, "about": about if isinstance(about, str) else ""}


def write_settings(folder: Path, personal: dict) -> None:
    path = folder / "config.json"
    config = json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}
    config.update(personal)
    config.update(NEEDED)
    fresh = path.with_suffix(".new")
    fresh.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(fresh, path)


def write_facts(folder: Path, facts: list[str]) -> tuple[int, int]:
    """Adds what is new and keeps what DEUS learned by itself. Returns how many were added and how many he knows."""
    path = folder / "history.db"
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS facts (id INTEGER PRIMARY KEY, content TEXT NOT NULL, created REAL NOT NULL)")
        known = [row[0] for row in db.execute("SELECT content FROM facts")]
        new = [fact for fact in dict.fromkeys(facts) if fact not in known][:max(0, MAX_FACTS - len(known))]
        db.executemany("INSERT INTO facts (content, created) VALUES (?, ?)", [(fact, time.time()) for fact in new])
        return len(new), len(known) + len(new)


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


# -- The microphone ------------------------------------------------------------

def loudest(path: Path) -> float:
    """The loudest tenth of a second, from 0 to 1."""
    with wave.open(str(path), "rb") as sound:
        rate = sound.getframerate()
        samples = array.array("h", sound.readframes(sound.getnframes()))
    step = max(1, rate // 10)
    blocks = [samples[i:i + step] for i in range(0, max(0, len(samples) - step + 1), step)]
    return max((math.sqrt(sum(s * s for s in block) / len(block)) / 32768 for block in blocks), default=0.0)


def microphones() -> list[str]:
    """Names as DEUS knows them: the same Windows list, cut at 31 letters."""
    if os.name != "nt":
        return []
    import ctypes
    from ctypes import wintypes

    class Caps(ctypes.Structure):
        _fields_ = [("mid", wintypes.WORD), ("pid", wintypes.WORD), ("version", wintypes.UINT),
                    ("name", wintypes.WCHAR * 32), ("formats", wintypes.DWORD), ("channels", wintypes.WORD),
                    ("reserved", wintypes.WORD)]

    names = []
    for index in range(ctypes.windll.winmm.waveInGetNumDevs()):
        caps = Caps()
        ctypes.windll.winmm.waveInGetDevCapsW(ctypes.c_size_t(index), ctypes.byref(caps), ctypes.sizeof(caps))
        names.append(caps.name.strip())
    return names


def listen(device: int | None, seconds: float) -> float:
    """Record for a moment, measure, and delete. None is the microphone Windows uses by default."""
    import ctypes
    target = core.data_folder() / "microphone-test.wav"

    def mci(command: str) -> None:
        code = ctypes.windll.winmm.mciSendStringW(command, None, 0, None)
        if code:
            reason = ctypes.create_unicode_buffer(256)
            ctypes.windll.winmm.mciGetErrorStringW(code, reason, 256)
            raise OSError(f"{command.split()[0]}: {reason.value}")

    mci("open new type waveaudio alias deusmic")
    try:
        mci("set deusmic time format ms bitspersample 16 channels 1 samplespersec 16000 bytespersec 32000 alignment 2")
        if device is not None:
            mci(f"set deusmic input {device}")
        mci("record deusmic")
        time.sleep(seconds)
        mci("stop deusmic")
        mci(f'save deusmic "{target}"')
        return loudest(target)
    finally:
        ctypes.windll.winmm.mciSendStringW("close deusmic", None, 0, None)
        target.unlink(missing_ok=True)


def choose_microphone(names: list[str], hear) -> tuple[str | None, list[str]]:
    """The name to save ("" is the Windows default, None is none that hears), and what was measured."""
    notes = []

    def level(device: int | None, seconds: float) -> float:
        label = "default" if device is None else names[device]
        try:
            value = hear(device, seconds)
        except OSError as exc:
            notes.append(f"{label}: {exc}")
            return 0.0
        notes.append(f"{label}: {value:.4f}")
        return value

    if level(None, 5) >= HEARD:
        return "", notes
    levels = [level(index, 3) for index in range(len(names))]
    best = max(range(len(names)), key=levels.__getitem__, default=None)
    return (names[best] if best is not None and levels[best] >= HEARD else None), notes


def check_microphone(folder: Path) -> bool:
    names = microphones()
    print("Microphones:", names or "none")
    if not names:
        tell("Windows לא מוצא שום מיקרופון במחשב.\n\nחבר מיקרופון או אוזניות עם מיקרופון, ואז הפעל את הקיצור \"בדיקת דאוס\" שבשולחן העבודה.")
        return False
    chosen = None
    for attempt in range(2):
        tell("בוא נבדוק שדאוס שומע אותך.\n\nלחץ אישור, ומיד דבר בקול רגיל, בלי להפסיק, עד שתופיע ההודעה הבאה. אפשר פשוט לספור עד עשרים.")
        print("Listening. Please keep talking...")
        chosen, notes = choose_microphone(names, listen)
        print("  " + "\n  ".join(notes))
        if chosen is not None or attempt:
            break
        if QUIET:
            break
        os.startfile("ms-settings:privacy-microphone")
        tell("לא שמעתי כלום. בדרך כלל הסיבה היא ש-Windows חוסם את המיקרופון.\n\nפתחתי לך את ההגדרה. הדלק שם את שלושת המתגים:\n"
             "1. גישה למיקרופון\n2. אפשר לאפליקציות לגשת למיקרופון\n3. אפשר לאפליקציות שולחן עבודה לגשת למיקרופון (למטה)\n\n"
             "בדוק גם שהמיקרופון לא מושתק בכפתור במקלדת או באוזניות. אחר כך לחץ אישור, וננסה שוב.")
    if chosen is None:
        return False
    path = folder / "config.json"
    config = json.loads(path.read_text(encoding="utf-8-sig"))
    config["microphone"] = chosen
    path.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    return True


# -- Ears and voice ------------------------------------------------------------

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

def speeds(folder: Path) -> dict[str, list[float]]:
    """Seconds, newest last, from what DEUS and the brain wrote about themselves."""
    def read(path: Path, pattern: str) -> list[float]:
        text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
        return [float(value) for value in re.findall(pattern, text)][-20:]

    window, brain = folder / "deus.log", core.data_folder() / "core.log"
    return {"להבין מה אמרת (המחשב שלך)": read(window, r"Understood after ([\d.]+) s"),
            "לחשוב, תשובה ראשונה אחרי הפעלה": read(brain, r"Answered in ([\d.]+) s \(first"),
            "לחשוב, כשהוא כבר ער": read(brain, r"Answered in ([\d.]+) s \(warm"),
            "הכול ביחד, עד שהתחיל לענות": read(window, r"Answered after ([\d.]+) s")}


def report_speed(folder: Path, workspace: Path) -> str:
    """A small file that the person can send to whoever helps with DEUS. No words from any conversation."""
    lines = [f"{name}: בדרך כלל {sorted(values)[len(values) // 2]:.1f} שניות, הכי ארוך {max(values):.1f} ({len(values)} מדידות)"
             for name, values in speeds(folder).items() if values]
    about = f"מעבד: {os.environ.get('PROCESSOR_IDENTIFIER', '')}, {os.cpu_count()} ליבות"
    (workspace / "דוח מהירות.txt").write_text("\n".join([time.strftime("%d.%m.%Y %H:%M"), about, *(lines or ["עוד אין מדידות."])]) + "\n", encoding="utf-8-sig")
    return "\n".join(lines)


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    folder, good, bad, failed = deus_folder(), [], [], False
    while os.name == "nt" and is_open():
        if QUIET:
            print("DEUS is open")
            return 1
        tell("דאוס פתוח, ולכן אי אפשר לשנות לו הגדרות.\n\nסגור אותו, גם מהסמל שליד השעון (לחיצה ימנית ואז יציאה), ואז לחץ אישור.")
    for name in ("config.json", "history.db"):
        if (folder / name).exists():
            shutil.copy2(folder / name, core.data_folder() / f"before-{name}")

    # Who the person is.
    path = find_profile()
    if path is None and not QUIET and not (Path.home() / "Deus/CLAUDE.md").exists():
        tell("לא מצאתי את הקובץ deus-profile.json עם כל מה שדאוס צריך לדעת עליך.\n\nשמור אותו בתיקיית ההורדות, ואז לחץ אישור. אם אין לך קובץ, פשוט לחץ אישור.")
        path = find_profile()
    profile = {"settings": {}, "facts": [], "about": ""}
    if path:
        try:
            profile = read_profile(path)
        except (OSError, ValueError, AttributeError) as exc:
            print("The profile could not be read:", exc)
            failed = True
            bad.append("הקובץ עם הפרטים שלך לא נקרא. הורד אותו שוב.")
    write_settings(folder, profile["settings"])
    if profile["facts"]:
        added, known = write_facts(folder, profile["facts"])
        print(f"Memory: {added} new facts, {known} in all")
        good.append(f"דאוס זוכר עליך {known} דברים")
    workspace = Path(core.load_settings(core.data_folder())["workspace"])
    write_about(workspace, profile["about"])
    if profile["about"]:
        good.append(f"המסמך המלא עליך נמצא אצלו ({len(profile['about'].split())} מילים)")

    # Whether he hears.
    try:
        heard = check_microphone(folder)
    except Exception as exc:  # A strange sound driver must not stop the rest.
        print("The microphone test failed:", exc)
        heard = False
    (good if heard else bad).append("המיקרופון שומע אותך" if heard else "המיקרופון עוד לא שומע אותך. אפשר בינתיים לכתוב לדאוס.")

    if missing(folder):
        tell("עכשיו יורדות האוזניים והקול של דאוס, בערך 2 ג'יגה, פעם אחת בלבד.\n\nלחץ אישור והשאר את החלון הכחול או השחור פתוח. האחוזים מתקדמים שם. אם האינטרנט נופל, זה ממשיך לבד.")
    try:
        get_models(folder)
        good.append("זיהוי הדיבור והקול מותקנים")
    except OSError as exc:
        print("\nStopped:", exc)
        failed = True
        bad.append("ההורדה של זיהוי הדיבור והקול לא הסתיימה. הפעל את \"בדיקת דאוס\", והיא תמשיך מאותו מקום.")

    speed = report_speed(folder, workspace)
    print(f"Speed report: {len(speed.splitlines())} kinds of measurements")
    good.append("המוח הוא Claude Code, על החשבון שלך")
    print("\nGood:", len(good), " To fix:", len(bad))
    tell("מוכן:\n" + "\n".join("• " + line for line in good)
         + ("\n\nעוד צריך לטפל:\n" + "\n".join("• " + line for line in bad) if bad else "")
         + ("\n\nכמה זמן לקח עד עכשיו:\n" + speed if speed else "")
         + "\n\nאיך מדברים איתו:\n1. בפעם הראשונה, אשר את תנאי השימוש בחלון שלו. עד אז הוא לא מקשיב.\n"
           "2. אמור \"היי דאוס\", וחכה רגע שהעין תגיב. או לחץ על העין.\n3. אמור מה אתה רוצה. כשאתה שותק, הוא עונה.\n\nנסה: \"היי דאוס. מה אתה יודע עליי?\"\n\nכדי לראות את השיחה באפליקציה של Claude: הקיצור \"השיחה עם דאוס\" בשולחן העבודה.")
    return int(QUIET and failed)


def is_open() -> bool:
    import subprocess
    listed = subprocess.run(["tasklist", "/FI", "IMAGENAME eq DEUS.exe", "/NH"], capture_output=True, text=True, errors="replace")
    return "DEUS.exe" in listed.stdout


if __name__ == "__main__":
    code = main()
    if "--then-start" in sys.argv:
        import start
        start.main()
    sys.exit(code)
