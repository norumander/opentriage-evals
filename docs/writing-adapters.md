# Writing Adapters

An adapter is a Python class that implements the `TriageAdapter` protocol. It bridges the eval framework to your triage agent.

## The Protocol

```python
from opentriage_evals.adapter import PatientContext, TriageResult

class MyAdapter:
    async def triage(self, ctx: PatientContext) -> TriageResult:
        ...
```

That's it — one async method. No base class to inherit from.

## PatientContext

The `ctx` argument provides everything your agent needs:

| Field | Type | Description |
|-------|------|-------------|
| `ctx.case_name` | `str` | Test case identifier (e.g. `chest_pain_triage`) |
| `ctx.query` | `str` | The clinical triage query |
| `ctx.patient_id` | `str` | FHIR patient UUID |
| `ctx.fhir_data` | `dict` | Complete FHIR R4 resources |
| `ctx.metadata` | `dict` | Case metadata (expected_classification, etc.) |

### FHIR Data Structure

`ctx.fhir_data` contains these keys, each a FHIR R4 resource or Bundle:

- `patient` — Patient resource
- `conditions` — Bundle of active Conditions
- `allergies` — Bundle of AllergyIntolerance resources
- `medications` — Bundle of active MedicationRequests
- `vitals` — Bundle of Observation vital signs
- `encounters` — Bundle of recent Encounters
- `practitioners` — Bundle of Practitioners
- `appointments` — Bundle of upcoming Appointments

## TriageResult

Return a `TriageResult` with your agent's output:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `response` | `str` | Yes | The triage response text |
| `tools_called` | `list[str]` | No | Tool names for accuracy metrics |
| `latency_ms` | `float` | No | Wall-clock time (auto-measured if omitted) |
| `cost_usd` | `float` | No | Estimated cost per query |
| `metadata` | `dict` | No | Any additional data |

## Examples

### Minimal adapter

```python
class MinimalAdapter:
    async def triage(self, ctx):
        return TriageResult(response="Needs clinical review.")
```

### HTTP adapter

```python
import httpx
from opentriage_evals.adapter import PatientContext, TriageResult

class MyHttpAdapter:
    def __init__(self):
        self.url = "http://localhost:8080/triage"

    async def triage(self, ctx: PatientContext) -> TriageResult:
        async with httpx.AsyncClient() as client:
            resp = await client.post(self.url, json={
                "query": ctx.query,
                "patient_id": ctx.patient_id,
            })
            data = resp.json()
        return TriageResult(response=data["response"])
```

### With initialization

```python
class StatefulAdapter:
    def __init__(self, model="claude-sonnet-4-20250514"):
        self.model = model
        self.client = anthropic.AsyncAnthropic()

    async def triage(self, ctx: PatientContext) -> TriageResult:
        ...
```

The adapter is instantiated once and reused for all cases. Put setup logic in `__init__`.

## Running Your Adapter

```bash
# From the repo root
opentriage-evals run my_module:MyAdapter

# From anywhere (with installed package)
opentriage-evals run my_package.adapters:ProductionAdapter
```

The module path is relative to the current directory or any directory in `sys.path`.
