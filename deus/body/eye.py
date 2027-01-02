"""What is seen of Deus: the eye over the whole screen, a dot in the corner, captions, settings and the icon near the clock.

A program of its own, so that the eye stays smooth while the rest thinks. It is told what to show by lines of JSON on
its input, and tells what the person did by lines of JSON on its output. Clicks go through the eye to what is behind it.

In:  show: "big" | "corner" | "off", state: "sleep" | "listen" | "think" | "talk" | "mute", enter: a way to come in,
     level: loudness now, text: what he says, said: what was heard, twitch, wink, mood, capture, settings, type, quit
Out: ready, type, set, do, captured
"""

import json
import math
import os
import queue
import random
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PySide6.QtCore import QObject, QPointF, QRectF, Qt, QTimer, Signal  # noqa: E402
from PySide6.QtGui import QAction, QColor, QCursor, QFont, QFontMetricsF, QIcon, QImage, QPainter, QPixmap, QRadialGradient, QTextOption  # noqa: E402
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,  # noqa: E402
                               QMenu, QPushButton, QSlider, QSystemTrayIcon, QVBoxLayout, QWidget)

WINDOWS = os.name == "nt"
WAYS = ("pop", "peek", "sleepy", "drop", "zoom", "spin")
GHOST = (Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool
         | Qt.WindowType.WindowTransparentForInput | Qt.WindowType.WindowDoesNotAcceptFocus | Qt.WindowType.NoDropShadowWindowHint)
COLORS = {"sleep": "#5b6b86", "listen": "#2f8cff", "think": "#8a6bff", "talk": "#5fc0ff", "mute": "#ff4d4d"}
WORDS = {"sleep": "ישן. אמור דאוס", "listen": "מקשיב", "think": "חושב", "talk": "מדבר", "mute": "המיקרופון סגור"}


def tell(**what) -> None:
    sys.stdout.write(json.dumps(what, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def ease(now: float, goal: float, speed: float, step: float) -> float:
    return goal + (now - goal) * math.exp(-speed * step)


def spring(x: float) -> float:
    """From 0 to 1, a little too far and back."""
    return 1 - math.exp(-6.5 * x) * math.cos(9.5 * x) if x < 1.2 else 1.0


class Ghost(QWidget):
    """A window that is only seen. The mouse and the keyboard pass through it."""

    def __init__(self):
        super().__init__(None, GHOST)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)

    def hide_from_camera(self, hide: bool) -> None:
        """Pictures of the screen that Deus takes should show the screen, not him."""
        if WINDOWS and self.isVisible():
            import ctypes
            ctypes.windll.user32.SetWindowDisplayAffinity(ctypes.c_void_p(int(self.winId())), 0x11 if hide else 0)


class Veil(Ghost):
    """Darkens the screen behind the eye."""

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        middle = QPointF(self.width() / 2, self.height() * 0.46)
        shade = QRadialGradient(middle, max(self.width(), self.height()) * 0.62)
        shade.setColorAt(0, QColor(2, 6, 16, 236))
        shade.setColorAt(0.55, QColor(1, 4, 11, 205))
        shade.setColorAt(1, QColor(0, 1, 4, 170))
        painter.fillRect(self.rect(), shade)


class Dot(Ghost):
    """Always says whether he sleeps, listens, or has the microphone closed."""

    def __init__(self):
        super().__init__()
        self.state, self.beat = "sleep", 0.0
        self.resize(26, 26)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        color, middle = QColor(COLORS[self.state]), QPointF(13, 13)
        glow = QRadialGradient(middle, 12)
        soft = QColor(color)
        soft.setAlphaF(0.25 if self.state == "sleep" else 0.40 + 0.25 * math.sin(self.beat))
        glow.setColorAt(0, soft)
        soft.setAlphaF(0)
        glow.setColorAt(1, soft)
        painter.fillRect(self.rect(), glow)
        painter.setPen(QColor(0, 0, 0, 150))
        painter.setBrush(color)
        painter.drawEllipse(middle, 4.5, 4.5)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(4, 8, 16))
        painter.drawEllipse(middle, 1.8, 1.8)


