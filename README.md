# AI-QA Agent

> An autonomous AI-powered QA system that tests web applications using Claude AI — running API checks, browser automation, and generating professional HTML reports without manual intervention.

![Claude AI](https://img.shields.io/badge/Claude_AI-claude--sonnet--4--5-blueviolet?logo=anthropic&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Playwright](https://img.shields.io/badge/Playwright-Browser_Automation-2EAD33?logo=playwright&logoColor=white)
![Postman](https://img.shields.io/badge/Postman-API_Testing-FF6C37?logo=postman&logoColor=white)

---

## Architecture

The system is made up of three autonomous agents, each with a focused responsibility:

```
ai-qa-agent/
├── agents/
│   ├── test_generator.py    # Agent 1 — generates test cases from requirements
│   ├── api_tester.py        # Agent 2 — hits live API endpoints, Claude verdicts
│   └── ui_tester.py         # Agent 3 — Playwright browser flows + screenshots
│   └── report_generator.py  # Combines results → HTML report via Claude
├── reports/                 # JSON results + final HTML report
├── screenshots/             # Playwright screenshots per test step
├── prompts/                 # Reusable Claude prompt templates
└── config/                  # MCP and environment configuration
```

### Agent 1 — Test Generator (`agents/test_generator.py`)
Takes a plain-English feature requirement and asks Claude to return a structured JSON list of test cases (happy path, edge cases, failure scenarios). Output saved to `reports/test_cases.json`.

### Agent 2 — API Tester (`agents/api_tester.py`)
Sends real HTTP requests to live endpoints using the `requests` library. For each response, Claude analyzes the status code and body and returns a `PASS` / `FAIL` verdict with a one-line explanation. Results saved to `reports/api_results.json`.

### Agent 3 — UI Tester (`agents/ui_tester.py`)
Controls a real Chromium browser via Playwright (visible, not headless). Runs multi-step login flows, validates error messages, and checks page content. Screenshots are taken after each step. Claude reviews the observed steps and gives a verdict. Results saved to `reports/ui_results.json`.

### Report Generator (`agents/report_generator.py`)
Reads both JSON reports, asks Claude to write a professional bug summary, and renders a styled HTML report (`reports/test_report.html`) ready for GitHub Pages.

---

## Tech Stack

| Tool | Role |
|---|---|
| [Anthropic Claude](https://www.anthropic.com) | AI verdicts, test generation, bug summaries |
| [Playwright](https://playwright.dev/python/) | Browser automation & screenshots |
| [Requests](https://docs.python-requests.org/) | HTTP API testing |
| [Python-dotenv](https://github.com/theskumar/python-dotenv) | Environment variable management |

---

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/ai-qa-agent.git
cd ai-qa-agent
```

### 2. Install dependencies

```bash
pip install anthropic requests playwright python-dotenv
python -m playwright install chromium
```

### 3. Add your API key

Create a `.env` file in the project root:

```env
ANTHROPIC_API_KEY=sk-ant-your-key-here

# Optional: credentials for valid-login UI test
AE_EMAIL=your-registered-email@example.com
AE_PASSWORD=YourPassword
```

> Get your API key at [console.anthropic.com](https://console.anthropic.com)

---

## Running the Agents

### Run API Tester

Tests three live endpoints on automationexercise.com and prints a summary table.

```bash
python agents/api_tester.py
```

**Output:**
```
============================================================
  AI-QA Agent — API Tester
============================================================

Testing: Verify Login [POST]
  ✓ PASS — Expected 'User not found' response for unregistered credentials.

Testing: Get Products List [GET]
  ✓ PASS — 200 OK with 34 products returned successfully.

Testing: Create Account [POST]
  ✗ FAIL — Response code 1 indicates email already exists.

  Endpoint                  Method Status   Verdict
  --------------------------------------------------
  Verify Login              POST   200      PASS
  Get Products List         GET    200      PASS
  Create Account            POST   200      FAIL

  Result: 2/3 passed
  Report saved to: reports/api_results.json
```

### Run UI Tester (opens real browser)

```bash
python agents/ui_tester.py
```

Runs three browser flows with `slow_mo=600ms` so you can watch every step. Screenshots are saved to `screenshots/`.

### Generate HTML Report

```bash
python agents/report_generator.py
```

Reads `reports/api_results.json` and `reports/ui_results.json`, asks Claude to write a bug summary, and opens `reports/test_report.html` in your browser automatically.

---

## Sample Output

### API Test Results (`reports/api_results.json`)

```json
[
  {
    "endpoint": "Verify Login",
    "method": "POST",
    "status_code": 200,
    "verdict": "PASS",
    "analysis": "PASS - Response correctly identified unregistered credentials."
  }
]
```

### HTML Report

The generated report includes:
- Stat cards: Total / Passed / Failed / Pass Rate
- Color-coded results table (green = PASS, red = FAIL)
- Claude-written bug summary with root cause and fix recommendations
- Timestamps for every test run

---

## What I Learned

Building this project pushed me across several disciplines at once:

**AI-driven testing**
The most interesting challenge was prompting Claude to act as a QA engineer rather than just a chatbot. Framing prompts around structured verdicts (`PASS`/`FAIL` + one sentence) made the output predictable enough to parse and store reliably.

**Playwright browser control**
I learned that `wait_for_load_state("networkidle")` fails on ad-heavy sites that keep background requests alive indefinitely. Switching to `"load"` + explicit `time.sleep()` pauses was the practical fix — a real-world tradeoff between correctness and reliability.

**Graceful degradation**
Each agent writes its own JSON report independently. The report generator works even when upstream agents haven't run yet, falling back to sample data. This decoupled design meant I could develop and demo each piece in isolation.

**API vs UI testing tradeoffs**
API tests are fast, deterministic, and easy to parse. UI tests are slower but catch visual and flow regressions that APIs can't. Running both and combining them in one report gives a more complete picture than either alone.

**Prompt engineering for QA**
Writing prompts that produce consistent, machine-readable output required more iteration than expected. The key insight: give Claude a strict output format rule (`start your response with exactly PASS or FAIL`) rather than asking it to "decide" freely.

---

## License

MIT
