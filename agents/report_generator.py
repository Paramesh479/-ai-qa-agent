import os
import json
import webbrowser
from datetime import datetime
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

REPORTS_DIR  = Path("reports")
SCREENSHOTS  = Path("screenshots")
NOW          = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
FOOTER_NAME  = "Paramesh &mdash; SIRPI Products and Services"

# ─────────────────────────────────────────────────────────────
# Sample fallback data
# ─────────────────────────────────────────────────────────────
SAMPLE_API = [
    {"test_id": "API-TC001", "endpoint": "https://automationexercise.com/api/productsList",
     "scenario": "Fetch all products", "status_code": 200, "response_time_ms": 312,
     "verdict": "PASS", "claude_analysis": "PASS: 200 OK with 34 products returned."},
    {"test_id": "API-TC002", "endpoint": "https://automationexercise.com/api/brandsList",
     "scenario": "Fetch all brands", "status_code": 200, "response_time_ms": 287,
     "verdict": "PASS", "claude_analysis": "PASS: 200 OK with brands list returned."},
    {"test_id": "API-TC003", "endpoint": "https://automationexercise.com/api/verifyLogin",
     "scenario": "Verify login with test credentials", "status_code": 200, "response_time_ms": 401,
     "verdict": "PASS", "claude_analysis": "PASS: Response correctly identifies credential status."},
    {"test_id": "API-TC004", "endpoint": "https://automationexercise.com/api/createAccount",
     "scenario": "Create a new unique user account", "status_code": 200, "response_time_ms": 520,
     "verdict": "FAIL", "claude_analysis": "FAIL: responseCode 1 — email already registered."},
]

SAMPLE_UI = [
    {"test_id": "UI-TC001", "flow": "Login",    "scenario": "Login with valid credentials",
     "verdict": "PASS", "screenshot": "screenshots/ui_tc001_login_valid.png",
     "notes": "Redirected to home — login accepted"},
    {"test_id": "UI-TC002", "flow": "Login",    "scenario": "Login with wrong password — expect error",
     "verdict": "PASS", "screenshot": "screenshots/ui_tc002_login_invalid.png",
     "notes": "Correct error shown: 'Your email or password is incorrect!'"},
    {"test_id": "UI-TC003", "flow": "Products", "scenario": "Products page loads with visible product cards",
     "verdict": "PASS", "screenshot": "screenshots/ui_tc003_products.png",
     "notes": "34 product cards found, first='Blue Top'"},
    {"test_id": "UI-TC004", "flow": "Cart",     "scenario": "Add first product to cart",
     "verdict": "PASS", "screenshot": "screenshots/ui_tc004_cart.png",
     "notes": "Cart modal appeared confirming product was added"},
]


# ─────────────────────────────────────────────────────────────
# Load JSON
# ─────────────────────────────────────────────────────────────
def load_json(path: Path, fallback: list) -> tuple:
    if path.exists():
        with open(path, encoding="utf-8") as f:
            return json.load(f), True
    print(f"  [warn] {path.name} not found — using sample data")
    return fallback, False


