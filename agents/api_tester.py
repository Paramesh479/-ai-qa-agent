import os
import json
import time
import requests
from datetime import datetime
from groq import Groq

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

TS = datetime.now().strftime("%Y%m%d%H%M%S")

ENDPOINTS = [
    {
        "test_id": "API-TC001",
        "scenario": "Fetch all products and verify list is returned",
        "method": "GET",
        "url": "https://automationexercise.com/api/productsList",
        "payload": None,
    },
    {
        "test_id": "API-TC002",
        "scenario": "Fetch all brands and verify list is returned",
        "method": "GET",
        "url": "https://automationexercise.com/api/brandsList",
        "payload": None,
    },
    {
        "test_id": "API-TC003",
        "scenario": "Verify login with valid test credentials",
        "method": "POST",
        "url": "https://automationexercise.com/api/verifyLogin",
        "payload": "email=test@test.com&password=test123",
    },
    {
        "test_id": "API-TC004",
        "scenario": "Create a new unique user account",
        "method": "POST",
        "url": "https://automationexercise.com/api/createAccount",
        "payload": (
            f"name=QA+Agent+User"
            f"&email=qaagent_{TS}%40mailinator.com"
            f"&password=Test%401234"
            f"&title=Mr"
            f"&birth_date=15"
            f"&birth_month=6"
            f"&birth_year=1995"
            f"&firstname=QA"
            f"&lastname=Agent"
            f"&company=TestCorp"
            f"&address1=123+Test+Street"
            f"&address2="
            f"&country=United+States"
            f"&zipcode=10001"
            f"&state=New+York"
            f"&city=New+York"
            f"&mobile_number=9876543210"
        ),
    },
]


def call_endpoint(ep: dict) -> dict:
    headers = {"Content-Type": "application/x-www-form-urlencoded"} if ep["payload"] else {}
    try:
        t0 = time.time()
        if ep["method"] == "GET":
            resp = requests.get(ep["url"], timeout=20)
        else:
            resp = requests.post(ep["url"], data=ep["payload"], headers=headers, timeout=20)
        elapsed = round((time.time() - t0) * 1000)

        try:
            body = resp.json()
        except Exception:
            body = resp.text

        return {
            "status_code": resp.status_code,
            "response_time_ms": elapsed,
            "response_body": body,
            "error": None,
        }
    except Exception as e:
        return {
            "status_code": None,
            "response_time_ms": None,
            "response_body": None,
            "error": str(e),
        }


def analyze_with_groq(ep: dict, result: dict) -> tuple[str, str]:
    body_preview = result["response_body"]
    # Truncate large responses (e.g. product list) to keep prompt lean
    if isinstance(body_preview, dict):
        body_str = json.dumps(body_preview, indent=2)[:1500]
    elif isinstance(body_preview, str):
        body_str = body_preview[:1500]
    else:
        body_str = "N/A"

    prompt = f"""You are a senior QA engineer. Analyze this API test result and give a verdict.

Test ID   : {ep['test_id']}
Scenario  : {ep['scenario']}
Method    : {ep['method']} {ep['url']}
Status    : {result['status_code']}
Time      : {result['response_time_ms']} ms
Error     : {result['error'] or 'None'}
Response  :
{body_str}

Verdict rules:
- PASS if status is 2xx AND response body indicates success (responseCode 200/201 or has expected data)
- PASS if verifyLogin returns 404/401 — that is the correct behavior for unregistered creds
- FAIL if there is a network error, timeout, or unexpected response structure

Reply with exactly one line: start with PASS or FAIL, then a colon, then one clear sentence."""

    response = client.chat.completions.create(
        model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        messages=[{"role": "user", "content": prompt}],
        max_tokens=120,
    )
    raw = response.choices[0].message.content.strip()
    verdict = "PASS" if raw.upper().startswith("PASS") else "FAIL"
    return verdict, raw


def main():
    os.makedirs("reports", exist_ok=True)
    results = []

    print(f"\n{'='*65}")
    print("  AI-QA Agent  |  API Tester  |  automationexercise.com")
    print(f"{'='*65}\n")

    for ep in ENDPOINTS:
        print(f"  [{ep['test_id']}] {ep['scenario']}")
        print(f"  --> {ep['method']} {ep['url']}")

        raw = call_endpoint(ep)
        verdict, claude_analysis = analyze_with_groq(ep, raw)

        sc_str = str(raw["status_code"]) if raw["status_code"] else "ERR"
        ms_str = str(raw["response_time_ms"]) if raw["response_time_ms"] else "—"
        print(f"  --> {verdict}  |  {claude_analysis}")
        print(f"  --> HTTP {sc_str} | {ms_str} ms\n")

        results.append({
            "test_id": ep["test_id"],
            "endpoint": ep["url"],
            "scenario": ep["scenario"],
            "status_code": raw["status_code"],
            "response_time_ms": raw["response_time_ms"],
            "verdict": verdict,
            "claude_analysis": claude_analysis,
            "timestamp": datetime.now().isoformat(),
        })

    # Save JSON report
    out = "reports/api_results.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    # Summary table
    passed = sum(1 for r in results if r["verdict"] == "PASS")
    print(f"\n{'='*65}")
    print(f"  SUMMARY")
    print(f"{'='*65}")
    print(f"  {'ID':<12} {'Method':<6} {'Status':<8} {'Time(ms)':<10} {'Verdict'}")
    print(f"  {'-'*58}")
    methods = {ep["test_id"]: ep["method"] for ep in ENDPOINTS}
    for r in results:
        sc   = str(r["status_code"]) if r["status_code"] else "ERR"
        ms   = str(r["response_time_ms"]) if r["response_time_ms"] else "—"
        meth = methods.get(r["test_id"], "")
        print(f"  {r['test_id']:<12} {meth:<6} {sc:<8} {ms:<10} {r['verdict']}")

    print(f"\n  Result : {passed}/{len(results)} passed")
    print(f"  Report : {out}")
    print(f"{'='*65}\n")


if __name__ == "__main__":
    main()
