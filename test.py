"""Exercise Relay in Chromium with no server. Run with python test.py."""

import csv
import json
import os
from io import BytesIO, StringIO
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
HEADER = "order_id,customer,amount,payment\r\n"


def download(page, button):
    with page.expect_download() as event:
        page.click(button)
    return event.value.path().read_text(encoding="utf-8")


def csv_rows(page):
    return list(csv.DictReader(StringIO(download(page, "#downloadCSV"))))


def check_triage(page):
    assert "$7,680" in page.inner_text("#triage")
    page.click('[data-category="Threshold"]')
    assert [r["order_id"] for r in csv_rows(page)] == ["R-1048", "R-1042"]
    assert "$5,940" in page.inner_text("#queueSummary")
    page.click('[data-category="Unpaid"]')
    assert "R-1046" in page.inner_text("#trace")
    page.click('[data-category="Invalid"]')
    assert "R-1040" in page.inner_text("#trace")
    page.click("#source")
    page.fill("#csv", HEADER + "A,One,2500,unpaid\nB,Two,3000,paid\nC,Three,45,unpaid")
    page.click("#apply")
    assert "$5,545" in page.inner_text("#triage")
    for category, order in (("Both", "A"), ("Threshold", "B"), ("Unpaid", "C")):
        page.click(f'[data-category="{category}"]')
        assert [r["order_id"] for r in csv_rows(page)] == [order]
    page.reload()


def check_fix(page):
    page.click('[data-category="Invalid"]')
    page.click("#fix")
    page.fill("#repair-amount", "-1")
    assert page.is_disabled("#saveFix")
    page.fill("#repair-amount", "450")
    assert page.locator("#changes .badge").all_inner_texts() == ["Review", "Dispatch"]
    page.click("#cancelFix")
    assert page.inner_text("#bad") == "4"
    page.click("#fix")
    page.fill("#repair-amount", "450")
    page.click("#saveFix")
    assert page.inner_text("#bad") == "3"
    assert "R-1040" in page.inner_text("#trace")
    page.click("#run")
    report = json.loads(download(page, "#export"))
    correction = report["corrections"][0]
    assert correction["before"]["amount"] == ""
    assert correction["after"]["amount"] == "450"
    page.click("#history")
    page.get_by_role("button", name="Restore run 1", exact=True).click()
    assert json.loads(download(page, "#export"))["corrections"] == []
    page.click("#source")
    page.fill("#csv", HEADER + 'a,"Test, Inc.",10,paid\n\na,Test,11,paid\nb,"A\nB",12,paid')
    page.click("#apply")
    page.click("#fix")
    page.fill("#repair-id", "b")
    assert page.is_disabled("#saveFix")
    page.fill("#repair-id", "d")
    assert "Also rechecked record 2" in page.inner_text("#changes")
    page.click("#saveFix")
    corrected = json.loads(download(page, "#export"))
    assert corrected["orders"][2]["customer"] == "A\nB"
    assert corrected["orders"][0]["customer"] == "Test, Inc."
    assert corrected["corrections"][0]["related"][0]["to"] == "Dispatch"
    assert page.inner_text("#bad") == "0"
    page.reload()


def check_report(page):
    page.click('[data-category="Invalid"]')
    page.click("#fix")
    page.fill("#repair-amount", "450")
    page.click("#saveFix")
    page.click("#ready")
    report = page.context.browser.new_page()
    report.set_content(download(page, "#report"))
    assert report.locator("#open article").count() == 3
    assert "Synthetic sample" in report.inner_text("header")
    assert "R-1040" in report.inner_text("#edits")
    assert "Missing → 450" in report.inner_text("#edits")
    assert "Balanced." in report.inner_text("main")
    assert "$21,138" in report.inner_text("tbody")
    assert "Hold unpaid" in report.inner_text("main")
    report.emulate_media(media="print")
    assert report.evaluate("document.documentElement.scrollWidth <= innerWidth")
    report.emulate_media(media="screen")
    report.set_viewport_size({"width": 320, "height": 740})
    assert report.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.click("#source")
    page.fill("#csv", HEADER + 'a,<img src=x>,4500,unpaid')
    page.click("#apply")
    report.set_content(download(page, "#report"))
    assert report.locator("img,script").count() == 0
    assert "<img src=x>" in report.inner_text("#open")
    assert "Verify payment" in report.inner_text("#open")
    assert report.locator("#edits article").count() == 0
    report.close()
    page.reload()