# ─────────────────────────────────────────────────────────────
# Groq bug analysis — returns list of bug dicts
# ─────────────────────────────────────────────────────────────
def analyze_failures_with_claude(failures: list) -> list:
    if not failures:
        return []

    api_key = os.getenv("GROQ_API_KEY", "")

    # Graceful fallback when no key
    if not api_key:
        bugs = []
        for f in failures:
            name = f.get("test_id") or f.get("endpoint") or "Unknown"
            bugs.append({
                "test_id":   name,
                "title":     f"Test failure: {name}",
                "severity":  "Medium",
                "priority":  "P2",
                "steps":     "Run the test agent to reproduce.",
                "expected":  "Test should pass with correct response.",
                "actual":    f.get("claude_analysis") or f.get("notes") or "No details captured.",
                "root_cause":"Groq API key not set — using static summaries.",
                "fix":       "Set GROQ_API_KEY in .env and re-run report_generator.py for AI analysis.",
                "ai_powered": False,
            })
        return bugs

    try:
        from groq import Groq
        client = Groq(api_key=api_key)
        bugs = []

        for f in failures:
            test_id  = f.get("test_id", "N/A")
            scenario = f.get("scenario") or f.get("flow") or "N/A"
            detail   = f.get("claude_analysis") or f.get("notes") or "No detail"
            endpoint = f.get("endpoint") or f.get("screenshot") or ""

            prompt = f"""You are a senior QA engineer writing a structured bug report.

Test ID  : {test_id}
Scenario : {scenario}
Endpoint : {endpoint}
Failure  : {detail}

Return ONLY a JSON object (no markdown, no explanation) with these keys:
{{
  "title": "short bug title",
  "severity": "Critical | High | Medium | Low",
  "priority": "P1 | P2 | P3 | P4",
  "steps": "numbered steps to reproduce",
  "expected": "what should have happened",
  "actual": "what actually happened",
  "root_cause": "most likely root cause hypothesis",
  "fix": "suggested fix or next investigation step"
}}"""

            response = client.chat.completions.create(
                model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
                max_tokens=500,
                messages=[{"role": "user", "content": prompt}],
            )
            raw = response.choices[0].message.content.strip()
            # Strip markdown fences if present
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            data = json.loads(raw)
            data["test_id"]    = test_id
            data["ai_powered"] = True
            bugs.append(data)
            print(f"    Groq analysed {test_id}: {data['severity']} / {data['priority']}")

        return bugs

    except Exception as e:
        print(f"  [warn] Groq analysis failed: {e} — using static fallback")
        bugs = []
        for f in failures:
            name = f.get("test_id") or "Unknown"
            bugs.append({
                "test_id":   name,
                "title":     f"Failure: {name}",
                "severity":  "Medium",
                "priority":  "P2",
                "steps":     "Re-run the relevant agent to reproduce.",
                "expected":  "Test should pass.",
                "actual":    f.get("claude_analysis") or f.get("notes") or "No details.",
                "root_cause":"Analysis unavailable (Groq API error).",
                "fix":       "Check GROQ_API_KEY and re-run.",
                "ai_powered": False,
            })
        return bugs


# ─────────────────────────────────────────────────────────────
# HTML helpers
# ─────────────────────────────────────────────────────────────
def badge(verdict: str) -> str:
    cls = "badge-pass" if verdict == "PASS" else "badge-fail"
    return f'<span class="badge {cls}">{verdict}</span>'

def suite_tag(label: str, color: str = "blue") -> str:
    colors = {
        "blue":   ("e0e7ff", "3730a3"),
        "green":  ("dcfce7", "166534"),
        "purple": ("f3e8ff", "6b21a8"),
    }
    bg, fg = colors.get(color, colors["blue"])
    return f'<span class="suite-tag" style="background:#{bg};color:#{fg}">{label}</span>'

def sev_color(sev: str) -> str:
    return {"Critical": "#dc2626", "High": "#ea580c",
            "Medium": "#d97706", "Low": "#16a34a"}.get(sev, "#6b7280")

def pri_color(pri: str) -> str:
    return {"P1": "#dc2626", "P2": "#ea580c",
            "P3": "#d97706", "P4": "#16a34a"}.get(pri, "#6b7280")


