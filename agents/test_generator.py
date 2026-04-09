import os
import json
from pathlib import Path
from groq import Groq

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
REPORTS = Path("reports")

FEATURE = """
Login feature on automationexercise.com:
- Users can log in with email and password
- Invalid credentials show an error message
- Successful login redirects to the home page
- Users can log out after logging in
"""


def generate_tests(feature: str) -> list:
    prompt = f"""You are a senior QA engineer. Given this feature requirement, generate test cases as a JSON array.

Feature:
{feature}

Return ONLY a valid JSON array (no markdown, no explanation) where each item has:
{{
  "test_id": "TC001",
  "title": "short test title",
  "type": "positive | negative | edge",
  "steps": ["step 1", "step 2"],
  "expected_result": "what should happen",
  "priority": "High | Medium | Low"
}}

Generate 6 test cases covering happy path, invalid inputs, and edge cases."""

    response = client.chat.completions.create(
        model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        messages=[{"role": "user", "content": prompt}],
        max_tokens=2000,
    )
    text = response.choices[0].message.content.strip()

    # Strip markdown fences if present
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
        text = text.strip()

    return json.loads(text)


def main():
    REPORTS.mkdir(exist_ok=True)

    print(f"\n{'='*65}")
    print("  AI-QA Agent  |  Test Generator  |  Groq + Llama 3.3")
    print(f"{'='*65}\n")
    print("  Feature: Login on automationexercise.com")
    print("  Asking Groq to generate test cases...\n")

    test_cases = generate_tests(FEATURE)

    out = REPORTS / "test_cases.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(test_cases, f, indent=2)

    print(f"  Generated {len(test_cases)} test cases:\n")
    for tc in test_cases:
        icon = "+" if tc.get("type") == "positive" else "-"
        print(f"  [{icon}] {tc['test_id']} | {tc['priority']:<6} | {tc['title']}")

    print(f"\n  Saved to: {out}")
    print(f"{'='*65}\n")


if __name__ == "__main__":
    main()
