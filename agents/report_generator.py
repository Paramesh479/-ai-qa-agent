import os
import json
import webbrowser
from datetime import datetime
from pathlib import Path
from anthropic import Anthropic

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

client = Anthropic()
REPORTS_DIR = Path("reports")

# ─────────────────────────────────────────────────────────────
# Sample data used when real report files are missing
# ─────────────────────────────────────────────────────────────
SAMPLE_API = [
    {"endpoint": "Verify Login",   "method": "POST", "url": "https://automationexercise.com/api/verifyLogin",   "status_code": 200, "verdict": "PASS", "analysis": "PASS - Response confirmed invalid credentials message as expected.", "timestamp": datetime.now().isoformat()},
    {"endpoint": "Get Products",   "method": "GET",  "url": "https://automationexercise.com/api/productsList",  "status_code": 200, "verdict": "PASS", "analysis": "PASS - Products list returned with 34 items.",                    "timestamp": datetime.now().isoformat()},
    {"endpoint": "Create Account", "method": "POST", "url": "https://automationexercise.com/api/createAccount", "status_code": 200, "verdict": "FAIL", "analysis": "FAIL - Response code 1 indicates account already exists.",         "timestamp": datetime.now().isoformat()},
]

SAMPLE_UI = [
    {"test": "Valid Login",               "verdict": "FAIL", "steps": ["Navigated to login page", "Filled email and password", "Still on login page — credentials not registered"], "analysis": "FAIL - Login failed because the test account is not registered on the site.", "timestamp": datetime.now().isoformat()},
    {"test": "Invalid Login (expects error)", "verdict": "PASS", "steps": ["Navigated to login page", "Filled incorrect credentials", "Error message visible: True"],              "analysis": "PASS - Correct error message shown for invalid credentials.",               "timestamp": datetime.now().isoformat()},
    {"test": "Products Page Load",        "verdict": "PASS", "steps": ["Navigated to /products", "Found 34 product cards", "First product: Blue Top"],                             "analysis": "PASS - Products grid loaded successfully with 34 items.",                   "timestamp": datetime.now().isoformat()},
]


def load_json(path: Path, fallback: list) -> tuple[list, bool]:
    if path.exists():
        with open(path) as f:
            return json.load(f), True
    print(f"  [warn] {path} not found — using sample data")
    return fallback, False


def claude_bug_summary(failures: list) -> str:
    if not failures:
        return "<p>No failures detected. All tests passed.</p>"

    items = "\n".join(
        f"- [{f.get('method', 'UI')}] {f.get('endpoint') or f.get('test')}: {f.get('analysis')}"
        for f in failures
    )

    api_key = os.getenv("ANTHROPIC_API_KEY", "")
    if not api_key:
        # Static fallback when no API key is set
        li_items = "".join(
            f"<li><strong>{f.get('endpoint') or f.get('test')}</strong>: {f.get('analysis')}</li>"
            for f in failures
        )
        return (
            "<p><em>Note: ANTHROPIC_API_KEY not set — showing raw failure data. "
            "Set the key and re-run for Claude's analysis.</em></p>"
            f"<ul>{li_items}</ul>"
        )

    prompt = f"""You are a senior QA engineer writing a bug report for stakeholders.

The following tests failed:
{items}

Write a concise, professional bug summary in HTML (use <ul><li> lists and <strong> for emphasis).
Cover: what failed, likely root cause, and recommended fix.
Keep it under 200 words. Output only valid HTML fragment, no markdown."""

    msg = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=400,
        messages=[{"role": "user", "content": prompt}],
    )
    return msg.content[0].text.strip()


