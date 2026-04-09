# AI-QA Agent

### AI-powered end-to-end testing system using Groq + Llama 3.3 (free), Postman MCP and Playwright

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-Llama_3.3_70B-F55036?style=flat-square&logo=groq&logoColor=white)
![Playwright](https://img.shields.io/badge/Playwright-Browser_Automation-2EAD33?style=flat-square&logo=playwright&logoColor=white)
![Postman](https://img.shields.io/badge/Postman-API_Testing-FF6C37?style=flat-square&logo=postman&logoColor=white)
![GitHub](https://img.shields.io/badge/GitHub-Repo-181717?style=flat-square&logo=github&logoColor=white)

---

## Description

AI-QA Agent is a fully autonomous quality assurance system that uses Groq's free Llama 3.3 70B model as its reasoning engine to plan, execute, and analyse tests against live web applications — without writing a single test script manually. It combines the Groq SDK (free API, no credit card needed), Postman MCP for API-layer testing, and Playwright MCP for browser-level UI automation. Given a plain-English requirement, the system generates structured test cases, fires real HTTP requests against REST APIs, controls a Chromium browser to simulate user flows, captures screenshots at every step, and produces a professional HTML report with AI-written bug summaries — all in one pipeline.

---

## Architecture

```
You (plain-English goal)
        │
        ▼
  Groq AI — Llama 3.3 70B (brain, free)
  ┌─────────────────────────────────────────────┐
  │  Understands requirements, writes verdicts, │
  │  analyses failures, generates bug reports   │
  └──────────────┬──────────────────────────────┘
                 │
        MCP Servers (bridge)
        ┌────────┴────────┐
        ▼                 ▼
  Postman MCP        Playwright MCP
  (API Tests)        (UI Tests)
  │                  │
  │  REST endpoints  │  Real Chromium browser
  │  Status codes    │  Login / Cart / Products
  │  Response times  │  Screenshots per step
  └────────┬─────────┘
           ▼
      Reports
  ┌─────────────────┐
  │  JSON results   │
  │  HTML report    │
  │  Bug cards      │
  │  Pass/fail rate │
  └─────────────────┘
```

---

## Project Structure

```
ai-qa-agent/
│
├── agents/
│   ├── test_generator.py     # Agent 1 — generates test cases from plain-English requirements
│   ├── api_tester.py         # Agent 2 — hits live REST APIs, Claude gives PASS/FAIL verdict
│   ├── ui_tester.py          # Agent 3 — Playwright browser automation + screenshots
│   └── report_generator.py  # Agent 4 — reads results, calls Claude, renders HTML report
│
├── reports/
│   ├── api_results.json      # API test results (auto-generated)
│   ├── ui_results.json       # UI test results (auto-generated)
│   └── test_report.html      # Final professional HTML report
│
├── screenshots/
│   ├── ui_tc001_login_valid.png
│   ├── ui_tc002_login_invalid.png
│   ├── ui_tc003_products.png
│   └── ui_tc004_cart.png
│
├── prompts/                  # Reusable Claude prompt templates
├── config/
│   └── mcp_config.json       # MCP server configuration (Postman + Playwright)
│
├── .env                      # API keys — never committed
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Setup

### Step 1 — Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/ai-qa-agent.git
cd ai-qa-agent
```

### Step 2 — Install Python dependencies

```bash
pip install -r requirements.txt
```

### Step 3 — Install Playwright browser

```bash
playwright install chromium
```

### Step 4 — Add your API key to `.env`

Create a `.env` file in the project root:

```env
GROQ_API_KEY=gsk_your-key-here
GROQ_MODEL=llama-3.3-70b-versatile
AE_EMAIL=your-email@example.com
AE_PASSWORD=YourPassword
```

> Get your **free** Groq API key at [console.groq.com](https://console.groq.com) — no credit card required

### Step 5 — Run the agents (in order)

```bash
python agents/api_tester.py
python agents/ui_tester.py
python agents/report_generator.py
```

---

## How to Run

### Agent 1 — Test Generator
Generates structured test cases from a plain-English feature requirement using Claude AI.

```bash
python agents/test_generator.py
```

Output: `reports/test_cases.json`

---

### Agent 2 — API Tester
Tests 4 live REST endpoints on automationexercise.com. Claude analyses each response and returns a PASS/FAIL verdict with reasoning.

```bash
python agents/api_tester.py
```

Output: `reports/api_results.json`

Endpoints tested:
| Test ID   | Method | Endpoint                        |
|-----------|--------|---------------------------------|
| API-TC001 | GET    | /api/productsList               |
| API-TC002 | GET    | /api/brandsList                 |
| API-TC003 | POST   | /api/verifyLogin                |
| API-TC004 | POST   | /api/createAccount              |

---

### Agent 3 — UI Tester
Opens a real Chromium browser (visible, `slow_mo=500ms`) and runs 4 user flows. Takes a screenshot after each step.

```bash
python agents/ui_tester.py
```

Output: `reports/ui_results.json` + `screenshots/ui_tc00*.png`

Flows tested:
| Test ID   | Flow     | Scenario                              |
|-----------|----------|---------------------------------------|
| UI-TC001  | Login    | Valid credentials — expect redirect   |
| UI-TC002  | Login    | Wrong password — expect error message |
| UI-TC003  | Products | Page loads with 34 product cards      |
| UI-TC004  | Cart     | Add to cart — modal confirmation      |

---

### Agent 4 — Report Generator
Reads both JSON result files, sends failures to Claude for structured bug analysis, and renders a professional HTML report.

```bash
python agents/report_generator.py
```

Output: `reports/test_report.html` (opens automatically in browser)

---

## Sample Output

### Terminal Summary

```
=================================================================
  AI-QA Agent  |  Report Generator
=================================================================

  API tests : 4 loaded (real)
  UI tests  : 4 loaded (real)
  Failures  : 1

  Test ID        Suite  Verdict
  ----------------------------------------
  API-TC001      API    PASS
  API-TC002      API    PASS
  API-TC003      API    PASS
  API-TC004      API    FAIL
  UI-TC001       UI     PASS
  UI-TC002       UI     PASS
  UI-TC003       UI     PASS
  UI-TC004       UI     PASS

  Result  : 7/8 passed  |  1 failed  |  88% pass rate
  Report  : reports/test_report.html
=================================================================
```

### HTML Report Preview

The generated report includes:
- Stat cards: **8 Total / 7 Passed / 1 Failed / 88% Pass Rate**
- Green progress bar at 88%
- API table with response times (red highlight if > 400 ms)
- UI table with screenshot filenames per test
- Claude-written bug card with severity, priority, root cause, and fix suggestion
- Footer: **Paramesh — SIRPI Products and Services**

---

## Key Features

- **Auto-generates test cases** from plain-English requirements using Claude AI — no manual scripting needed
- **Tests real REST APIs** — fires live HTTP requests, validates status codes, response structure, and timing
- **Controls a real browser** via Playwright — runs login, navigation, cart, and error-state flows with screenshots
- **Claude AI analyses every failure** — produces structured bug reports with title, severity, priority, root cause hypothesis, and suggested fix
- **Graceful degradation** — all agents fall back to static analysis if the Anthropic API key is unavailable or credits are exhausted
- **Professional HTML report** — colour-coded pass/fail table, animated progress bar, full bug cards, ready to host on GitHub Pages

---

## Resume Bullet

> **Built an end-to-end AI-powered QA automation system** using free AI via Groq API (Llama 3.3 70B) + MCP (Postman MCP + Playwright MCP) that autonomously generates test cases from plain-English requirements, executes live API and browser UI tests against a real web application, and produces professional HTML reports with AI-written bug analysis — achieving 88% pass rate on automationexercise.com across 8 test cases with zero manual test scripting and zero API cost.

---

## License

MIT — built by **Paramesh**, SIRPI Products and Services.
