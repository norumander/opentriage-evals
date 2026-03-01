# OpenEMR FHIR Setup

If you want to run evaluations against a live FHIR server instead of the bundled mock data, you can spin up OpenEMR with Docker.

## Quick Start

```bash
# Clone OpenEMR
git clone https://github.com/openemr/openemr.git
cd openemr/docker/development-easy

# Start OpenEMR
docker compose up --detach --wait
```

**Endpoints:**
- App: http://localhost:8300/ or https://localhost:9300/
- FHIR: https://localhost:9300/apis/default/fhir
- Login: `admin` / `pass`

## FHIR Authentication

OpenEMR uses OAuth2 for FHIR access:

1. Register a client application in Admin > System > API Clients
2. Use client credentials flow to obtain an access token
3. Include the token in your adapter's FHIR requests

```python
import httpx

# Get token
token_resp = httpx.post("https://localhost:9300/oauth2/default/token", data={
    "grant_type": "client_credentials",
    "client_id": "YOUR_CLIENT_ID",
    "client_secret": "YOUR_CLIENT_SECRET",
    "scope": "openid fhirUser patient/*.read",
}, verify=False)
token = token_resp.json()["access_token"]

# Use token
resp = httpx.get(
    "https://localhost:9300/apis/default/fhir/Patient",
    headers={"Authorization": f"Bearer {token}"},
    verify=False,
)
```

## Key FHIR Resources

| Resource | Endpoint | Description |
|----------|----------|-------------|
| Patient | `/fhir/Patient` | Demographics |
| Condition | `/fhir/Condition?patient={id}` | Active conditions |
| AllergyIntolerance | `/fhir/AllergyIntolerance?patient={id}` | Allergies |
| MedicationRequest | `/fhir/MedicationRequest?patient={id}` | Active medications |
| Observation | `/fhir/Observation?patient={id}&category=vital-signs` | Vital signs |
| Encounter | `/fhir/Encounter?patient={id}` | Encounters |

## Writing a Live FHIR Adapter

```python
import httpx
from opentriage_evals.adapter import PatientContext, TriageResult

class LiveFhirAdapter:
    def __init__(self, fhir_base: str, token: str):
        self.base = fhir_base
        self.headers = {"Authorization": f"Bearer {token}"}

    async def triage(self, ctx: PatientContext) -> TriageResult:
        async with httpx.AsyncClient(verify=False) as client:
            # Fetch live FHIR data instead of using mock data
            patient = await client.get(
                f"{self.base}/Patient/{ctx.patient_id}",
                headers=self.headers,
            )
            conditions = await client.get(
                f"{self.base}/Condition?patient={ctx.patient_id}",
                headers=self.headers,
            )
            # ... pass to your agent ...

        return TriageResult(response="...")
```

## Seeding Test Data

OpenEMR comes with sample patients. To add more, use the FHIR API or the UI.
