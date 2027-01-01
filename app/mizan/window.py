"""The window: the page in a normal window of the app's own (WebView2 on Windows, WebKit on a Mac), and what it may ask for."""
from __future__ import annotations

import logging
import socket
import sys
import threading
import webbrowser
from pathlib import Path

from . import APP_NAME, VERSION
from .store import Store

log = logging.getLogger("mizan")
MAC = sys.platform == "darwin"
ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
PAGE = ROOT / "static" / "index.html"
SIZE, SMALLEST = (1320, 900), (400, 560)          # logical pixels
BACK = {True: "#eef1ed", False: "#0b1114"}        # the page's own ground in the light and the dark look
KIND = ("Mizan (*.json)",)


def support(lang: str) -> str:
    """The support page, told which app, version, system and language it is opened from. Nothing else is sent."""
    return f"https://ibnkabed-support.pages.dev/?app=mizan-desktop&v={VERSION}&os={'mac' if MAC else 'windows'}&lang={'ar' if lang == 'ar' else 'en'}"


def first_place(saved: dict, screens: list) -> dict:
    """Where the window opens: its last place if that is still on a screen, else the middle, never larger than the screen."""
    main = screens[0] if screens else None
    room = (main.width, main.height - 80) if main else SIZE
    width = min(int(saved.get("width") or SIZE[0]), room[0])
    height = min(int(saved.get("height") or SIZE[1]), room[1])
    place = {"width": max(width, SMALLEST[0]), "height": max(height, SMALLEST[1]), "maximized": bool(saved.get("maximized"))}
    x, y = saved.get("x"), saved.get("y")
    if isinstance(x, int) and isinstance(y, int) and any(
            s.x - 20 <= x < s.x + s.width - 120 and s.y - 20 <= y < s.y + s.height - 80 for s in screens):
        place.update(x=x, y=y)
    return place


class Api:
    """All the page can ask of the computer. Names with an underscore are not offered to the page."""

    def __init__(self, store: Store, system) -> None:
        self._store, self._system, self._window = store, system, None

    def begin(self) -> dict:
        try:
            saved = self._store.load()
        except OSError as error:       # held by another program, or no right to read it: never start empty over it
            log.warning("the budget could not be opened: %s", error)
            return {"locked": str(self._store.budget)}
        return {"saved": saved, "version": VERSION, "look": self._store.settings.get("look", "dark"),
                "autostart": self._system.autostart(), "restored": self._store.restored, "unreadable": self._store.unreadable}

    def save(self, text: str) -> bool:
        return self._store.save(text)

    def set_look(self, look: str, light: bool, keep: bool) -> None:
        self._system.title_bar(self._window, look, bool(light))
        if keep and look in ("sys", "dark", "light"):
            self._store.keep(look=look, light=bool(light))

    def set_autostart(self, on: bool) -> bool:
        self._system.set_autostart(bool(on))
        return self._system.autostart()

    def export(self, name: str, text: str):
        """True when written, False when it could not be, None when the user closed the box."""
        import webview
        picked = self._window.create_file_dialog(webview.FileDialog.SAVE, save_filename=Path(name).name, file_types=KIND)
        if not picked:
            return None
        try:
            Path(picked if isinstance(picked, str) else picked[0]).write_text(text, encoding="utf-8")
            return True
        except OSError:
            return False

    def open_backup(self):
        import webview
        picked = self._window.create_file_dialog(webview.FileDialog.OPEN, file_types=KIND)
        if not picked:
            return None
        try:
            return Path(picked[0]).read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            return ""

    def open_folder(self) -> None:
        self._system.open_folder(self._store.where)

    def open_support(self, lang: str) -> None:
        webbrowser.open(support(lang))


class Window:
    def __init__(self, store: Store, system) -> None:
        self.store, self.system = store, system
        self.api = Api(store, system)
        self.window = None
        self._left = False             # the last change is written, and the window may go
        self._leaving = threading.Lock()

    def run(self, after=None) -> None:
        """Opens the window and returns when it is closed."""
        import webview
        webview.settings["ALLOW_DOWNLOADS"] = False
        webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
        kept = self.store.settings
        place = first_place(kept.get("window") or {}, webview.screens)
        self.window = self.api._window = webview.create_window(
            APP_NAME, str(PAGE), js_api=self.api, min_size=SMALLEST, text_select=True,
            background_color=BACK[bool(kept.get("light"))], **place)
        self.window.events.closing += self._closing
        self.window.events.shown += lambda: self.system.title_bar(self.window, kept.get("look", "dark"), bool(kept.get("light")))
        self.window.events.shown += lambda: self.system.fit(self.window)
        # The page's own server, on this computer alone, asks the network for the computer's name as it starts: some Macs
        # wait many seconds for an answer nobody uses, with the window still empty.
        socket.getfqdn = lambda name="": name or "localhost"
        webview.start(after, gui=self.system.GUI, private_mode=False, storage_path=str(self.store.where / "webview"),
                      icon=str(ROOT / "assets" / "app.ico"))

    def show(self) -> None:
        """A second start of the app brings the running copy forward."""
        if self.window:
            self.system.bring_forward(self.window)

    def _closing(self):
        if self._left:
            return True
        threading.Thread(target=self.leave, daemon=True).start()
        return False                   # leave() closes it a moment later

    def leave(self) -> None:
        """What was typed just before closing is saved first: the page waits a quarter of a second after the last key."""
        if not self._leaving.acquire(blocking=False):
            return
        last = threading.Thread(target=self._last, daemon=True)
        last.start()
        last.join(5)                   # a page that does not answer never holds the window open
        self._left = True
        self.window.destroy()

    def _last(self) -> None:
        try:
            self.store.keep(window=self.system.place(self.window))
            text = self.window.evaluate_js("window.mizanLast ? window.mizanLast() : ''")
            if text:
                self.store.save(text)
        except Exception:  # noqa: BLE001
            log.exception("the last save")
