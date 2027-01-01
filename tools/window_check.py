"""CI only: opens the built app as a user would, uses it, closes it, and looks at what it left on the disk.

    python tools/window_check.py <the built program> <folder for the pictures>

It needs a machine of its own (CI), since it turns «open when the computer starts» on and off.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

MAC = sys.platform == "darwin"
sys.stdout.reconfigure(encoding="utf-8")
if not os.environ.get("CI"):
    sys.exit("This check runs on a cloud machine only.")
PROGRAM, PICTURES = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
PICTURES.mkdir(parents=True, exist_ok=True)
WORK = Path(tempfile.mkdtemp())
SALARY = "document.getElementById('salaryAmt')"
TYPE = f"(() => {{ const e = {SALARY}; e.focus(); e.textContent = '%s'; e.dispatchEvent(new InputEvent('input', {{bubbles: true}})); return e.textContent; }})()"
LOOK = "({lang: document.documentElement.lang, h1: document.querySelector('h1').textContent, look: document.documentElement.dataset.look," \
       " salary: %s.textContent, rows: document.querySelectorAll('.row').length, over: document.documentElement.scrollWidth - innerWidth," \
       " font: document.fonts.check('700 16px Cairo'), wide: innerWidth, cols: getComputedStyle(document.querySelector('.layout')).gridTemplateColumns.split(' ').length," \
       " auto: document.getElementById('btnAuto').classList.contains('on'), note: document.getElementById('confirmDialog').open ? document.getElementById('confirmText').textContent : ''})" % SALARY


def environment(data: Path) -> dict:
    return os.environ | {"MIZAN_DATA": str(data)}


def use(data: Path, steps: list, during=None) -> list:
    """One opening of the app: the answers of its steps."""
    talk = Path(tempfile.mkdtemp(dir=WORK))
    (talk / "steps.json").write_text(json.dumps(steps), encoding="utf-8")
    began = time.time()
    app = subprocess.Popen([str(PROGRAM), "--check", str(talk)], env=environment(data))
    try:
        if during:
            during(app, talk)
        code = app.wait(120)
    finally:
        app.poll() is None and app.kill()
    answers = json.loads((talk / "results.json").read_text(encoding="utf-8"))
    for picture in talk.glob("*.png"):
        shutil.copy(picture, PICTURES / picture.name)
    print(f"{time.time() - began:.1f} s", json.dumps(answers, ensure_ascii=False)[:600])
    stacks = (talk / "stacks.txt").read_text(encoding="utf-8") if (talk / "stacks.txt").exists() else ""
    log = data / "mizan.log"
    if stacks or log.exists():
        print("stacks and log:", stacks, log.read_text(encoding="utf-8") if log.exists() else "")
    assert code == 0, code
    assert not any(isinstance(a, dict) and "error" in a for a in answers), answers
    return answers


def starts_with_the_computer() -> bool:
    if MAC:
        return (Path.home() / "Library/LaunchAgents/io.github.ibnkabed.mizandesktop.plist").exists()
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run") as key:
            return str(PROGRAM).lower() in winreg.QueryValueEx(key, "Mizan Desktop")[0].lower()
    except FileNotFoundError:
        return False


def saved(data: Path) -> dict:
    return json.loads((data / "budget.json").read_text(encoding="utf-8"))


# 1. The first opening: English, dark, zeros; then a number typed the very moment the window closes is not lost.
data = WORK / "data"
first = use(data, [{"js": LOOK, "picture": "1-first-start", "wait": 1.5}, {"js": TYPE % "7777", "wait": 0}])[0]
assert (first["lang"], first["h1"], first["look"], first["salary"]) == ("en", "Monthly Budget", "dark", "0"), first
assert first["rows"] > 20 and first["over"] <= 0 and first["font"] and first["cols"] == (3 if first["wide"] >= 1101 else 2) and not first["auto"] and not first["note"], first
assert saved(data)["state"]["salary"] == 7777

# 2. The second opening: what was saved; Arabic and the light look are kept; opening with the computer goes on and off.
on_off = {}


def watch(app, talk):
    """While the window is open: a second start must end by itself and leave the first one alone."""
    time.sleep(8)
    on_off["second"] = subprocess.run([str(PROGRAM)], env=environment(data), timeout=60).returncode if not MAC else 0
    on_off["alive"] = app.poll() is None
    on_off["auto"] = starts_with_the_computer()


again = use(data, [
    {"js": LOOK}, {"js": "document.getElementById('btnAuto').click(), 1", "wait": 1},
    {"js": "document.getElementById('btnLang').click(), document.querySelector('[data-look-set=light]').click(), 1", "wait": 1},
    {"js": "1", "wait": 14}, {"js": LOOK}, {"js": "document.getElementById('btnAuto').click(), 1", "wait": 1}], watch)
assert again[0]["salary"] == "7,777", again[0]
assert (again[4]["lang"], again[4]["look"], again[4]["auto"]) == ("ar", "light", True), again[4]
assert on_off == {"second": 0, "alive": True, "auto": True}, on_off
assert not starts_with_the_computer()
third = use(data, [{"js": LOOK}])[0]
assert (third["lang"], third["look"], third["h1"], third["auto"]) == ("ar", "light", "الميزانية الشهرية", False), third

# 3. An unreadable file is kept and said, never written over in silence.
broken = WORK / "broken"
broken.mkdir()
(broken / "budget.json").write_text('{"state": {"expen', encoding="utf-8")
told = use(broken, [{"js": LOOK}])[0]
assert "could not be read" in told["note"] and len(list(broken.glob("unreadable-*.json"))) == 1, told

# 4. Closed by the user's own hand: the window's X, or Quit on a Mac.
app = subprocess.Popen([str(PROGRAM)], env=environment(data))
time.sleep(12)
assert app.poll() is None
if MAC:
    from AppKit import NSRunningApplication
    running = NSRunningApplication.runningApplicationWithProcessIdentifier_(app.pid)
    assert running and running.terminate()
else:
    import ctypes
    handle = ctypes.windll.user32.FindWindowW(None, "Mizan")
    assert handle, "no window called Mizan"
    from ctypes import wintypes
    window, room = wintypes.RECT(), wintypes.RECT()
    ctypes.windll.user32.GetWindowRect(handle, ctypes.byref(window))
    ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(room), 0)          # the screen without its taskbar
    place = [(r.left, r.top, r.right, r.bottom) for r in (window, room)]
    print("window and room", place)
    assert window.bottom <= room.bottom and window.right <= room.right and window.top >= room.top, place
    ctypes.windll.user32.PostMessageW(handle, 0x10, 0, 0)          # WM_CLOSE
assert app.wait(30) == 0
assert saved(data)["state"]["salary"] == 7777

# 5. The pictures, every screen the app's page and video need.
steps = []
for name, js in (("2-filled", "mizanDemo('income')"), ("3-add-saving", "mizanDemo('savings-add')"), ("4-tasks", "mizanDemo('tasks')"),
                 ("5-settings", "mizanDemo('income'), document.getElementById('btnSettings').click(), 1"),
                 ("6-light", "document.getElementById('btnCloseSettings').click(), mizanLook('light'), 1"),
                 ("7-light-ar", "mizanDemo('ar-income')"), ("8-ar", "mizanLook('dark'), 1")):
    steps.append({"js": js, "wait": 1.2, "picture": name})
use(WORK / "pictures", steps)
assert len(list(PICTURES.glob("*.png"))) == 8, list(PICTURES.iterdir())
print("the window opens, keeps, tells and closes")
