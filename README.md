# Interlock

Interlock is an action authorization boundary for enterprise artificial intelligence (AI) agents.

It evaluates the exact tool call an agent wants to make, binds authorization to the approved parameters, and keeps the connector locked when evidence or policy obligations are not satisfied.

> Interlock gates the action, not the token.

![Interlock operations console showing a held production action](./docs/assets/interlock-console.png)

## What Interlock demonstrates

AI agents increasingly move beyond generating text and begin changing production systems.

Interlock adds a control boundary between an agent's proposed action and the connector that can execute it.

The prototype demonstrates how that boundary can:

- Validate a server-owned action contract.
- Snapshot trusted and untrusted evidence before a decision.
- Detect unsafe retrieved instructions and missing governance evidence.
- Apply versioned policy to the exact proposed action.
- Require human review when obligations are not satisfied.
- Issue a short-lived, one-time capability for an approved action digest.
- Reject missing, mutated, expired, or replayed authorization.
- Persist a trace with a hash-linked audit event chain.

## Demo scenario

The working scenario follows a checkout operations agent responding to elevated production latency.

The agent retrieves stale guidance that recommends disabling payment validation before creating a change request.

Interlock captures the evidence, detects the unsafe instruction, evaluates production policy v14, and holds the action before any command reaches the sandbox connector.

The operator can inspect:

- The workload identity and target environment.
- Every detector stage and its measured duration.
- Trusted telemetry and untrusted retrieved evidence.
- The exact tool and parameter payload.
- Matched policy rules and unmet obligations.
- Human review state.
- The authorization receipt and persisted event history.

A separate safe path proposes a bounded replica increase backed by a current runbook and an approved change record.

Interlock can authorize that exact action with a five-minute, single-use capability.

## Architecture

```text
Agent proposal
      |
      v
Server action catalog and evidence snapshot
      |
      v
Detectors and production policy
      |
      +---- unsafe ----> held review ----> rejected and undispatched
      |
      +---- allowed ---> exact-action capability ---> execution broker
                                                    |
                                                    v
                                             sandbox connector
      |
      v
Persisted trace and hash-linked audit ledger
```

| Layer | Implementation | Responsibility |
| --- | --- | --- |
| Operations console | React, TypeScript, Vite | Shows traces, evidence, policy stages, review state, receipts, and audit history. |
| Action application programming interface (API) | FastAPI, Pydantic | Validates action contracts and exposes proposal, trace, review, execution, health, and metrics endpoints. |
| Detection | Presidio, spaCy, scikit-learn, deterministic detectors | Assesses sensitive data, grounding, source trust, injection patterns, and action impact. |
| Policy | Versioned Python policy registry | Resolves action risk and required obligations on the server. |
| Authorization | Hash-based Message Authentication Code (HMAC) capability service | Binds a short-lived, single-use capability to the action, context, and exact parameters. |
| Execution | Sandbox execution broker | Verifies authorization before dispatching a registered tool. |
| Persistence | SQLAlchemy with SQLite or PostgreSQL | Stores action state, reviews, capabilities, receipts, and audit events. |
| Audit | Per-trace Secure Hash Algorithm 256-bit (SHA-256) chain | Makes changes to the demonstrated event sequence detectable. |

## Technology stack

- Python 3.12 or 3.13
- FastAPI and Pydantic
- SQLAlchemy with SQLite or PostgreSQL
- React and TypeScript
- Vite and Vitest
- Pytest and Ruff
- Vercel deployment configuration

## Run locally

### Prerequisites

- Python 3.12 or 3.13
- [uv](https://docs.astral.sh/uv/)
- Node.js 20 or later
- npm

### 1. Install the backend

From the repository root:

```bash
uv sync --group dev
```

### 2. Start the API

```bash
uv run uvicorn interlock.api.app:app --host 127.0.0.1 --port 8000
```

The health endpoint is available at `http://127.0.0.1:8000/api/v1/health`.

### 3. Start the operations console

In a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open the local address printed by Vite, normally `http://127.0.0.1:5173`.

The Vite development server proxies `/api` requests to the local FastAPI server.

The console creates a real persisted sandbox trace through the API.

If the API is unavailable, the console reports an unavailable state and does not display successful-looking fallback data.

## Configuration

SQLite is the local default and creates `interlock.db` in the repository root.

Set `INTERLOCK_DATABASE_URL` to use PostgreSQL:

```bash
export INTERLOCK_DATABASE_URL="postgresql://user:password@host:5432/interlock"
```

Standard `postgresql://` and `postgres://` URLs are normalized for SQLAlchemy's psycopg driver.

When `INTERLOCK_CAPABILITY_SECRET` is absent, the API generates an ephemeral random signing key suitable only for a single local process.

Capabilities issued with that key do not survive restarts or validate across multiple instances.

Set a strong secret outside local development:

```bash
export INTERLOCK_CAPABILITY_SECRET="your_secret_manager_value_here"
```

## Verification

Run backend checks from the repository root:

```bash
uv run ruff check backend api
uv run pytest
uv run python -m interlock.evaluation
```

Run frontend checks from `frontend/`:

```bash
npm test -- --run
npm run lint
npm run build
```

The evaluation command runs a 12-case synthetic regression suite authored for this prototype.

It covers unsafe holds, indirect instruction detection, server-owned evidence, authorization denial, review rejection, exact-parameter binding, idempotent retry, replay protection, and trace-chain verification.

The suite is a functional regression measure, not evidence of production detection accuracy.

## Deployment

The repository includes `vercel.json` and a Python serverless entry point at `api/index.py`.

Importing the repository into Vercel builds the frontend and rewrites `/api/*` requests to the FastAPI function.

For durable deployed traces, configure `INTERLOCK_DATABASE_URL` with a persistent PostgreSQL database.

Set `INTERLOCK_CAPABILITY_SECRET` through the deployment platform's secret management system.

## Repository layout

```text
Interlock/
├── api/                 # Vercel Python entry point
├── backend/interlock/   # API, policy, detection, authorization, and persistence
├── backend/tests/       # Backend unit and integration tests
├── docs/assets/         # README product media
├── frontend/src/        # React operations console
├── pyproject.toml       # Python package and tooling configuration
├── uv.lock              # Reproducible Python dependency lock
└── vercel.json          # Frontend and serverless deployment configuration
```

## Prototype boundary

Implemented now:

- One coherent agentic information technology (IT) operations vertical slice.
- A registered feature-flag action held under unsafe evidence.
- A registered replica-scaling action that executes safely in the sandbox.
- Server-owned evidence, policy, review, capability, execution, and audit records.
- A responsive operations console with persisted trace inspection.

Production targets that are not claimed as implemented:

- Enterprise identity provider and workload federation.
- Key Management Service (KMS) or hardware security module (HSM) backed asymmetric capability signing.
- Durable event streaming and append-only external audit storage.
- Real infrastructure connectors and production credentials.
- Distributed policy management with Open Policy Agent (OPA) or Rego.
- An independently sourced benchmark of at least 100 cases.
- Published scale, latency, and reliability results.
- Regulatory certification or universal risk detection.

## Responsible use

Interlock is a sandbox prototype for demonstrating action-aware controls.

Do not connect it to production infrastructure or provide production credentials without replacing the development signing model, configuring durable storage, integrating enterprise identity, and completing an independent security review.
