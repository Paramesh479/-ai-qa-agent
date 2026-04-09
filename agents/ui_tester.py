import os
import json
import time
from datetime import datetime
from pathlib import Path
from playwright.sync_api import sync_playwright, Page
from anthropic import Anthropic

# Load .env if present
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

client = Anthropic()

BASE_URL = "https://automationexercise.com"
SCREENSHOTS_DIR = Path("screenshots")
REPORTS_DIR = Path("reports")
VALID_EMAIL = os.getenv("AE_EMAIL", "qaagent_test@mailinator.com")
VALID_PASSWORD = os.getenv("AE_PASSWORD", "Test@1234")

results = []


def screenshot(page: Page, name: str) -> str:
    SCREENSHOTS_DIR.mkdir(exist_ok=True)
    ts = datetime.now().strftime("%H%M%S")
    path = str(SCREENSHOTS_DIR / f"{ts}_{name}.png")
    page.screenshot(path=path)
    print(f"  [screenshot] {path}")
    return path


def log_result(test_name: str, verdict: str, steps: list, screenshots: list, analysis: str):
    results.append({
        "test": test_name,
        "verdict": verdict,
        "steps": steps,
        "screenshots": screenshots,
        "analysis": analysis,
        "timestamp": datetime.now().isoformat(),
    })
    icon = "✓" if verdict == "PASS" else "✗"
    print(f"\n  {icon} {verdict} — {test_name}")
    print(f"  Claude: {analysis}\n")


def analyze(test_name: str, steps: list) -> str:
    steps_text = "\n".join(f"- {s}" for s in steps)
    prompt = f"""You are a QA engineer reviewing browser test results.

Test: {test_name}
Steps observed:
{steps_text}

Give a one-line verdict starting with PASS or FAIL, with a brief explanation."""

    msg = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=150,
        messages=[{"role": "user", "content": prompt}],
    )
    return msg.content[0].text.strip()


# ─────────────────────────────────────────────
# TEST 1: Login with valid credentials
# ─────────────────────────────────────────────
def test_valid_login(page: Page):
    print("\n[TEST 1] Login — valid credentials")
    steps = []
    shots = []

    page.goto(f"{BASE_URL}/login")
    page.wait_for_load_state("load")
    shots.append(screenshot(page, "01_login_page"))
    steps.append("Navigated to login page")

    page.fill("input[data-qa='login-email']", VALID_EMAIL)
    page.fill("input[data-qa='login-password']", VALID_PASSWORD)
    steps.append(f"Filled email ({VALID_EMAIL}) and password")

    shots.append(screenshot(page, "02_login_filled"))

    page.click("button[data-qa='login-button']")
    page.wait_for_load_state("load")
    time.sleep(1)

    shots.append(screenshot(page, "03_after_login"))

    current_url = page.url
    steps.append(f"After login, URL is: {current_url}")

    if "/login" not in current_url:
        steps.append("Redirected away from login — login succeeded")
        verdict = "PASS"
    else:
        error_visible = page.is_visible("p:has-text('Your email or password is incorrect')")
        if error_visible:
            steps.append("Still on login page with error — credentials may be wrong or account not registered")
        else:
            steps.append("Still on login page — reason unknown")
        verdict = "FAIL"

    analysis = analyze("Valid Login", steps)
    log_result("Valid Login", verdict, steps, shots, analysis)


# ─────────────────────────────────────────────
# TEST 2: Login with wrong password
# ─────────────────────────────────────────────
def test_invalid_login(page: Page):
    print("[TEST 2] Login — wrong password (expect error)")
    steps = []
    shots = []

    page.goto(f"{BASE_URL}/login")
    page.wait_for_load_state("load")
    shots.append(screenshot(page, "04_login_page_invalid"))
    steps.append("Navigated to login page")

    page.fill("input[data-qa='login-email']", "wrong@example.com")
    page.fill("input[data-qa='login-password']", "wrongpassword")
    steps.append("Filled incorrect credentials")

    page.click("button[data-qa='login-button']")
    page.wait_for_load_state("load")
    time.sleep(1)

    shots.append(screenshot(page, "05_invalid_login_result"))

    error_visible = page.is_visible("p:has-text('Your email or password is incorrect')")
    steps.append(f"Error message visible: {error_visible}")

    if error_visible:
        steps.append("Correct error shown for bad credentials — validation working")
        verdict = "PASS"
    else:
        steps.append("Expected error message not found")
        verdict = "FAIL"

    analysis = analyze("Invalid Login Error Message", steps)
    log_result("Invalid Login (expects error)", verdict, steps, shots, analysis)


# ─────────────────────────────────────────────
# TEST 3: Navigate to Products and verify items
# ─────────────────────────────────────────────
def test_products_page(page: Page):
    print("[TEST 3] Products page — verify items load")
    steps = []
    shots = []

    page.goto(f"{BASE_URL}/products")
    page.wait_for_load_state("load")
    shots.append(screenshot(page, "06_products_page"))
    steps.append("Navigated to /products")

    page.wait_for_selector(".product-image-wrapper", timeout=10000)
    products = page.query_selector_all(".product-image-wrapper")
    count = len(products)
    steps.append(f"Found {count} product cards on the page")

    if count > 0:
        first_name = page.query_selector(".productinfo p")
        if first_name:
            steps.append(f"First product name: {first_name.inner_text()}")

    shots.append(screenshot(page, "07_products_loaded"))

    if count >= 5:
        steps.append(f"Product grid loaded successfully with {count} items")
        verdict = "PASS"
    else:
        steps.append(f"Too few products loaded: {count}")
        verdict = "FAIL"

    analysis = analyze("Products Page Load", steps)
    log_result("Products Page Load", verdict, steps, shots, analysis)


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────
def main():
    REPORTS_DIR.mkdir(exist_ok=True)
    SCREENSHOTS_DIR.mkdir(exist_ok=True)

    print(f"\n{'='*60}")
    print("  AI-QA Agent - UI Tester (Playwright)")
    print(f"{'='*60}")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=600)
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        page = context.new_page()

        try:
            test_valid_login(page)
            test_invalid_login(page)
            test_products_page(page)
        finally:
            browser.close()

    # Save report
    report_path = REPORTS_DIR / "ui_results.json"
    with open(report_path, "w") as f:
        json.dump(results, f, indent=2)

    # Summary
    passed = sum(1 for r in results if r["verdict"] == "PASS")
    print(f"{'='*60}")
    print(f"  SUMMARY")
    print(f"{'='*60}")
    print(f"  {'Test':<35} {'Verdict'}")
    print(f"  {'-'*45}")
    for r in results:
        print(f"  {r['test']:<35} {r['verdict']}")
    print(f"\n  Result: {passed}/{len(results)} passed")
    print(f"  Report: {report_path}")
    print(f"  Screenshots: {SCREENSHOTS_DIR}/")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
