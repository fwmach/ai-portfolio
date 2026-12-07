# 01 – Fund Factsheet Summariser

> Turn a fund factsheet PDF into a fixed-template JSON summary in under a minute, for a fraction of a cent.

## Problem
In investment governance, analysts repeatedly pull the same fields out of fund factsheets — fees, FUM, returns, benchmark, top holdings, risks — to feed approved product list (APL) reviews and investment committee packs. It's manual, slow, and easy to mis-key.

## Solution
A Python command-line tool that sends a factsheet PDF to the OpenAI API and returns a **fixed-template JSON summary**.

Design choices driven by governance use:
- **Strict JSON schema** — every output has the same fields in the same shape, so results can be compared, stored or loaded into a spreadsheet.
- **No guessing** — if a field isn't in the document, it comes back as `null`. In governance work a blank is safer than a wrong number.
- **Neutral summary** — 3 sentences max, no recommendations.

## How it works
```
factsheet.pdf ──► base64 ──► OpenAI Responses API (gpt-5-mini)
                              + system prompt (extraction rules)
                              + strict JSON schema (the template)
                         ──► validated JSON ──► outputs/*.json
```

## What it demonstrates
- OpenAI Responses API with native PDF input
- System prompt design for factual extraction
- Structured output via strict JSON schema (`strict: true`)
- Secure key handling (`.env` + `.gitignore`)
- Token usage tracking for cost awareness

## Run it
```bash
python3 -m venv venv && source venv/bin/activate
pip install openai python-dotenv
# create a .env file containing: OPENAI_API_KEY=sk-...
python factsheet_summariser.py samples/your_factsheet.pdf --out outputs/your_factsheet.json
```
Factsheet PDFs are not included (publisher copyright). Download any public factsheet into `samples/`.

## Sample output (trimmed)
Arrowstreet Global Equity Fund, factsheet as at 31 Oct 2026:
```json
{
  "fund_name": "Arrowstreet Global Equity Fund",
  "apir_code": "MAQ0464AU",
  "asset_class": null,
  "benchmark": "MSCI All Country World ex Australia Index, in $A unhedged with net dividends reinvested",
  "inception_date": "18 December 2006",
  "fum_aud_m": 12282.3,
  "management_fee_pct": 1.28,
  "performance_fee": null,
  "returns_pct": { "1y": 13.64, "3y_pa": 21.48, "5y_pa": 15.55, "since_inception_pa": 11.08 },
  "key_risks": ["Past performance is not a reliable indicator of future performance.", "..."]
}
```
Tokens: ~5.8k in / ~1.8k out per factsheet.

## Evaluation (v1)
Tested on 2 public factsheets as at 31 Oct 2026 — one passive (Vanguard International Shares Index Fund) and one active quant (Arrowstreet Global Equity Fund, Macquarie Professional Series) — and checked field by field against the source PDFs.

| Field | Vanguard | Arrowstreet | Notes |
|---|---|---|---|
| Fund name / APIR / manager | ✅ | ✅ | |
| Inception / as-at date | ✅ | ✅ | |
| Benchmark | ✅ | ✅ | |
| Management fee | ✅ 0.18% | ✅ 1.28% | Correctly took the headline management fee, not total costs |
| Performance fee | — | ✅ null | Not stated on factsheet, so null is correct |
| FUM | ⚠️ | ✅ $12,282.3m | Vanguard shows total fund ($59,479.0m) *and* wholesale class ($33,261.9m) — schema doesn't say which |
| Returns | ⚠️ | ✅ net | Arrowstreet: correctly used net, not gross. Vanguard shows gross and "fund total" (net) — schema doesn't specify basis |
| Top holdings | ✅ | ✅ | |
| Asset class | — | ❌ null | Obviously global equities from the benchmark, but the "never infer" rule blocked it |
| Key risks | ✅ | ❌ | Vanguard: picked up genuine unhedged currency risk. Arrowstreet has no risk section, so the model filled the field with legal disclaimers |
| Analyst summary | ✅ | ❌ | Arrowstreet summary says the fund is **overweight North America (62.98%)** — it's actually **underweight** (benchmark 68.67%). The IT overweight claim was correct (37.73% vs 31.60%) |

**Result:** structured fields were accurate wherever the factsheet was unambiguous. Every error came from one of three sources: an ambiguous schema, a field the document couldn't fill, or a free-text comparison.

**Issues found in v1**
1. **Summary mis-stated an active position** — called a 5.7-point underweight an overweight. In an IC pack this is a material error.
2. **Ambiguous schema fields** — no `returns_basis` (net/gross) and no FUM level (fund vs share class). Arrowstreet came out right, but by luck, not design.
3. **Fields the document can't fill get filled anyway** — with no risk section, the model returned disclaimers instead of an empty list.
4. **Over-strict inference rule** — asset class returned `null` even when the benchmark makes it obvious.

## What I learned
- **The schema is the spec.** Every ambiguity in the schema became an ambiguity in the output. "Returns" and "FUM" each mean two different things on a real factsheet, so the field definitions need to be as precise as a data dictionary.
- **Extract with the LLM, calculate with code.** Pulling stated facts was reliable. The one material error came from asking the model to *compare* numbers in prose. Over/underweights should be computed in Python from extracted fund and benchmark weights, not written by the model.
- **A field invites an answer.** If you ask for key risks and the document has none, the model will find something. Fields should only ask for what the document actually contains, or explicitly allow an empty result.
- **Strictness has a cost.** "Never infer" stopped hallucinations but also blocked an obvious asset class. The right rule is narrower: infer only from named evidence in the document (e.g. the benchmark), and say so.
- **Cost and speed are a non-issue at this scale.** ~7.5k tokens and 30–60 seconds per factsheet, a fraction of a cent each — the constraint is accuracy and review, not price.

## Next steps
- [ ] v2 schema: `returns_basis` (net/gross), `fum_level` (fund/class), sector and region weights for fund and benchmark
- [ ] Compute active weights in Python and generate the summary from computed numbers
- [ ] Allow asset class inference from the benchmark only; allow empty `key_risks`
- [ ] Re-run v1 vs v2 on the same factsheets and expand to 5+
- [ ] Compare gpt-5-mini vs a larger model on cost vs accuracy
- [ ] Batch a whole folder and export to Excel