# ─────────────────────────────────────────────────────────────
# HTML render
# ─────────────────────────────────────────────────────────────
def render_html(api_data: list, ui_data: list, bugs: list,
                api_real: bool, ui_real: bool) -> str:

    total_api  = len(api_data)
    total_ui   = len(ui_data)
    total      = total_api + total_ui
    passed     = sum(1 for r in api_data + ui_data if r["verdict"] == "PASS")
    failed     = total - passed
    rate       = round(passed / total * 100) if total else 0
    bar_color  = "#16a34a" if rate >= 80 else "#d97706" if rate >= 50 else "#dc2626"

    # ── data-source note ──────────────────────────────────────
    notes_html = ""
    if not api_real:
        notes_html += '<p class="data-note">API results: sample data (run api_tester.py to generate real results)</p>'
    if not ui_real:
        notes_html += '<p class="data-note">UI results: sample data (run ui_tester.py to generate real results)</p>'

    # ── API rows ──────────────────────────────────────────────
    api_rows = ""
    for r in api_data:
        ms      = r.get("response_time_ms") or 0
        ms_cls  = ' class="slow-time"' if ms and ms > 400 else ""
        ms_str  = f'<span{ms_cls}>{ms} ms</span>' if ms else "—"
        sc      = str(r.get("status_code") or "ERR")
        api_rows += f"""
        <tr class="{'pass-row' if r['verdict']=='PASS' else 'fail-row'}">
          <td>{suite_tag('API')}</td>
          <td class="mono">{r['test_id']}</td>
          <td class="small">{r['scenario']}</td>
          <td class="center mono">{sc}</td>
          <td class="center">{ms_str}</td>
          <td class="center">{badge(r['verdict'])}</td>
          <td class="small">{r.get('claude_analysis','')}</td>
        </tr>"""

    # ── UI rows ───────────────────────────────────────────────
    ui_rows = ""
    for r in ui_data:
        shot_file = Path(r.get("screenshot", "")).name
        ui_rows += f"""
        <tr class="{'pass-row' if r['verdict']=='PASS' else 'fail-row'}">
          <td>{suite_tag('UI','green')}</td>
          <td class="mono">{r['test_id']}</td>
          <td>{r['flow']}</td>
          <td class="small">{r['scenario']}</td>
          <td class="center">{badge(r['verdict'])}</td>
          <td class="small">{r.get('notes','')}</td>
          <td class="mono small">{shot_file}</td>
        </tr>"""

    # ── Bug cards ─────────────────────────────────────────────
    if bugs:
        bug_cards = ""
        for b in bugs:
            ai_badge = '<span class="ai-badge">Claude AI</span>' if b.get("ai_powered") else '<span class="ai-badge static">Static</span>'
            bug_cards += f"""
      <div class="bug-card">
        <div class="bug-header">
          <span class="bug-id">{b['test_id']}</span>
          <span class="bug-title">{b['title']}</span>
          <span class="bug-meta">
            <span class="sev-tag" style="background:{sev_color(b['severity'])}22;color:{sev_color(b['severity'])};border:1px solid {sev_color(b['severity'])}44">{b['severity']}</span>
            <span class="sev-tag" style="background:{pri_color(b['priority'])}22;color:{pri_color(b['priority'])};border:1px solid {pri_color(b['priority'])}44">{b['priority']}</span>
            {ai_badge}
          </span>
        </div>
        <div class="bug-body">
          <div class="bug-grid">
            <div class="bug-field"><div class="field-label">Steps to Reproduce</div><div class="field-val">{b['steps']}</div></div>
            <div class="bug-field"><div class="field-label">Expected Result</div><div class="field-val">{b['expected']}</div></div>
            <div class="bug-field"><div class="field-label">Actual Result</div><div class="field-val err-text">{b['actual']}</div></div>
            <div class="bug-field"><div class="field-label">Root Cause Hypothesis</div><div class="field-val">{b['root_cause']}</div></div>
          </div>
          <div class="bug-fix"><strong>Suggested Fix:</strong> {b['fix']}</div>
        </div>
      </div>"""
        bug_section = f"""
  <div class="section-title">Bug Reports ({len(bugs)} failure{'s' if len(bugs)!=1 else ''})</div>
  {bug_cards}"""
    else:
        bug_section = """
  <div class="card" style="text-align:center;padding:2rem">
    <div style="font-size:2rem">&#10003;</div>
    <div style="font-weight:600;margin-top:.5rem">All Tests Passed</div>
    <div style="color:#6b7280;font-size:.88rem;margin-top:.25rem">No bug reports to display.</div>
  </div>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI-QA Agent &mdash; Test Report</title>
<style>
:root{{
  --pass:#16a34a;--pass-bg:#f0fdf4;--pass-border:#bbf7d0;
  --fail:#dc2626;--fail-bg:#fff1f2;--fail-border:#fecdd3;
  --blue:#2563eb;--gray:#6b7280;--dark:#111827;
  --shadow:0 1px 3px rgba(0,0,0,.10),0 1px 2px rgba(0,0,0,.06);
}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;background:#f3f4f6;color:var(--dark);font-size:14px}}

/* HEADER */
header{{background:linear-gradient(135deg,#0f2244 0%,#1d4ed8 60%,#2563eb 100%);color:#fff;padding:2.25rem 2rem 1.75rem}}
.hdr-top{{display:flex;align-items:flex-start;justify-content:space-between;flex-wrap:wrap;gap:1rem}}
.hdr-top h1{{font-size:1.6rem;font-weight:800;letter-spacing:-.5px}}
.hdr-top h1 span{{opacity:.65;font-weight:400;font-size:1rem}}
.hdr-meta{{font-size:.8rem;opacity:.75;margin-top:.4rem;line-height:1.8}}
.hdr-badge{{background:rgba(255,255,255,.15);border:1px solid rgba(255,255,255,.25);border-radius:6px;padding:.4rem .9rem;font-size:.78rem;font-weight:600;letter-spacing:.04em;white-space:nowrap}}

/* CONTAINER */
.container{{max-width:1140px;margin:1.75rem auto;padding:0 1.25rem}}

/* DATA NOTES */
.data-note{{background:#fefce8;border:1px solid #fde68a;border-radius:6px;padding:.55rem 1rem;font-size:.8rem;color:#854d0e;margin-bottom:.5rem}}

/* STAT CARDS */
.stats{{display:grid;grid-template-columns:repeat(4,1fr);gap:1rem;margin:1.25rem 0 1rem}}
.stat{{background:#fff;border-radius:10px;padding:1.25rem 1.5rem;box-shadow:var(--shadow);border-top:4px solid var(--blue)}}
.stat.s-pass{{border-color:var(--pass)}}.stat.s-fail{{border-color:var(--fail)}}.stat.s-rate{{border-color:#7c3aed}}
.stat .val{{font-size:2.25rem;font-weight:800;line-height:1}}
.stat .lbl{{font-size:.72rem;color:var(--gray);margin-top:.3rem;text-transform:uppercase;letter-spacing:.06em}}

/* PROGRESS BAR */
.prog-wrap{{background:#fff;border-radius:10px;padding:1rem 1.5rem;box-shadow:var(--shadow);margin-bottom:1rem}}
.prog-label{{display:flex;justify-content:space-between;font-size:.8rem;color:var(--gray);margin-bottom:.5rem}}
.prog-track{{height:10px;background:#e5e7eb;border-radius:999px;overflow:hidden}}
.prog-fill{{height:100%;border-radius:999px;transition:width .6s ease;background:{bar_color};width:{rate}%}}

/* SECTION TITLE */
.section-title{{font-size:.72rem;font-weight:700;text-transform:uppercase;letter-spacing:.1em;color:var(--gray);margin:1.5rem 0 .6rem}}

/* CARD */
.card{{background:#fff;border-radius:10px;box-shadow:var(--shadow);margin-bottom:1rem;overflow:hidden}}
.card-header{{padding:.85rem 1.25rem;border-bottom:1px solid #e5e7eb;font-weight:700;font-size:.88rem;display:flex;align-items:center;gap:.5rem}}
.card-header .dot{{width:8px;height:8px;border-radius:50%;flex-shrink:0}}

/* TABLE */
table{{width:100%;border-collapse:collapse}}
th{{background:#f9fafb;padding:.6rem 1rem;text-align:left;font-size:.7rem;text-transform:uppercase;letter-spacing:.07em;color:var(--gray);border-bottom:1px solid #e5e7eb}}
td{{padding:.75rem 1rem;border-bottom:1px solid #f3f4f6;vertical-align:middle}}
tr:last-child td{{border-bottom:none}}
.pass-row{{background:var(--pass-bg)}}.fail-row{{background:var(--fail-bg)}}
.center{{text-align:center}}.mono{{font-family:monospace;font-size:.82rem}}.small{{font-size:.82rem;color:#374151}}
.slow-time{{color:#dc2626;font-weight:700}}

/* BADGES */
.suite-tag{{font-size:.68rem;font-weight:700;padding:.18rem .5rem;border-radius:999px}}
.badge{{font-size:.72rem;font-weight:700;padding:.22rem .6rem;border-radius:999px;letter-spacing:.04em}}
.badge-pass{{background:var(--pass-bg);color:var(--pass);border:1px solid var(--pass-border)}}
.badge-fail{{background:var(--fail-bg);color:var(--fail);border:1px solid var(--fail-border)}}

/* BUG CARDS */
.bug-card{{background:#fff;border-radius:10px;box-shadow:var(--shadow);margin-bottom:1rem;overflow:hidden;border-left:4px solid var(--fail)}}
.bug-header{{padding:.9rem 1.25rem;background:#fff7f7;border-bottom:1px solid #fecdd3;display:flex;align-items:center;flex-wrap:wrap;gap:.6rem}}
.bug-id{{font-family:monospace;font-size:.78rem;font-weight:700;color:var(--fail)}}
.bug-title{{font-weight:700;font-size:.92rem;flex:1}}
.bug-meta{{display:flex;gap:.4rem;align-items:center;flex-wrap:wrap}}
.sev-tag{{font-size:.68rem;font-weight:700;padding:.18rem .55rem;border-radius:999px}}
.ai-badge{{font-size:.65rem;font-weight:700;padding:.18rem .55rem;border-radius:999px;background:#ede9fe;color:#6d28d9;border:1px solid #c4b5fd}}
.ai-badge.static{{background:#f3f4f6;color:#6b7280;border:1px solid #d1d5db}}
.bug-body{{padding:1rem 1.25rem}}
.bug-grid{{display:grid;grid-template-columns:1fr 1fr;gap:.75rem;margin-bottom:.75rem}}
.bug-field{{background:#f9fafb;border-radius:8px;padding:.65rem .9rem;border:1px solid #e5e7eb}}
.field-label{{font-size:.68rem;font-weight:700;text-transform:uppercase;letter-spacing:.07em;color:var(--gray);margin-bottom:.3rem}}
.field-val{{font-size:.82rem;line-height:1.55;color:#1f2937}}
.err-text{{color:#b91c1c}}
.bug-fix{{background:#eff6ff;border:1px solid #bfdbfe;border-radius:8px;padding:.65rem .9rem;font-size:.82rem;color:#1e40af;line-height:1.55}}

/* FOOTER */
footer{{text-align:center;padding:2rem 1rem;font-size:.78rem;color:var(--gray);border-top:1px solid #e5e7eb;margin-top:2rem}}
footer strong{{color:#374151}}

@media(max-width:700px){{
  .stats{{grid-template-columns:1fr 1fr}}
  .bug-grid{{grid-template-columns:1fr}}
  .hdr-top{{flex-direction:column}}
}}
</style>
</head>
<body>

<header>
  <div class="hdr-top">
    <div>
      <h1>AI-QA Agent <span>/ Test Execution Report</span></h1>
      <div class="hdr-meta">
        Target: <strong>automationexercise.com</strong> &nbsp;&bull;&nbsp;
        Generated: <strong>{NOW}</strong> &nbsp;&bull;&nbsp;
        Engine: <strong>Claude claude-sonnet-4-5 (Anthropic)</strong>
      </div>
    </div>
    <div class="hdr-badge">QA REPORT</div>
  </div>
</header>

<div class="container">
  {notes_html}

  <div class="stats">
    <div class="stat">
      <div class="val">{total}</div><div class="lbl">Total Tests</div>
    </div>
    <div class="stat s-pass">
      <div class="val" style="color:var(--pass)">{passed}</div><div class="lbl">Passed</div>
    </div>
    <div class="stat s-fail">
      <div class="val" style="color:var(--fail)">{failed}</div><div class="lbl">Failed</div>
    </div>
    <div class="stat s-rate">
      <div class="val" style="color:#7c3aed">{rate}%</div><div class="lbl">Pass Rate</div>
    </div>
  </div>

  <div class="prog-wrap">
    <div class="prog-label">
      <span>Pass Rate</span>
      <span style="color:{bar_color};font-weight:700">{rate}% &mdash; {passed}/{total} passed</span>
    </div>
    <div class="prog-track"><div class="prog-fill"></div></div>
  </div>

  <div class="section-title">API Test Results ({total_api} tests)</div>
  <div class="card">
    <div class="card-header">
      <span class="dot" style="background:#2563eb"></span> API Endpoints &mdash; automationexercise.com
      <span style="margin-left:auto;font-size:.72rem;color:#6b7280;font-weight:400">
        Response time &gt; 400 ms highlighted in red
      </span>
    </div>
    <table>
      <thead>
        <tr>
          <th>Suite</th><th>Test ID</th><th>Scenario</th>
          <th class="center">HTTP</th><th class="center">Time</th>
          <th class="center">Verdict</th><th>Claude Analysis</th>
        </tr>
      </thead>
      <tbody>{api_rows}</tbody>
    </table>
  </div>

  <div class="section-title">UI Test Results ({total_ui} tests)</div>
  <div class="card">
    <div class="card-header">
      <span class="dot" style="background:#16a34a"></span> Browser Flows &mdash; Playwright Chromium
    </div>
    <table>
      <thead>
        <tr>
          <th>Suite</th><th>Test ID</th><th>Flow</th><th>Scenario</th>
          <th class="center">Verdict</th><th>Notes</th><th>Screenshot</th>
        </tr>
      </thead>
      <tbody>{ui_rows}</tbody>
    </table>
  </div>

  <div class="section-title">Bug Analysis (Claude AI)</div>
  {bug_section}

</div>

<footer>
  <strong>{FOOTER_NAME}</strong><br>
  AI-QA Agent &mdash; Powered by Claude claude-sonnet-4-5 (Anthropic) &mdash; {NOW}
</footer>
</body>
</html>"""


