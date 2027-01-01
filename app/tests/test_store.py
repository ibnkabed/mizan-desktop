import json
import os
import time

import pytest
from mizan import window
from mizan.store import Store

TEXT = '{"kind":"mizan-state","state":{"expenses":[],"groups":[],"salary":%d}}'


def test_a_first_start_then_what_was_saved(tmp_path):
    s = Store(tmp_path)
    assert s.load() == "" and not s.unreadable
    assert s.save(TEXT % 5)
    assert json.loads(Store(tmp_path).load())["state"]["salary"] == 5
    assert [f.name for f in tmp_path.iterdir()] == ["budget.json"]


@pytest.mark.parametrize("bad", ["", "{", "[]", '{"state":{}}', '{"state":{"expenses":1,"groups":[]}}'])
def test_what_is_not_a_budget_never_replaces_one(tmp_path, bad):
    s = Store(tmp_path)
    s.save(TEXT % 5)
    assert not s.save(bad)
    assert "5" in s.load()


def test_an_unreadable_budget_opens_the_last_days_copy(tmp_path):
    s = Store(tmp_path)
    s.save(TEXT % 5)
    yesterday = time.time() - 86400
    os.utime(s.budget, (yesterday, yesterday))
    s.save(TEXT % 6)
    s.save(TEXT % 7)
    assert "5" in s.previous.read_text()          # the day's first change kept it, the second did not replace it
    s.budget.write_text('{"state": {"expen', encoding="utf-8")
    again = Store(tmp_path)
    assert "5" in again.load()
    assert again.restored == time.strftime("%Y-%m-%d", time.localtime(yesterday))
    assert len(list(tmp_path.glob("unreadable-*.json"))) == 1


def test_an_unreadable_budget_with_no_copy_is_kept_and_said(tmp_path):
    (tmp_path / "budget.json").write_bytes(b"\xff\xfe\x00")
    s = Store(tmp_path)
    assert s.load() == "" and s.unreadable
    assert len(list(tmp_path.glob("unreadable-*.json"))) == 1


def test_a_full_disk_is_said_and_harms_nothing(tmp_path, monkeypatch):
    s = Store(tmp_path)
    s.save(TEXT % 5)
    monkeypatch.setattr(os, "fsync", lambda *_: (_ for _ in ()).throw(OSError("no space")))
    assert s.save(TEXT % 6) is False
    assert "5" in s.load()


def test_a_held_file_never_starts_empty(tmp_path, monkeypatch):
    s = Store(tmp_path)
    s.save(TEXT % 5)
    monkeypatch.setattr(Store, "_read", lambda *_: (_ for _ in ()).throw(PermissionError("held")))

    class System:
        autostart = staticmethod(lambda: False)
    assert window.Api(s, System).begin() == {"locked": str(s.budget)}


class Screen:
    x, y, width, height = 0, 0, 1280, 720


def test_where_the_window_opens():
    first = window.first_place({}, [Screen])
    assert (first["width"], first["height"]) == (1280, 640) and "x" not in first
    assert window.first_place({"x": 50, "y": 40, "width": 900, "height": 600}, [Screen])["x"] == 50
    assert "x" not in window.first_place({"x": 3000, "y": 40}, [Screen])            # a screen no longer there
    assert window.first_place({"maximized": True}, [Screen])["maximized"] is True


def test_support_link_says_four_things_only():
    link = window.support("ar")
    assert link.startswith("https://ibnkabed-support.pages.dev/?app=mizan-desktop&v=1.") and link.endswith("&lang=ar")
