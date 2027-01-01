"""The budget itself: its sums, the links between its sections, its two languages and its backup."""
import json

import pytest


STATE = "JSON.parse(localStorage.getItem('mizan-budget-v1'))"


def amount(page, where):
    return float(page.inner_text(where).replace(",", "").replace("+", ""))


def write(page, where, value):
    el = page.locator(where)
    el.click()
    page.keyboard.press("ControlOrMeta+A")
    page.keyboard.type(str(value))
    page.keyboard.press("Enter")


def row(section, name, part=".amt"):
    return f'#{section} .row:has(.name:text-is("{name}")) {part}'


def state(page):
    page.evaluate("mizanFlush()")
    page.wait_for_timeout(20)
    return page.evaluate(STATE)["state"]


@pytest.fixture
def filled(page):
    page.evaluate("mizanSample()")
    return page


def test_first_opening_is_english_with_ready_rows_at_zero(page):
    assert page.get_attribute("html", "lang") == "en" and page.get_attribute("html", "data-look") == "dark"
    assert page.inner_text("h1") == "Monthly Budget"
    assert {t.replace("+", "") for t in page.locator(".amt").all_inner_texts()} == {"0"}
    for section in ("extraRows", "expenseRows", "transferRows", "paymentRows", "groupsWrap"):
        assert page.locator(f"#{section} .row").count() > 0, section


def test_arabic_is_whole_and_stays(page):
    page.click("#btnLang")
    assert page.get_attribute("html", "dir") == "rtl" and page.inner_text("h1") == "الميزانية الشهرية"
    words = page.evaluate("[...document.querySelectorAll('.name,.tag,h3 span,.bdesc,.add,button')].map(e => e.textContent).filter(x => /[A-Za-z]{2}/.test(x))")
    assert set(words) <= {"English"}, words
    page.reload()
    page.wait_for_function("!!window.mizanLast")
    assert page.get_attribute("html", "lang") == "ar"


def test_the_two_languages_have_the_same_words(page):
    source = page.evaluate("fetch ? [...document.scripts].map(s => s.src).join() : ''")
    assert "app.js" in source
    import re
    from conftest import APP
    text = (APP / "static" / "app.js").read_text(encoding="utf-8")
    block = text[text.index("const T = {"):text.index("/* ===== The app around")]
    en, ar = block.split("        ar: {")
    keys = [re.findall(r"(?:^|[,{]\s*|\n\s*)(\w+): ['\"]", part) for part in (en, ar)]
    assert set(keys[0]) == set(keys[1]) and len(keys[0]) > 150
    used = set(re.findall(r"\bt\('(\w+)'", text)) | set(re.findall(r'data-i18n(?:-\w+)?="(\w+)"', (APP / "static" / "index.html").read_text(encoding="utf-8")))
    assert used <= set(keys[0]), used - set(keys[0])


def test_the_margin_is_what_the_expenses_leave(filled):
    # 10,500 income - 2,000 savings = 8,500 to spend; the rows take 7,200
    assert amount(filled, "#kIncome") == 10500 and amount(filled, "#kExp") == 8500
    assert amount(filled, row("expenseRows", "Margin")) == 1300
    write(filled, row("expenseRows", "Groceries"), 1750.5)
    assert amount(filled, row("expenseRows", "Margin")) == 1049.5
    write(filled, "#salaryAmt", "٩٠٠٠")                      # Arabic digits are read too
    assert amount(filled, row("expenseRows", "Margin")) == 49.5


def test_transfers_follow_the_expenses_of_the_same_source(filled):
    bills = row("transferRows", "To bills")
    assert amount(filled, bills) == 700
    write(filled, row("expenseRows", "Internet"), 300)
    assert amount(filled, bills) == 750
    write(filled, row("expenseRows", "Rent", ".tag"), "Bills")
    assert amount(filled, bills) == 2750
    assert amount(filled, row("transferRows", "To savings")) == 2000


def test_the_surplus_feeds_the_margin_and_the_savings(filled):
    write(filled, "#surplusAmt", 1000)
    assert amount(filled, "#kAfter") == 1000
    for arrow, value in ((".flow.up", 300), (".flow.down", 200)):
        filled.click(f"#usedFlow {arrow} i")
        write(filled, f"#usedFlow {arrow} .flow-n", value)
    assert amount(filled, "#kAfter") == 500
    assert amount(filled, row("expenseRows", "Margin")) == 1600
    assert amount(filled, "#kSavings") == 10200
    assert amount(filled, row("transferRows", "To savings")) == 2200


def test_the_margin_sent_to_the_surplus_stays_there(filled):
    filled.click("#expenseRows .flow.out i")
    write(filled, "#expenseRows .flow.out .flow-n", 400)
    assert amount(filled, row("expenseRows", "Margin")) == 900
    assert amount(filled, "#kAfter") == 400 and state(filled)["marginSurplus"] == 400
    write(filled, "#expenseRows .flow.out .flow-n", 99999)     # never more than the margin holds
    assert amount(filled, row("expenseRows", "Margin")) == 0 and amount(filled, "#kAfter") == 1300


