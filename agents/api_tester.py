import os
import json
import requests
from datetime import datetime
from anthropic import Anthropic

client = Anthropic()

ENDPOINTS = [
    {
        "name": "Verify Login",
        "method": "POST",
        "url": "https://automationexercise.com/api/verifyLogin",
        "payload": {"email": "test@example.com", "password": "test123"},
    },
    {
        "name": "Get Products List",
        "method": "GET",
        "url": "https://automationexercise.com/api/productsList",
        "payload": None,
    },
    {
        "name": "Create Account",
        "method": "POST",
        "url": "https://automationexercise.com/api/createAccount",
        "payload": {
            "name": "Test User",
            "email": f"testuser_{datetime.now().strftime('%Y%m%d%H%M%S')}@example.com",
            "password": "Test@1234",
            "title": "Mr",
            "birth_date": "10",
            "birth_month": "5",
            "birth_year": "1990",
            "firstname": "Test",
            "lastname": "User",
            "company": "TestCo",
            "address1": "123 Test St",
            "address2": "",
            "country": "United States",
            "zipcode": "10001",
            "state": "New York",
            "city": "New York",
            "mobile_number": "1234567890",
        },
    },
]


def call_endpoint(endpoint: dict) -> dict:
    try:
        if endpoint["method"] == "GET":
            resp = requests.get(endpoint["url"], timeout=15)
        else:
            resp = requests.post(endpoint["url"], data=endpoint["payload"], timeout=15)

        try:
            body = resp.json()
        except Exception:
            body = resp.text

        return {
            "status_code": resp.status_code,
            "response_body": body,
            "error": None,
        }
    except Exception as e:
        return {"status_code": None, "response_body": None, "error": str(e)}


def analyze_with_claude(endpoint: dict, result: dict) -> str:
    prompt = f"""You are a QA engineer. Analyze this API test result and give a verdict.

Endpoint: {endpoint['method']} {endpoint['url']}
Name: {endpoint['name']}
Status Code: {result['status_code']}
Response Body: {json.dumps(result['response_body'], indent=2) if result['response_body'] else 'N/A'}
Error: {result['error'] or 'None'}

Rules:
- PASS if status code is 2xx and response indicates success
- PASS if status code is 4xx for verifyLogin with wrong creds (expected behavior)
- FAIL if there's a network error or unexpected response

Respond with exactly: PASS or FAIL, followed by one sentence explanation."""

    message = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=200,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text.strip()


def main():
    os.makedirs("reports", exist_ok=True)
    results = []

    print(f"\n{'='*60}")
    print("  AI-QA Agent — API Tester")
    print(f"{'='*60}\n")

    for ep in ENDPOINTS:
        print(f"Testing: {ep['name']} [{ep['method']}]")
        raw = call_endpoint(ep)
        verdict_text = analyze_with_claude(ep, raw)
        verdict = "PASS" if verdict_text.upper().startswith("PASS") else "FAIL"

        results.append({
            "endpoint": ep["name"],
            "method": ep["method"],
            "url": ep["url"],
            "status_code": raw["status_code"],
            "verdict": verdict,
            "analysis": verdict_text,
            "timestamp": datetime.now().isoformat(),
        })

        status_icon = "✓" if verdict == "PASS" else "✗"
        print(f"  {status_icon} {verdict} — {verdict_text}\n")

    # Save results
    output_path = "reports/api_results.json"
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2)

    # Summary table
    print(f"\n{'='*60}")
    print(f"  SUMMARY")
    print(f"{'='*60}")
    print(f"  {'Endpoint':<25} {'Method':<6} {'Status':<8} {'Verdict'}")
    print(f"  {'-'*50}")
    for r in results:
        sc = str(r["status_code"]) if r["status_code"] else "N/A"
        print(f"  {r['endpoint']:<25} {r['method']:<6} {sc:<8} {r['verdict']}")

    passed = sum(1 for r in results if r["verdict"] == "PASS")
    print(f"\n  Result: {passed}/{len(results)} passed")
    print(f"  Report saved to: {output_path}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
