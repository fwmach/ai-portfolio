"""
Fund factsheet summariser (OpenAI)
Usage:  python factsheet_summariser_openai.py path/to/factsheet.pdf [--out summary.json]
Needs:  pip install openai python-dotenv
        .env file containing OPENAI_API_KEY=sk-...
"""
import argparse
import base64
import json
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI()  # reads OPENAI_API_KEY from env

MODEL = "gpt-5-mini"  # cheap + fast; swap for a larger model to compare quality

SYSTEM_PROMPT = """You are an investment research analyst at an Australian wealth manager.
Extract facts from the fund factsheet provided. Rules:
- Use ONLY information in the document. Never infer or estimate.
- If a field is not stated, return null. Do not guess.
- Returns are percentages as numbers (e.g. 7.2 not "7.2%").
- Fees in % p.a. FUM in AUD millions.
- analyst_summary: 3 sentences max, neutral tone, no recommendations."""

# The JSON schema IS your fixed template. strict=True guarantees the output matches it.
# Strict mode rules: every property listed in "required", additionalProperties false,
# and "optional" fields expressed as nullable types instead.
def nullable(t):
    return {"type": [t, "null"]}

FUND_SCHEMA = {
    "type": "object",
    "properties": {
        "fund_name": {"type": "string"},
        "manager": nullable("string"),
        "apir_code": nullable("string"),
        "asset_class": nullable("string"),
        "investment_objective": nullable("string"),
        "benchmark": nullable("string"),
        "inception_date": nullable("string"),
        "as_at_date": nullable("string"),
        "fum_aud_m": nullable("number"),
        "management_fee_pct": nullable("number"),
        "performance_fee": nullable("string"),
        "returns_pct": {
            "type": "object",
            "properties": {
                "1y": nullable("number"),
                "3y_pa": nullable("number"),
                "5y_pa": nullable("number"),
                "since_inception_pa": nullable("number"),
            },
            "required": ["1y", "3y_pa", "5y_pa", "since_inception_pa"],
            "additionalProperties": False,
        },
        "top_holdings": {"type": "array", "items": {"type": "string"}},
        "key_risks": {"type": "array", "items": {"type": "string"}},
        "analyst_summary": {"type": "string"},
    },
    "additionalProperties": False,
}
FUND_SCHEMA["required"] = list(FUND_SCHEMA["properties"].keys())


def load_document(path: Path) -> dict:
    """PDF goes in as a native file input; anything else as plain text."""
    if path.suffix.lower() == ".pdf":
        data = base64.standard_b64encode(path.read_bytes()).decode()
        return {
            "type": "input_file",
            "filename": path.name,
            "file_data": f"data:application/pdf;base64,{data}",
        }
    return {"type": "input_text", "text": path.read_text(encoding="utf-8")}


def summarise(path: Path) -> dict:
    response = client.responses.create(
        model=MODEL,
        instructions=SYSTEM_PROMPT,
        input=[{
            "role": "user",
            "content": [load_document(path), {"type": "input_text", "text": "Summarise this factsheet."}],
        }],
        text={"format": {
            "type": "json_schema",
            "name": "fund_summary",
            "schema": FUND_SCHEMA,
            "strict": True,
        }},
    )
    print(f"Tokens in/out: {response.usage.input_tokens}/{response.usage.output_tokens}")
    return json.loads(response.output_text)


def main():
    parser = argparse.ArgumentParser(description="Summarise a fund factsheet to JSON.")
    parser.add_argument("file", type=Path)
    parser.add_argument("--out", type=Path, help="Optional output .json path")
    args = parser.parse_args()

    summary = summarise(args.file)
    output = json.dumps(summary, indent=2, ensure_ascii=False)
    print(output)
    if args.out:
        args.out.write_text(output)
        print(f"Saved to {args.out}")


if __name__ == "__main__":
    main()
