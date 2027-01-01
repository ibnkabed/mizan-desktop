"""Mizan Desktop: opens the budget's window. A second start brings the window already open forward.

    --check <folder>     the build's own check (mizan/check.py)
MIZAN_DATA is another data folder, for trials: nothing is then read or written in the user's own.
"""
from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler

from mizan.store import Store, folder
from mizan.window import Window

if sys.platform == "darwin":
    from mizan import on_mac as system
else:
    from mizan import on_windows as system


def main(argv: list[str]) -> int:
    where = folder()
    where.mkdir(parents=True, exist_ok=True)
    copy = system.OneCopy(where)
    if not copy.first:
        copy.call_first()
        return 0
    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                        handlers=[RotatingFileHandler(where / "mizan.log", maxBytes=200_000, backupCount=1, encoding="utf-8", delay=True)])
    if not system.prepare():
        return 1
    window = Window(Store(where), system)
    copy.listen(window.show)
    after = None
    if "--check" in argv:
        from mizan import check
        target = argv[argv.index("--check") + 1]
        after = lambda: check.run(window, target)  # noqa: E731
    window.run(after)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