class Words(Ghost):
    """What he says, and what he heard."""

    def __init__(self):
        super().__init__()
        self.text = self.said = ""

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        option = QTextOption(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        option.setTextDirection(Qt.LayoutDirection.RightToLeft)
        option.setWrapMode(QTextOption.WrapMode.WordWrap)
        top = 6.0
        for text, size, color in ((self.said, 0.15, QColor(150, 180, 220)), (self.text, 0.23, QColor(240, 246, 255))):
            if not text:
                continue
            font = QFont("Segoe UI")
            font.setPixelSize(max(15, int(self.height() * size)))
            font.setWeight(QFont.Weight.DemiBold)
            painter.setFont(font)
            box = QFontMetricsF(font).boundingRect(QRectF(0, 0, self.width() - 40, 10_000),
                                                   int(Qt.AlignmentFlag.AlignHCenter | Qt.TextFlag.TextWordWrap), text)
            place = QRectF(20, top, self.width() - 40, box.height() + 8)
            painter.setPen(QColor(0, 0, 0, 210))
            for dx, dy in ((2, 2), (-1, 1), (1, -1), (0, 3)):
                painter.drawText(place.translated(dx, dy), text, option)
            painter.setPen(color)
            painter.drawText(place, text, option)
            top += place.height() + 4


class Eye(Ghost):
    def __init__(self, side: int = 760):
        super().__init__()
        self.iris, self.picture = None, QImage()
        try:
            from iris import Iris
            self.iris = Iris(side)
        except Exception as exc:
            if WINDOWS and os.environ.get("QT_OPENGL") != "software":
                # A graphics card that cannot draw it. The processor can, only slower.
                import subprocess
                raise SystemExit(subprocess.call([sys.executable, *sys.argv], env=os.environ | {"QT_OPENGL": "software"}))
            print("The eye is drawn simply:", exc, file=sys.stderr)
        self.slow = bool(self.iris) and any(word in self.iris.about.lower() for word in ("llvmpipe", "software", "basic"))
        self.cost, self.next = 0.0, 0.0
        if self.slow:  # The processor draws. His ears need it more.
            self.iris.resize(260)
            if WINDOWS:
                import ctypes
                ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x4000)
        self.began = self.before = time.monotonic()
        self.show_as, self.state = "off", "sleep"
        self.way, self.entered = "pop", -9.0
        self.level = self.loud = 0.0
        self.lids, self.pupil, self.splash, self.mood, self.whirl, self.seen = 0.0, 0.36, 0.0, 0.0, 0.0, 0.0
        self.wanted_mood = 0.0
        self.look, self.glance, self.glance_until = [0.0, 0.0], [0.0, 0.0], 0.0
        self.blink_at, self.blink = self.before + 4, 0.0
        self.scale = self.dx = self.dy = self.wink = 0.0
        self.scale = 1.0

    def enter(self, way: str) -> None:
        self.way = way if way in WAYS else random.choice(WAYS)
        self.entered, self.splash = time.monotonic(), 1.0
        self.lids = 0.25 if self.way == "sleepy" else 1.0
        self.glance_until = 0

    def step(self) -> bool:
        """One moment of life. Says whether there is something to see."""
        now = time.monotonic()
        step, self.before = min(0.1, now - self.before), now
        self.seen = ease(self.seen, 0.0 if self.show_as == "off" else 1.0, 9 if self.show_as != "off" else 7, step)
        if self.seen < 0.01 and self.show_as == "off":
            return False
        self.loud = ease(self.loud, self.level, 22 if self.level > self.loud else 9, step)
        self.level = ease(self.level, 0, 6, step)
        self.splash = ease(self.splash, {"think": 0.12, "talk": 0.10}.get(self.state, 0.0), 2.2, step)
        self.mood = ease(self.mood, self.wanted_mood, 3, step)
        self.whirl += step * ({"think": 2.1, "talk": 0.55, "listen": 0.25}.get(self.state, 0.12) + self.loud * 1.4)
        self.pupil = ease(self.pupil, {"think": 0.22, "listen": 0.42, "talk": 0.34}.get(self.state, 0.36) + self.loud * 0.20, 7, step)
        # He looks where the mouse is, sometimes elsewhere, and up when he thinks.
        if now > self.glance_until:
            self.glance_until = now + random.uniform(1.2, 4.5)
            self.glance = [random.uniform(-0.5, 0.5), random.uniform(-0.3, 0.3)] if random.random() < 0.3 else None
        if self.state == "think":
            goal = [0.45 * math.sin(now * 1.3), 0.45]
        elif self.glance:
            goal = self.glance
        else:
            middle, mouse = self.mapToGlobal(self.rect().center()), QCursor.pos()
            far = max(300.0, math.hypot(mouse.x() - middle.x(), mouse.y() - middle.y()))
            goal = [(mouse.x() - middle.x()) / far * 0.75, -(mouse.y() - middle.y()) / far * 0.75]
        self.look = [ease(a, b, 7, step) for a, b in zip(self.look, goal)]
        if now > self.blink_at:
            self.blink, self.blink_at = 1.0, now + (0.25 if random.random() < 0.15 else random.uniform(2.5, 7))
        self.blink = max(0.0, self.blink - step * 6.5)
        rest = {"think": 0.74, "sleep": 0.45, "mute": 0.06}.get(self.state, 1.0)
        self.lids = ease(self.lids, rest, 1.6 if self.way == "sleepy" and now - self.entered < 1.6 else 10, step)
        self._place(now - self.entered)
        return True

    def _place(self, x: float) -> None:
        """Where the way of coming in has brought him by now."""
        self.scale, self.dx, self.dy = 1.0, 0.0, 0.0
        if self.show_as != "big" or x > 2.2:
            return
        if self.way == "pop":
            self.scale = max(0.01, spring(x * 1.5))
        elif self.way == "zoom":
            self.scale = 1 + 2.2 * math.exp(-5 * x)
        elif self.way == "drop":
            fall = min(1.0, x / 0.35)
            self.dy = -1.1 * (1 - fall * fall) - (0.16 * abs(math.sin((x - 0.35) * 8)) * math.exp(-4.5 * (x - 0.35)) if x > 0.35 else 0)
        elif self.way == "peek":  # Half an eye from below, a look around, and only then the whole of him.
            self.dy = 1.1 - 0.52 * min(1.0, x / 0.25) if x < 0.95 else 0.58 * (1 - min(1.0, spring((x - 0.95) * 1.6)))
            if x < 0.95:
                self.look = [0.8 * math.sin(x * 9), 0.3]
        elif self.way == "spin":
            self.scale = min(1.0, 0.15 + x * 1.6)
            self.whirl += 0.22 * math.exp(-2.5 * x)

    def paint_now(self) -> None:
        lids = max(0.0, self.lids * (1 - math.sin(min(1.0, self.blink) * math.pi)) if self.blink else self.lids)
        began = time.monotonic()
        if self.iris:
            self.picture = self.iris.draw(time.monotonic() - self.began, self.loud, lids, self.pupil, self.splash, self.mood,
                                          self.whirl, tuple(self.look))
            now = time.monotonic()
            self.cost = ease(self.cost or now - began, now - began, 1, 0.2)
            self.next = now + (max(0.07, self.cost * 2) if self.slow else self.cost * 0.4)
            if self.cost > 0.022 and not self.slow and self.iris.side > 320 and now - self.entered > 1:
                self.iris.resize(int(self.iris.side * 0.8))  # A weaker graphics card gets a smaller picture, and stays smooth.
                self.cost = 0.0
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.setOpacity(min(1.0, self.seen))
        side = min(self.width(), self.height())
        big = side * self.scale
        place = QRectF(self.width() / 2 - big / 2 + self.dx * side, self.height() / 2 - big / 2 + self.dy * side, big, big)
        if self.iris:
            painter.drawImage(place, self.picture)
            return
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        middle = place.center() + QPointF(self.look[0] * big * 0.03, -self.look[1] * big * 0.03)
        glow = QRadialGradient(middle, big * 0.25)
        for at, color in ((0, "#02040a"), (0.34, "#02040a"), (0.38, "#a08c3c"), (0.5, "#2f8cff"), (0.85, "#0a2a66"), (1, "#01030a")):
            glow.setColorAt(at, QColor(color))
        painter.setBrush(glow)
        painter.setPen(QColor(170, 190, 220))
        painter.drawEllipse(place.center(), big * 0.25, big * 0.25 * max(0.03, lids_of(self)))