def render_html(api_data: list, ui_data: list, bug_html: str, used_real: bool) -> str:
    all_tests = []
    for r in api_data:
        all_tests.append({
            "suite": "API",
            "name": f"[{r['method']}] {r['endpoint']}",
            "status_code": str(r.get("status_code") or "—"),
            "verdict": r["verdict"],
            "detail": r["analysis"],
        })
    for r in ui_data:
        all_tests.append({
            "suite": "UI",
            "name": r["test"],
            "status_code": "—",
            "verdict": r["verdict"],
            "detail": r["analysis"],
        })

    total  = len(all_tests)
    passed = sum(1 for t in all_tests if t["verdict"] == "PASS")
    failed = total - passed
    rate   = round(passed / total * 100) if total else 0
    now    = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    data_note = "" if used_real else '<p class="note">* Report generated from sample data. Run api_tester.py and ui_tester.py with a valid ANTHROPIC_API_KEY to populate real results.</p>'

    rows = ""
    for t in all_tests:
        cls = "pass-row" if t["verdict"] == "PASS" else "fail-row"
        badge = f'<span class="badge {"badge-pass" if t["verdict"] == "PASS" else "badge-fail"}">{t["verdict"]}</span>'
        rows += f"""
        <tr class="{cls}">
          <td><span class="suite-tag">{t['suite']}</span></td>
          <td>{t['name']}</td>
          <td class="center">{t['status_code']}</td>
          <td class="center">{badge}</td>
          <td class="detail">{t['detail']}</td>
        </tr>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AI-QA Agent — Test Report</title>
<style>
  :root {{
    --pass: #16a34a; --pass-bg: #f0fdf4; --pass-border: #bbf7d0;
    --fail: #dc2626; --fail-bg: #fff1f2; --fail-border: #fecdd3;
    --blue: #2563eb; --gray: #6b7280; --dark: #111827;
    --card-shadow: 0 1px 3px rgba(0,0,0,.1), 0 1px 2px rgba(0,0,0,.06);
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
          background: #f9fafb; color: var(--dark); }}

  header {{ background: linear-gradient(135deg, #1e3a5f 0%, #2563eb 100%);
            color: #fff; padding: 2.5rem 2rem 2rem; }}
  header h1 {{ font-size: 1.75rem; font-weight: 700; letter-spacing: -.5px; }}
  header p  {{ margin-top: .35rem; opacity: .8; font-size: .9rem; }}

  .container {{ max-width: 1100px; margin: 2rem auto; padding: 0 1.5rem; }}

  .stats {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; margin-bottom: 2rem; }}
  .stat  {{ background: #fff; border-radius: 10px; padding: 1.25rem 1.5rem;
            box-shadow: var(--card-shadow); border-top: 4px solid var(--blue); }}
  .stat.s-pass {{ border-color: var(--pass); }}
  .stat.s-fail {{ border-color: var(--fail); }}
  .stat.s-rate {{ border-color: #7c3aed; }}
  .stat .value {{ font-size: 2.2rem; font-weight: 700; line-height: 1; }}
  .stat .label {{ font-size: .78rem; color: var(--gray); margin-top: .3rem; text-transform: uppercase; letter-spacing: .05em; }}

  .card {{ background: #fff; border-radius: 10px; box-shadow: var(--card-shadow);
           margin-bottom: 1.5rem; overflow: hidden; }}
  .card-header {{ padding: 1rem 1.5rem; border-bottom: 1px solid #e5e7eb;
                  font-weight: 600; font-size: 1rem; display: flex; align-items: center; gap: .5rem; }}
  .card-header .dot {{ width: 8px; height: 8px; border-radius: 50%; background: var(--blue); }}

  table {{ width: 100%; border-collapse: collapse; font-size: .88rem; }}
  th {{ background: #f3f4f6; padding: .75rem 1rem; text-align: left;
        font-size: .75rem; text-transform: uppercase; letter-spacing: .06em; color: var(--gray); }}
  td {{ padding: .85rem 1rem; border-bottom: 1px solid #f3f4f6; vertical-align: top; }}
  tr:last-child td {{ border-bottom: none; }}
  .pass-row {{ background: var(--pass-bg); }}
  .fail-row {{ background: var(--fail-bg); }}
  .center {{ text-align: center; }}

  .suite-tag {{ background: #e0e7ff; color: #3730a3; font-size: .72rem;
                font-weight: 600; padding: .2rem .55rem; border-radius: 999px; }}
  .badge {{ font-size: .75rem; font-weight: 700; padding: .25rem .65rem;
            border-radius: 999px; letter-spacing: .04em; }}
  .badge-pass {{ background: var(--pass-bg); color: var(--pass); border: 1px solid var(--pass-border); }}
  .badge-fail {{ background: var(--fail-bg); color: var(--fail); border: 1px solid var(--fail-border); }}
  .detail {{ color: #374151; max-width: 380px; line-height: 1.5; }}

  .bugs {{ padding: 1.25rem 1.5rem; line-height: 1.7; color: #374151; }}
  .bugs ul {{ padding-left: 1.25rem; }}
  .bugs li {{ margin-bottom: .4rem; }}

  .note {{ background: #fefce8; border: 1px solid #fde68a; border-radius: 8px;
           padding: .75rem 1rem; font-size: .83rem; color: #92400e; margin-bottom: 1.5rem; }}

  footer {{ text-align: center; padding: 2rem; font-size: .8rem; color: var(--gray); }}
</style>
</head>
<body>

<header>
  <h1>AI-QA Agent &mdash; Test Report</h1>
  <p>Generated {now} &nbsp;|&nbsp; automationexercise.com &nbsp;|&nbsp; Powered by Claude claude-sonnet-4-5</p>
</header>

<div class="container">
  {data_note}

  <div class="stats">
    <div class="stat">
      <div class="value">{total}</div>
      <div class="label">Total Tests</div>
    </div>
    <div class="stat s-pass">
      <div class="value" style="color:var(--pass)">{passed}</div>
      <div class="label">Passed</div>
    </div>
    <div class="stat s-fail">
      <div class="value" style="color:var(--fail)">{failed}</div>
      <div class="label">Failed</div>
    </div>
    <div class="stat s-rate">
      <div class="value" style="color:#7c3aed">{rate}%</div>
      <div class="label">Pass Rate</div>
    </div>
  </div>

  <div class="card">
    <div class="card-header"><span class="dot"></span>Test Results</div>
    <table>
      <thead>
        <tr>
          <th>Suite</th>
          <th>Test</th>
          <th class="center">Status</th>
          <th class="center">Verdict</th>
          <th>Analysis</th>
        </tr>
      </thead>
      <tbody>{rows}
      </tbody>
    </table>
  </div>

  <div class="card">
    <div class="card-header"><span class="dot" style="background:#dc2626"></span>Bug Summary (Claude Analysis)</div>
    <div class="bugs">{bug_html}</div>
  </div>
</div>

<footer>AI-QA Agent &mdash; Report generated by Claude claude-sonnet-4-5 &mdash; {now}</footer>
</body>
</html>"""


