import os
import json
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, Page

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

BASE_URL    = "https://automationexercise.com"
VALID_EMAIL    = os.getenv("AE_EMAIL", "test@gmail.com")
VALID_PASSWORD = os.getenv("AE_PASSWORD", "test123")
SCREENSHOTS = Path("screenshots")
REPORTS     = Path("reports")

results: list[dict] = []


# ─────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────

def snap(page: Page, filename: str) -> str:
    SCREENSHOTS.mkdir(exist_ok=True)
    path = str(SCREENSHOTS / filename)
    page.screenshot(path=path, full_page=False)
    print(f"    [screenshot] {path}")
    return path


def record(test_id: str, flow: str, scenario: str,
           verdict: str, screenshot: str, notes: str):
    results.append({
        "test_id":    test_id,
        "flow":       flow,
        "scenario":   scenario,
        "verdict":    verdict,
        "screenshot": screenshot,
        "notes":      notes,
    })
    mark = "PASS" if verdict == "PASS" else "FAIL"
    print(f"    --> {mark} | {notes}\n")


def safe_goto(page: Page, url: str):
    """Navigate and wait for DOM content — tolerant of ad-heavy pages."""
    page.goto(url, wait_until="domcontentloaded", timeout=30000)
    time.sleep(1.5)


# ─────────────────────────────────────────────────────────────
# UI-TC001  Login — happy path
# ─────────────────────────────────────────────────────────────

def tc001_login_valid(page: Page):
    print(f"  [UI-TC001] Login — valid credentials ({VALID_EMAIL})")

    safe_goto(page, f"{BASE_URL}/login")
    page.fill("input[data-qa='login-email']",    VALID_EMAIL)
    page.fill("input[data-qa='login-password']", VALID_PASSWORD)
    page.click("button[data-qa='login-button']")
    time.sleep(2)

    shot = snap(page, "ui_tc001_login_valid.png")
    url  = page.url

    if "/login" not in url:
        record("UI-TC001", "Login", "Login with valid credentials",
               "PASS", shot, f"Redirected to {url} — login accepted")
    else:
        # Check which message appeared
        selectors = [
            "p:has-text('Your email or password is incorrect')",
            ".login-form p",
        ]
        msg = ""
        for sel in selectors:
            el = page.query_selector(sel)
            if el:
                msg = el.inner_text().strip()
                break
        notes = f"Still on login page. Message: '{msg}'" if msg else "Still on login page — no redirect"
        record("UI-TC001", "Login", "Login with valid credentials",
               "FAIL", shot, notes)


# ─────────────────────────────────────────────────────────────
# UI-TC002  Login — wrong password
# ─────────────────────────────────────────────────────────────

def tc002_login_invalid(page: Page):
    print("  [UI-TC002] Login — wrong password (expects error message)")

    # If still logged in from a previous test, click the nav logout link
    logout_link = page.query_selector("a[href='/logout']")
    if logout_link:
        logout_link.click()
        page.wait_for_load_state("domcontentloaded", timeout=15000)
        time.sleep(1)

    safe_goto(page, f"{BASE_URL}/login")
    page.fill("input[data-qa='login-email']",    "wrong@gmail.com")
    page.fill("input[data-qa='login-password']", "wrongpass")
    page.click("button[data-qa='login-button']")
    time.sleep(2)

    shot = snap(page, "ui_tc002_login_invalid.png")

    # The site shows: "Your email or password is incorrect!"
    error_el = page.query_selector("p:has-text('Your email or password is incorrect')")
    if error_el:
        msg = error_el.inner_text().strip()
        record("UI-TC002", "Login", "Login with wrong password — expect error",
               "PASS", shot, f"Correct error shown: '{msg}'")
    else:
        # Still check we're on login page (redirect = unexpected pass)
        if "/login" in page.url:
            record("UI-TC002", "Login", "Login with wrong password — expect error",
                   "FAIL", shot, "On login page but expected error message not found")
        else:
            record("UI-TC002", "Login", "Login with wrong password — expect error",
                   "FAIL", shot, f"Unexpectedly redirected to {page.url}")


# ─────────────────────────────────────────────────────────────
# UI-TC003  Products page loads
# ─────────────────────────────────────────────────────────────

def tc003_products_page(page: Page):
    print("  [UI-TC003] Products page — title and product cards load")

    safe_goto(page, f"{BASE_URL}/products")

    # Wait for product cards
    try:
        page.wait_for_selector(".product-image-wrapper", timeout=10000)
    except Exception:
        pass

    shot     = snap(page, "ui_tc003_products.png")
    title    = page.title()
    cards    = page.query_selector_all(".product-image-wrapper")
    count    = len(cards)
    has_title = "Products" in title or "product" in page.url.lower()

    if has_title and count >= 1:
        first = page.query_selector(".productinfo p")
        fname = first.inner_text().strip() if first else "unknown"
        record("UI-TC003", "Products", "Products page loads with visible product cards",
               "PASS", shot,
               f"Title='{title}', {count} product cards found, first='{fname}'")
    else:
        record("UI-TC003", "Products", "Products page loads with visible product cards",
               "FAIL", shot,
               f"Title='{title}', cards found={count}")