def lids_of(eye: Eye) -> float:
    return max(0.0, min(1.0, eye.lids * (1 - eye.blink)))


class Type(QWidget):
    """For when one cannot speak aloud."""

    def __init__(self):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.line = QLineEdit(self)
        self.line.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.line.setPlaceholderText("כתוב לדאוס, ואז Enter")
        self.line.setStyleSheet("QLineEdit{background:#0a1020;color:#eef4ff;border:2px solid #2f8cff;border-radius:22px;"
                                "padding:10px 22px;font:20px 'Segoe UI'}")
        self.line.returnPressed.connect(self._send)
        self.resize(640, 60)
        self.line.setGeometry(0, 0, 640, 60)

    def _send(self) -> None:
        if self.line.text().strip():
            tell(type=self.line.text().strip())
        self.line.clear()
        self.hide()

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.hide()

    def open(self, screen) -> None:
        box = screen.availableGeometry()
        self.move(box.center().x() - 320, int(box.top() + box.height() * 0.84))
        self.show()
        self.raise_()
        self.activateWindow()
        self.line.setFocus()


class Settings(QDialog):
    def __init__(self, now: dict, microphones: list[str]):
        super().__init__(None, Qt.WindowType.WindowStaysOnTopHint)
        self.setWindowTitle("ההגדרות של דאוס")
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setStyleSheet("QDialog{background:#0b1020}QWidget{color:#e8f0ff;font:15px 'Segoe UI'}"
                           "QComboBox,QLineEdit,QPushButton{background:#17203a;border:1px solid #2b3a63;border-radius:8px;padding:6px 12px}"
                           "QComboBox QAbstractItemView{background:#17203a}QPushButton:hover{border-color:#2f8cff}")
        form, self.fields = QFormLayout(), {}
        form.setVerticalSpacing(12)
        choices = {
            "microphone": ("מיקרופון", [("אוטומטי", "")] + [(name, name) for name in microphones]),
            "humor": ("הומור", [("רציני", "off"), ("רגיל", "on"), ("משוחרר", "wild")]),
            "voice": ("קול", [("דאוס", "deus"), ("עמוק יותר", "deep"), ("צלול, בלי מתכת", "clean")]),
            "session_minutes": ("לסיים שיחה אחרי שקט של", [("10 דקות", 10), ("30 דקות", 30), ("שעה", 60), ("שלוש שעות", 180)]),
        }
        for key, (title, options) in choices.items():
            box = QComboBox()
            for text, value in options:
                box.addItem(text, value)
            box.setCurrentIndex(max(0, next((i for i, (_, value) in enumerate(options) if value == now.get(key)), 0)))
            self.fields[key] = box.currentData
            form.addRow(title, box)
        for key, title, low, high in (("volume", "עוצמת הקול שלו", 20, 100), ("pace", "מהירות דיבור", 80, 130)):
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setRange(low, high)
            slider.setValue(int(now.get(key, 100)))
            self.fields[key] = slider.value
            form.addRow(title, slider)
        for key, title in (("only_me", "לענות רק לקול שלי"), ("captions", "כתוביות"), ("whole_screen", "העין על כל המסך"),
                           ("briefing", "תדריך בוקר יזום"), ("work_trail", "לזכור על מה עבדתי")):
            box = QCheckBox(title)
            box.setChecked(bool(now.get(key)))
            self.fields[key] = box.isChecked
            form.addRow("", box)
        row = QHBoxLayout()
        for title, action in (("שמירה", self._save), ("ללמוד את הקול שלי מחדש", lambda: self._do("enroll")), ("ביטול", self.reject)):
            button = QPushButton(title)
            button.clicked.connect(action)
            row.addWidget(button)
        whole = QVBoxLayout(self)
        whole.addLayout(form)
        whole.addWidget(QLabel("Ctrl+Alt+D מקפיץ אותו  ·  Ctrl+Alt+T לכתוב לו  ·  Ctrl+Alt+M סוגר ופותח את המיקרופון"))
        whole.addLayout(row)

    def _save(self) -> None:
        tell(set={key: read() for key, read in self.fields.items()})
        self.accept()

    def _do(self, what: str) -> None:
        tell(do=what)
        self.accept()