def main():
    REPORTS_DIR.mkdir(exist_ok=True)

    print(f"\n{'='*60}")
    print("  AI-QA Agent - Report Generator")
    print(f"{'='*60}\n")

    api_data, api_real = load_json(REPORTS_DIR / "api_results.json", SAMPLE_API)
    ui_data,  ui_real  = load_json(REPORTS_DIR / "ui_results.json",  SAMPLE_UI)
    used_real = api_real and ui_real

    failures = [r for r in api_data if r["verdict"] == "FAIL"] + \
               [r for r in ui_data  if r["verdict"] == "FAIL"]

    print(f"  Loaded {len(api_data)} API results, {len(ui_data)} UI results")
    print(f"  Failures found: {len(failures)}")
    print("  Asking Claude to analyze failures...")

    bug_html = claude_bug_summary(failures)

    html = render_html(api_data, ui_data, bug_html, used_real)
    out = REPORTS_DIR / "test_report.html"
    out.write_text(html, encoding="utf-8")

    total  = len(api_data) + len(ui_data)
    passed = sum(1 for r in api_data + ui_data if r["verdict"] == "PASS")
    print(f"\n  Result : {passed}/{total} passed")
    print(f"  Report : {out.resolve()}")
    print(f"{'='*60}\n")

    webbrowser.open(out.resolve().as_uri())


if __name__ == "__main__":
    main()
