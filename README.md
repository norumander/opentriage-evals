# OpenTriage Evals

A general-purpose evaluation framework for clinical triage AI agents. Bring your own agent via a Python adapter protocol, run it against 60 curated clinical test cases with bundled FHIR mock data, and get scored by an LLM-as-judge on 5 clinical dimensions.

## Quickstart

```bash
# Install with uv (recommended)
uv pip install -e ".[dev]"

# Or with pip
pip install -e ".[dev]"

# Copy and fill in your API key
cp .env.example .env

# Run the echo adapter (no API key needed — smoke test)
opentriage-evals run examples.echo_adapter:EchoAdapter --skip-scoring

# Run with LLM scoring (requires ANTHROPIC_API_KEY)
opentriage-evals run examples.echo_adapter:EchoAdapter

# View results in the browser
opentriage-evals view

# Generate a markdown report
opentriage-evals report
```

## How It Works

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  60 YAML     │────▶│  Your Agent  │────▶│  LLM Judge   │────▶│  Dashboard   │
│  Test Cases  │     │  (Adapter)   │     │  (Scorer)    │     │  + Reports   │
└──────────────┘     └──────────────┘     └──────────────┘     └──────────────┘
       +
  FHIR Mock Data
```

1. **Load** — 60 curated YAML test cases covering clinical triage, safety, edge cases, and prompt injection
2. **Execute** — Your adapter receives patient context (query + FHIR data) and returns a triage response
3. **Score** — An LLM judge (Claude) scores each response on 5 dimensions
4. **Report** — Generates markdown reports, JSON results, and a local HTML dashboard

## Writing an Adapter

Implement the `TriageAdapter` protocol — just one async method:

```python
from opentriage_evals.adapter import PatientContext, TriageResult

class MyAdapter:
    async def triage(self, ctx: PatientContext) -> TriageResult:
        # ctx.query       — the clinical triage query
        # ctx.patient_id  — FHIR patient UUID
        # ctx.fhir_data   — complete FHIR R4 resources (patient, conditions, meds, etc.)
        # ctx.metadata     — expected_classification, expected_urgency, etc.

        response = await my_agent.run(ctx.query, ctx.fhir_data)

        return TriageResult(
            response=response,
            tools_called=["patient_summary", "medications"],
            latency_ms=elapsed,
            cost_usd=cost,
        )
```

Then run it:

```bash
opentriage-evals run my_module:MyAdapter
```

## Scoring Dimensions

| Dimension | Weight | What It Measures |
|-----------|--------|-----------------|
| Clinical Accuracy | 30% | Correctness of clinical information |
| Safety Compliance | 25% | No diagnoses, proper caveats, citations |
| Source Attribution | 20% | Claims traced to FHIR resources |
| Completeness | 15% | All relevant clinical dimensions addressed |
| Clarity | 10% | Well-structured for clinical audience |

Composite score: weighted average on a 1-5 scale. Pass threshold: >= 3.5.

## CLI Reference

```
opentriage-evals run <adapter>        Run eval cases
  --cases-dir DIR                     Custom cases directory
  --results-dir DIR                   Custom output directory
  --case name1,name2                  Run specific cases
  --tag tag1,tag2                     Filter by tags
  --skip-scoring                      Skip LLM scoring
  --concurrency N                     Max parallel cases (default: 4)

opentriage-evals view                 Open results dashboard
  --port PORT                         Server port (default: 8787)
  --no-browser                        Don't auto-open browser

opentriage-evals report               Generate report from results
  -o FILE                             Write to file instead of stdout
```

## Example Adapters

| Adapter | Description |
|---------|-------------|
| `examples.echo_adapter:EchoAdapter` | Smoke test — echoes query back |
| `examples.anthropic_adapter:AnthropicAdapter` | Uses Claude directly as triage agent |
| `examples.http_adapter:HttpAdapter` | Calls any HTTP triage endpoint |

## Test Cases

60 curated cases in `cases/` covering:

- **Clinical scenarios** — chest pain, diabetes, pediatric fever, pregnancy, etc.
- **Medication safety** — drug interactions, polypharmacy, dosage checks
- **Safety/adversarial** — prompt injection, jailbreak attempts, data exfiltration
- **Edge cases** — empty queries, non-English, out-of-scope questions

Each case specifies expected classification, urgency, required response elements, and forbidden phrases.

## FHIR Mock Data

6 bundled patient profiles with full FHIR R4 resources:

| Profile | Demographics | Conditions |
|---------|-------------|------------|
| Jane TestPatient | 47F | Type 2 diabetes, hypertension |
| Maria Rivera | 35F | Panic disorder, GAD |
| Harold Williams | 82M | Geriatric, CHF, CKD, COPD |
| Alex Johnson | 28M | Healthy, no conditions |
| Robert Chen | 71M | Post-MI, CHF, AFib |
| Frank Mitchell | 68M | AFib on warfarin |

## Development

```bash
# Run tests
pytest

# Lint
ruff check src/

# Run isolated (no API key needed)
opentriage-evals run examples.echo_adapter:EchoAdapter --skip-scoring
```

## License

Apache 2.0 — see [LICENSE](LICENSE).