def test_a_months_own_amount_keeps_the_base(filled):
    filled.click(row("expenseRows", "Groceries", ".paint"))
    filled.click('#paletteActions [data-action="override"]')
    write(filled, row("expenseRows", "Groceries", ".override-amt"), 1800)
    assert amount(filled, row("expenseRows", "Margin")) == 1000
    groceries = next(e for e in state(filled)["expenses"] if e.get("nameKey") == "dGroceries")
    assert (groceries["amount"], groceries["override"]) == (1500, 1800)


def test_tasks_count_down_and_go_to_the_archive(filled):
    before = amount(filled, "#kTasksLeft")
    filled.locator("#groupsWrap .group").first.locator(".tick").first.click()
    assert amount(filled, "#kTasksLeft") == before - 600
    filled.evaluate("document.querySelectorAll('#groupsWrap .group:first-child .tick:not(.on)').length")
    while filled.locator("#groupsWrap .group").first.locator(".tick:not(.on)").count():
        filled.locator("#groupsWrap .group").first.locator(".tick:not(.on)").first.click()
    filled.locator(".archive-group").first.click()
    filled.click("#confirmOk")
    assert filled.inner_text("#archiveCount") == "1"


def test_undo(filled):
    write(filled, "#salaryAmt", 5)
    filled.click("#btnUndo")
    assert amount(filled, "#salaryAmt") == 10000


def test_backup_and_import(filled, tmp_path):
    filled.click("#btnSettings")
    with filled.expect_download() as got:
        filled.click("#btnBackup")
    file = tmp_path / got.value.suggested_filename
    got.value.save_as(file)
    assert file.name.startswith("Mizan-backup-") and json.loads(file.read_text(encoding="utf-8"))["kind"] == "budget-backup"
    filled.click("#btnClear")
    filled.click("#confirmOk")
    assert state(filled)["salary"] == 0 and filled.locator("#groupsWrap .group").count() == 0
    filled.click("#btnSettings")
    filled.set_input_files("#fileInput", str(file))
    filled.click("#confirmOk")
    assert amount(filled, "#kIncome") == 10500 and amount(filled, row("expenseRows", "Margin")) == 1300


def test_a_strange_file_changes_nothing(filled, tmp_path):
    (tmp_path / "x.json").write_text('{"a": 1}')
    filled.click("#btnSettings")
    filled.set_input_files("#fileInput", str(tmp_path / "x.json"))
    filled.wait_for_selector("#confirmDialog[open]")          # a file is read in its own time
    assert "not a Mizan backup" in filled.inner_text("#confirmText")
    filled.click("#confirmOk")
    assert state(filled)["salary"] == 10000


def test_a_phone_backup_opens_with_its_amounts(filled):
    phone = {"kind": "budget-backup", "state": {"salary": 100, "expenses": [{"id": "a", "name": "Coffee", "amount": 60, "unit": "daily"}], "groups": []}}
    filled.evaluate("t => { mizanImport(t); }", json.dumps(phone))
    filled.click("#confirmOk")
    assert amount(filled, row("expenseRows", "Coffee")) == 60 and amount(filled, row("expenseRows", "Margin")) == 40


def test_text_from_a_file_is_never_run(filled):
    bad = '<img src=x onerror="window.hit=1">'
    evil = {"kind": "budget-backup", "state": {"expenses": [{"id": '"><img src=x onerror="window.hit=1">', "name": bad, "tag": bad, "amount": 1, "nameColor": '"' + bad}],
                                              "groups": [{"id": bad, "name": bad, "items": [{"id": bad, "name": bad, "amount": 1}]}],
                                              "savingsRows": [{"id": bad, "name": bad, "tag": bad, "amount": 2}]}}
    filled.evaluate("t => { mizanImport(t); }", json.dumps(evil))
    filled.click("#confirmOk")
    filled.wait_for_timeout(300)
    assert filled.evaluate("window.hit") is None and filled.locator("main img").count() == 0


def test_the_look(page):
    page.click("#btnSettings")
    for look, shown in (("light", "light"), ("dark", "dark"), ("sys", "light")):
        page.click(f'[data-look-set="{look}"]')
        assert page.get_attribute("html", "data-look") == shown
    page.emulate_media(color_scheme="dark")
    page.wait_for_function("document.documentElement.dataset.look === 'dark'")


@pytest.mark.parametrize("size", [(1920, 1080), (1320, 820), (1000, 700), (400, 560)])
@pytest.mark.parametrize("lang", ["en", "ar"])
def test_nothing_overflows(filled, size, lang):
    if lang == "ar":
        filled.click("#btnLang")
    filled.set_viewport_size({"width": size[0], "height": size[1]})
    filled.wait_for_timeout(60)
    assert filled.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0
    filled.click("#btnSettings")
    box = filled.locator("#settingsDialog").bounding_box()
    assert box["x"] >= 0 and box["y"] >= 0 and box["x"] + box["width"] <= size[0] and box["y"] + box["height"] <= size[1], box


def test_the_first_digit_typed_at_once_is_kept(filled):
    """On a slow computer a digit can come before the next frame: the field's own selection must not swallow it."""
    filled.evaluate("""async () => {
        const el = document.getElementById('surplusAmt'); el.focus();
        document.execCommand('insertText', false, '1');
        await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
        document.execCommand('insertText', false, '250'); el.blur(); }""")
    assert amount(filled, "#surplusAmt") == 1250
