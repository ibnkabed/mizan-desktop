"""The budget's one file, and the app's own settings beside it.

    budget.json      what the page saves: written whole beside the old one, then put in its place, so a power cut
                     leaves either the old budget or the new one, never half of one
    previous.json    the budget as it stood when the day's first change was made; opened if budget.json is ever unreadable
    settings.json    the look and the window's place on the screen
"""
from __future__ import annotations

import json
import os
import sys
import threading
from datetime import date, datetime
from pathlib import Path


def folder() -> Path:
    """MIZAN_DATA is another folder, for trials and tests."""
    if os.environ.get("MIZAN_DATA"):
        return Path(os.environ["MIZAN_DATA"])
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Mizan Desktop"
    return Path(os.environ.get("APPDATA") or Path.home()) / "IbnKabed" / "Mizan Desktop"


def is_budget(text: str) -> bool:
    try:
        state = json.loads(text)["state"]
        return isinstance(state["expenses"], list) and isinstance(state["groups"], list)
    except (ValueError, KeyError, TypeError):
        return False


def write(path: Path, text: str) -> None:
    part = path.with_name(path.name + ".part")
    with open(part, "w", encoding="utf-8", newline="\n") as file:
        file.write(text)
        file.flush()
        os.fsync(file.fileno())
    os.replace(part, path)


class Store:
    def __init__(self, where: Path | None = None) -> None:
        self.where = Path(where or folder())
        self.where.mkdir(parents=True, exist_ok=True)
        self.budget, self.previous = self.where / "budget.json", self.where / "previous.json"
        self.settings_file = self.where / "settings.json"
        self.restored = ""             # the day of the copy opened in place of an unreadable budget
        self.unreadable = False        # the budget was unreadable and no copy of it was there
        self._lock = threading.Lock()
        try:
            found = json.loads(self.settings_file.read_text(encoding="utf-8"))
            self.settings = found if isinstance(found, dict) else {}
        except (OSError, ValueError):
            self.settings = {}

    def _read(self, path: Path) -> str | None:
        """The file's text, '' when there is no such file, None when it is not a budget."""
        try:
            text = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return ""
        except UnicodeDecodeError:
            return None
        return text if is_budget(text) else None

    def load(self) -> str:
        """The saved budget, or '' for a first start. A file that exists and cannot be opened at all raises OSError:
        the app then stops instead of starting empty and writing over it."""
        self.restored, self.unreadable = "", False
        text = self._read(self.budget)
        if text is not None:
            return text
        os.replace(self.budget, self.where / f"unreadable-{datetime.now():%Y%m%d-%H%M%S}.json")
        copy = self._read(self.previous)
        if copy:
            self.restored = f"{datetime.fromtimestamp(self.previous.stat().st_mtime):%Y-%m-%d}"
            write(self.budget, copy)
            return copy
        self.unreadable = True
        return ""

    def save(self, text: str) -> bool:
        if not is_budget(text):
            return False
        with self._lock:
            try:
                if self.budget.exists() and date.fromtimestamp(self.budget.stat().st_mtime) < date.today():
                    stamp = self.budget.stat().st_mtime
                    os.replace(self.budget, self.previous)
                    os.utime(self.previous, (stamp, stamp))
                write(self.budget, text)
                return True
            except OSError:
                return False

    def keep(self, **values) -> None:
        with self._lock:
            self.settings.update(values)
            try:
                write(self.settings_file, json.dumps(self.settings, indent=2))
            except OSError:
                pass