# ─────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────
def main():
    REPORTS_DIR.mkdir(exist_ok=True)

    print(f"\n{'='*65}")
    print("  AI-QA Agent  |  Report Generator")
    print(f"{'='*65}\n")

    api_data, api_real = load_json(REPORTS_DIR / "api_results.json", SAMPLE_API)
    ui_data,  ui_real  = load_json(REPORTS_DIR / "ui_results.json",  SAMPLE_UI)

    total  = len(api_data) + len(ui_data)
    passed = sum(1 for r in api_data + ui_data if r["verdict"] == "PASS")
    failed = total - passed

    print(f"  API tests : {len(api_data)} loaded ({'real' if api_real else 'sample'})")
    print(f"  UI tests  : {len(ui_data)} loaded ({'real' if ui_real else 'sample'})")
    print(f"  Failures  : {failed}")

    failures = [r for r in api_data if r.get("verdict") == "FAIL"] + \
               [r for r in ui_data  if r.get("verdict") == "FAIL"]

    if failures:
        print(f"  Sending {len(failures)} failure(s) to Claude for bug analysis...")
    else:
        print("  No failures — skipping Claude bug analysis")

    bugs = analyze_failures_with_claude(failures)

    html = render_html(api_data, ui_data, bugs, api_real, ui_real)
    out  = REPORTS_DIR / "test_report.html"
    out.write_text(html, encoding="utf-8")

    print(f"\n  {'='*55}")
    print(f"  {'Test ID':<14} {'Suite':<6} {'Verdict'}")
    print(f"  {'-'*40}")
    for r in api_data + ui_data:
        tid  = r.get("test_id", "—")
        suite = "API" if "endpoint" in r else "UI"
        print(f"  {tid:<14} {suite:<6} {r['verdict']}")

    print(f"\n  Result  : {passed}/{total} passed  |  {failed} failed")
    print(f"  Report  : {out.resolve()}")
    print(f"{'='*65}\n")

    webbrowser.open(out.resolve().as_uri())


if __name__ == "__main__":
    main()