class Lines(QObject):
    """Reads the input on a thread of its own."""

    came = Signal()

    def __init__(self):
        super().__init__()
        self.waiting: queue.SimpleQueue = queue.SimpleQueue()

    def start(self) -> None:
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        for line in sys.stdin:
            try:
                self.waiting.put(json.loads(line))
                self.came.emit()
            except ValueError:
                pass
        self.waiting.put({"quit": True})  # Whoever started the eye is gone.
        self.came.emit()


class Show:
    def __init__(self, app: QApplication):
        self.app = app
        self.eye, self.veil, self.dot, self.words, self.typing = Eye(), Veil(), Dot(), Words(), Type()
        self.settings, self.microphones, self.window = {"captions": True, "whole_screen": True}, [], None
        self.screen, self.ticks, self.dim = app.primaryScreen(), 0, 0.0
        self.icon = self._tray()
        self.lines = Lines()
        self.lines.came.connect(self._take)
        self.lines.start()
        self.timer = QTimer()
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self._tick)
        self.timer.start(16)
        self._corner()
        self.dot.show()
        tell(ready=self.eye.iris.about if self.eye.iris else "simple")

    def _tray(self) -> QSystemTrayIcon:
        picture = QPixmap(64, 64)
        picture.fill(Qt.GlobalColor.transparent)
        painter = QPainter(picture)
        if self.eye.iris:
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.drawImage(QRectF(-28, -28, 120, 120), self.eye.iris.draw(2.0))
        painter.end()
        icon = QSystemTrayIcon(QIcon(picture))
        icon.setToolTip("דאוס")
        self.menu = QMenu()
        self.menu.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        for title, what in (("דבר איתי", "wake"), ("לכתוב לו", "type"), ("לסגור או לפתוח מיקרופון", "mute"), ("הגדרות", "settings"),
                            ("מה הוא זוכר ומה נאמר", "archive"), ("יציאה", "leave")):
            action = QAction(title, self.menu)
            action.triggered.connect(lambda _=False, what=what: self._menu(what))
            self.menu.addAction(action)
        icon.setContextMenu(self.menu)
        icon.activated.connect(lambda reason: self._menu("wake") if reason == QSystemTrayIcon.ActivationReason.Trigger else None)
        icon.show()
        return icon

    def _menu(self, what: str) -> None:
        if what == "type":
            self.typing.open(self._near())
        elif what == "settings":
            self.window = Settings(self.settings, self.microphones)
            self.window.show()
            self.window.raise_()
            self.window.activateWindow()
        else:
            tell(do=what)

    def _near(self):
        return self.app.screenAt(QCursor.pos()) or self.app.primaryScreen()

    def _corner(self) -> None:
        box = self._near().availableGeometry()
        self.dot.move(box.right() - 34, box.bottom() - 34)

    def _lay(self) -> None:
        """Put the windows in their places on the screen that is in use."""
        self.screen = self._near()
        box = self.screen.geometry()
        if self.eye.show_as == "big" and self.settings.get("whole_screen", True):
            side = int(box.height() * 1.16)
            self.eye.setGeometry(box.center().x() - side // 2, int(box.top() + box.height() * 0.45 - side / 2), side, side)
        else:
            side, room = (int(box.height() * 0.24), self.screen.availableGeometry())
            self.eye.setGeometry(room.right() - side, room.bottom() - side, side, side)
        self.veil.setGeometry(box)
        high = int(box.height() * 0.22)
        self.words.setGeometry(int(box.left() + box.width() * 0.12), int(box.top() + box.height() * 0.765), int(box.width() * 0.76), high)

    def _take(self) -> None:
        while not self.lines.waiting.empty():
            try:
                self._do(self.lines.waiting.get())
            except Exception as exc:
                print("The eye could not do it:", exc, file=sys.stderr)

    def _do(self, line: dict) -> None:
        eye = self.eye
        if "quit" in line:
            self.icon.hide()
            self.app.quit()
            return
        if "settings" in line:
            self.settings, self.microphones = line["settings"], line.get("microphones", self.microphones)
        if "state" in line:
            eye.state = self.dot.state = line["state"]
            self.icon.setToolTip("דאוס: " + WORDS[eye.state])
            self.dot.update()
        if "mood" in line:
            eye.wanted_mood = float(line["mood"])
        if "show" in line and line["show"] != eye.show_as:
            before, eye.show_as = eye.show_as, line["show"]
            if eye.show_as != "off":
                self._lay()
                eye.enter(line.get("enter", "pop") if eye.show_as == "big" else "pop")
                if before == "off":
                    eye.seen = 0.0
                eye.step()
                eye.paint_now()
                if eye.show_as == "big" and self.settings.get("whole_screen", True):
                    self.veil.setWindowOpacity(0)
                    self.veil.show()
                eye.show()
                eye.raise_()
                self.words.raise_()
        elif line.get("enter") and eye.show_as == "big":
            eye.enter(line["enter"])
        if "level" in line:
            eye.level = max(eye.level, min(1.0, float(line["level"])))
        if "twitch" in line:
            eye.blink, self.dot.beat = 1.0, 1.5
        if "text" in line or "said" in line:
            self.words.text, self.words.said = line.get("text", self.words.text), line.get("said", self.words.said)
            if self.settings.get("captions", True) and (self.words.text or self.words.said):
                self._lay() if eye.show_as == "off" else None
                self.words.show()
                self.words.raise_()
                self.words.update()
            else:
                self.words.hide()
        if "capture" in line:
            for window in (self.eye, self.veil, self.words, self.dot):
                window.hide_from_camera(bool(line["capture"]))
            QTimer.singleShot(60, lambda: tell(captured=line["capture"]))
        if "type" in line:
            self._menu("type")
        if "open_settings" in line:
            self._menu("settings")
        if "grab" in line:  # For tests: what would be seen, as a picture.
            box = self.screen.geometry()
            sheet = QImage(box.size(), QImage.Format.Format_ARGB32_Premultiplied)
            sheet.fill(QColor(line.get("behind", "#35506b")))
            painter = QPainter(sheet)
            for window in (self.veil, self.eye, self.words, self.dot):
                if window.isVisible():
                    painter.setOpacity(window.windowOpacity())
                    painter.drawPixmap(window.pos() - box.topLeft(), window.grab())
            painter.end()
            tell(grabbed=sheet.save(line["grab"]))

    def _tick(self) -> None:
        eye, self.ticks = self.eye, self.ticks + 1
        visible = eye.step()
        goal = 1.0 if eye.show_as == "big" and self.settings.get("whole_screen", True) else 0.0
        if abs(self.dim - goal) > 0.01 or self.veil.isVisible():
            self.dim = ease(self.dim, goal, 8, 0.016)
            self.veil.setWindowOpacity(max(0.0, min(1.0, self.dim)))
            if goal == 0 and self.dim < 0.02:
                self.veil.hide()
        if visible:
            # Smooth when he is large, and easy on the battery when he only waits in the corner.
            if time.monotonic() >= eye.next and (eye.show_as == "big" or self.ticks % 2 == 0):
                eye.paint_now()
        elif eye.isVisible():
            eye.hide()
        if self.ticks % 6 == 0 and self.dot.state not in ("sleep", "mute"):
            self.dot.beat += 0.22
            self.dot.update()
        if self.ticks % 180 == 0:  # Windows lets other windows climb over.
            self._corner()
            for window in (self.veil, self.eye, self.words, self.dot):
                if window.isVisible():
                    window.raise_()
        self.timer.setInterval(16 if visible or self.veil.isVisible() else 50)


def main() -> None:
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if stream is not None:
            stream.reconfigure(encoding="utf-8", errors="replace")
    if os.environ.get("QT_OPENGL") == "software":
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_UseSoftwareOpenGL)
    app = QApplication(sys.argv[:1])
    app.setQuitOnLastWindowClosed(False)
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    _show = Show(app)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
