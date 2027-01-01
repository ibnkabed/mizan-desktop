"""`--check <folder>`: the build's own check. It opens the real window, does what steps.json there says, one step after
the other, and writes results.json and the pictures beside it. A step is {"js": ..., "wait": seconds, "picture": name}."""
from __future__ import annotations

import faulthandler
import json
import time
from pathlib import Path


def run(window, folder: str) -> None:
    where = Path(folder)
    steps = json.loads((where / "steps.json").read_text(encoding="utf-8"))
    results = []
    stacks = open(where / "stacks.txt", "w", encoding="utf-8")
    faulthandler.dump_traceback_later(12, file=stacks)          # where a window that never shows stands
    try:
        for _ in range(240):
            if window.window.evaluate_js("typeof window.mizanLast") == "function":
                break
            time.sleep(.25)
        faulthandler.cancel_dump_traceback_later()
        for step in steps:
            answer = window.window.evaluate_js(step["js"]) if step.get("js") else None
            time.sleep(step.get("wait", .3))
            if step.get("picture"):
                target = where / f"{step['picture']}.png"
                window.system.picture(window.window, str(target))
                for _ in range(40):
                    if target.exists():
                        break
                    time.sleep(.25)
            results.append(answer)
    except Exception as error:  # noqa: BLE001
        results.append({"error": f"{error.__class__.__name__}: {error}"})
    (where / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    window.leave()