def check_policy(page):
    assert page.inner_text("#good") == "14"
    assert page.inner_text("#bad") == "4"
    page.click("#branch")
    page.fill("#limit", "0")
    assert page.is_disabled("#apply")
    page.fill("#limit", "3000")
    assert "1 route would change" in page.inner_text("#impactSummary")
    assert "+$2,700" in page.inner_text("#impactSummary")
    assert "R-1042" in page.inner_text("#impactList")
    assert page.locator("#impactList .badge").all_inner_texts() == ["Review", "Dispatch"]
    page.click("#cancel")
    assert page.inner_text("#bad") == "4"
    page.click("#edit")
    page.fill("#limit", "3000")
    page.click("#apply")
    assert page.inner_text("#bad") == "3"
    assert "1 route changed" in page.inner_text("#status")
    page.click("#run")
    assert "0 routes changed" in page.inner_text("#status")
    page.click("#validate")
    assert page.locator("#records tr").count() == 1
    assert "Skipped" in page.inner_text("#trace")
    assert csv_rows(page)[0]["order_id"] == "R-1040"


def check_import(page):
    page.click("#source")
    page.fill("#csv", "wrong,headers")
    page.click("#apply")
    assert page.inner_text("#error")
    text = HEADER + (
        'a,"Test, Inc.",3000.00,paid\r\nb,Test,2999.99,paid\r\n'
        "c,Test,0.01,unpaid\r\nd,Test,10,paid\r\nd,Test,5,paid\r\n"
        "e,<img src=x>,0.001,paid"
    )
    page.set_input_files("#file", {"name": "orders.csv", "mimeType": "text/csv", "buffer": text.encode()})
    page.click("#apply")
    assert page.inner_text("#good") == "1"
    assert page.locator("img").count() == 0
    page.click("#edit")
    page.select_option("#policy", "all")
    assert "Payment outstanding" in page.inner_text("#impactList")
    page.click("#apply")
    assert page.inner_text("#good") == "2"
    page.click("#review")
    assert page.locator("#records tr").count() == 4
    review = csv_rows(page)
    assert [r["order_id"] for r in review] == ["a", "d", "d", "e"]
    assert review[0]["customer"] == "Test, Inc."
    assert review[0]["threshold_usd"] == "3000.00"
    assert review[1]["reason"] == "Duplicate order ID"
    page.click("#ready")
    assert [r["order_id"] for r in csv_rows(page)] == ["b", "c"]
    data = json.loads(download(page, "#export"))
    assert len(data["orders"]) == 6
    assert data["orders"][0]["route"] == "Review"
    assert data["orders"][1]["route"] == "Dispatch"
    assert data["orders"][3]["errors"] == ["Duplicate order ID"]
    assert data["orders"][4]["errors"] == ["Duplicate order ID"]
    assert data["orders"][5]["value"] is None
    return data


def check_history(page, custom):
    page.click("#history")
    page.get_by_role("button", name="Restore run 1", exact=True).click()
    assert page.inner_text("#good") == "14"
    assert "$2,500" in page.inner_text("#ruleSummary")
    page.click("#history")
    page.get_by_role("button", name=f"Restore run {custom['run']}", exact=True).click()
    replay = json.loads(download(page, "#export"))
    assert replay["restoredFrom"] == custom["run"]
    assert replay["run"] == custom["run"] + 2
    for field in ("orders", "thresholdCents", "requirePaid"):
        assert replay[field] == custom[field]
    page.click("#source")
    assert "2999.99" in page.input_value("#csv")
    page.click("#cancel")


def check_csv_guards(page):
    page.click("#source")
    page.fill("#csv", HEADER + '=1+1,"@Acme, ""Inc.""",-1,+3\n001,\u200b＝3,9,paid')
    page.click("#apply")
    first, second = csv_rows(page)
    assert first["order_id"] == "'=1+1"
    assert first["customer"] == "\x27@Acme, \"Inc.\""
    assert first["payment"] == "'+3"
    assert first["amount"] == "'-1"
    assert second["customer"].startswith("'")
    assert second["order_id"] == "001"
    assert json.loads(download(page, "#export"))["orders"][0]["id"] == "=1+1"
    for _ in range(21):
        page.click("#run")
    page.click("#history")
    assert page.locator(".snapshot").count() == 20
    page.click("#closeHistory")
    page.once("dialog", lambda dialog: dialog.accept())
    page.click("#reset")
    page.click("#history")
    assert page.locator(".snapshot").count() == 1
    page.click("#closeHistory")


def check_viewports(page):
    for width in (320, 390, 768, 1024, 1400):
        page.set_viewport_size({"width": width, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.click("#edit")
        page.fill("#limit", "10")
        assert page.locator("#editor").evaluate("(el) => el.scrollWidth <= el.clientWidth")
        page.click("#cancel")


def main():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        page = browser.new_page(viewport={"width": 1400, "height": 950}, reduced_motion="reduce")
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto((ROOT / "index.html").as_uri())
        page.set_default_timeout(3000)
        if os.environ.get("PREVIEW"):
            from PIL import Image

            Image.open(BytesIO(page.screenshot())).save(ROOT / "preview.webp", quality=92)
        check_triage(page)
        check_fix(page)
        check_report(page)
        check_policy(page)
        custom = check_import(page)
        check_history(page, custom)
        check_csv_guards(page)
        page.reload()
        check_viewports(page)
        assert not errors, errors
        browser.close()
        print("Relay browser checks passed")


if __name__ == "__main__":
    main()