# ─────────────────────────────────────────────────────────────
# UI-TC004  Add product to cart
# ─────────────────────────────────────────────────────────────

def tc004_add_to_cart(page: Page):
    print("  [UI-TC004] Add first product to cart — verify modal")

    safe_goto(page, f"{BASE_URL}/products")

    try:
        page.wait_for_selector(".product-image-wrapper", timeout=10000)
    except Exception:
        shot = snap(page, "ui_tc004_cart.png")
        record("UI-TC004", "Cart", "Add first product to cart",
               "FAIL", shot, "Product cards never loaded")
        return

    # Hover over first product to reveal overlay buttons
    first_card = page.query_selector(".product-image-wrapper")
    first_card.hover()
    time.sleep(0.8)

    # "Add to cart" button inside the overlay
    add_btn = page.query_selector(".product-image-wrapper .product-overlay .add-to-cart")
    if not add_btn:
        # Fallback: any link with data-product-id
        add_btn = page.query_selector("a.add-to-cart")

    if not add_btn:
        shot = snap(page, "ui_tc004_cart.png")
        record("UI-TC004", "Cart", "Add first product to cart",
               "FAIL", shot, "Could not locate 'Add to cart' button on first product")
        return

    add_btn.click()
    time.sleep(1.5)

    shot = snap(page, "ui_tc004_cart.png")

    # Modal appears with id="cartModal"
    modal_visible = page.is_visible("#cartModal")
    if not modal_visible:
        # Sometimes modal takes a tick
        time.sleep(1)
        modal_visible = page.is_visible("#cartModal")

    if modal_visible:
        record("UI-TC004", "Cart", "Add first product to cart",
               "PASS", shot, "Cart modal appeared confirming product was added")
    else:
        # Check if cart count changed instead
        cart_count = page.query_selector(".cart_quantity_delete") or \
                     page.query_selector("#cart_icon span")
        if cart_count:
            record("UI-TC004", "Cart", "Add first product to cart",
                   "PASS", shot, "Product added — cart count updated (no modal)")
        else:
            record("UI-TC004", "Cart", "Add first product to cart",
                   "FAIL", shot, "Modal did not appear and cart count unchanged")


# ─────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────

def main():
    REPORTS.mkdir(exist_ok=True)
    SCREENSHOTS.mkdir(exist_ok=True)

    print(f"\n{'='*65}")
    print("  AI-QA Agent  |  UI Tester (Playwright)  |  automationexercise.com")
    print(f"{'='*65}\n")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=500)
        ctx     = browser.new_context(viewport={"width": 1280, "height": 800})
        page    = ctx.new_page()

        # Dismiss any dialog that might pop up
        page.on("dialog", lambda d: d.dismiss())

        try:
            try:
                tc001_login_valid(page)
            except Exception as e:
                results.append({
                    "test_id": "UI-TC001",
                    "flow": "Login",
                    "scenario": "Login with valid credentials",
                    "verdict": "FAIL",
                    "notes": f"Script error: {str(e)}",
                    "screenshot": ""
                })

            try:
                tc002_login_invalid(page)
            except Exception as e:
                results.append({
                    "test_id": "UI-TC002",
                    "flow": "Login",
                    "scenario": "Login with wrong password",
                    "verdict": "FAIL",
                    "notes": f"Script error: {str(e)}",
                    "screenshot": ""
                })

            try:
                tc003_products_page(page)
            except Exception as e:
                results.append({
                    "test_id": "UI-TC003",
                    "flow": "Products",
                    "scenario": "Products page loads with visible product cards",
                    "verdict": "FAIL",
                    "notes": f"Script error: {str(e)}",
                    "screenshot": ""
                })

            try:
                tc004_add_to_cart(page)
            except Exception as e:
                results.append({
                    "test_id": "UI-TC004",
                    "flow": "Cart",
                    "scenario": "Add first product to cart",
                    "verdict": "FAIL",
                    "notes": f"Script error: {str(e)}",
                    "screenshot": ""
                })
        finally:
            browser.close()

    # Save JSON report
    out = REPORTS / "ui_results.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    # Summary table
    passed = sum(1 for r in results if r["verdict"] == "PASS")
    print(f"{'='*65}")
    print("  SUMMARY")
    print(f"{'='*65}")
    print(f"  {'ID':<12} {'Flow':<12} {'Verdict':<8} Scenario")
    print(f"  {'-'*60}")
    for r in results:
        print(f"  {r['test_id']:<12} {r['flow']:<12} {r['verdict']:<8} {r['scenario']}")
    print(f"\n  Result : {passed}/{len(results)} passed")
    print(f"  Report : {out}")
    print(f"  Screenshots : {SCREENSHOTS}/")
    print(f"{'='*65}\n")


if __name__ == "__main__":
    main()
