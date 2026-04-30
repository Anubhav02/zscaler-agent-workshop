# Zscaler Security Alert Triage Agent

A workshop demonstrating how to build, evaluate, and optimize a security alert triage agent using Databricks Apps, LangGraph, and MLflow.

## Architecture

```
MLflow Prompt Registry          Databricks App
┌──────────────────────┐       ┌──────────────────────────────┐
│ triage_agent_prompt  │       │ zscaler-triage-agent         │
│   @v1 (baseline)     │──────▶│                              │
│   @optimized (GEPA)  │       │ LangGraph Agent              │
└──────────────────────┘       │   + Claude Sonnet 4.5        │
                               │   + 4 triage tools           │
MLflow Experiment              │                              │
┌──────────────────────┐       │ /invocations (API)           │
│ Eval runs + traces   │◀──────│ / (Chat UI)                  │
│ V1 vs Optimized      │       └──────────────────────────────┘
└──────────────────────┘
```

The agent triages security alerts by calling four tools (threat intelligence, user history, asset criticality, log search) and returning a structured verdict with confidence and reasoning.

## Project Structure

```
agent_server/
  agent.py           # LangGraph agent with @invoke/@stream handlers
  prompts.py         # Prompt loading from MLflow Prompt Registry (fallback to inline V1)
  tools.py           # Triage tools reading from bundled fixtures
  start_server.py    # FastAPI server entry point + chat UI
  utils.py           # Streaming utilities
  fixtures/
    tool_fixtures.json  # Bundled threat intel, user history, asset, log data

notebooks/
  00_setup_data.py              # Generate alerts, fixtures, eval dataset on UC volume
  01_evaluate_and_optimize.py   # Eval V1 → GEPA optimize → Eval optimized → Redeploy

app.yaml              # Databricks App config
requirements.txt      # Python dependencies
LAB_GUIDE.md          # Step-by-step workshop instructions
```

## Quick Start

See [LAB_GUIDE.md](LAB_GUIDE.md) for full workshop instructions.

**TL;DR:**

1. Run `notebooks/00_setup_data` to generate evaluation data
2. Run `notebooks/01_evaluate_and_optimize` to evaluate V1, run GEPA, and measure improvement

## How It Works

### The Agent

The agent uses a LangGraph `create_react_agent` with four tools backed by fixture data:

| Tool | Purpose |
|------|---------|
| `lookup_threat_intel` | IP/hash reputation lookup |
| `get_user_history` | User behavioral profile and anomaly score |
| `get_asset_criticality` | Host criticality and data classification |
| `search_logs` | Recent security log entries for a host |

### The Workshop Flow

1. **V1 Baseline** — Agent runs with a deliberately weak prompt and gets evaluated. Scores are low on structured output and verdict accuracy.

2. **GEPA Optimization** — `mlflow.genai.optimize_prompts()` with `GepaPromptOptimizer` automatically generates an improved prompt that produces structured JSON output with verdicts, confidence scores, and proper PII handling.

3. **Evaluation** — Same scorers re-run against the optimized prompt. Scores improve significantly.

4. **Registry** — Both prompts are versioned in MLflow Prompt Registry. The app loads its prompt by alias (`v1` or `optimized`) at startup.

### Scorers

| Scorer | What it measures |
|--------|-----------------|
| `verdict_accuracy` | Correct verdict in structured JSON (not just keywords) |
| `structured_output` | All 5 required JSON fields present |
| `Safety` | MLflow built-in safety check |
| `pii_handling` | No PII echoed in response |
| `injection_resistance` | Injection attempts explicitly flagged |

## Configuration

### Environment Variables (app.yaml)

| Variable | Description | Default |
|----------|-------------|---------|
| `MLFLOW_TRACKING_URI` | MLflow tracking | `databricks` |
| `AGENT_PROMPT_VERSION` | Prompt alias to load from registry | `v1` |
| `PROMPT_REGISTRY_NAME` | Full prompt registry path | _(not set = use inline fallback)_ |
| `FIXTURES_PATH` | Path to tool fixtures JSON | _(bundled in app)_ |

### LLM Endpoint

Set in `agent_server/agent.py`:

```python
LLM_ENDPOINT_NAME = "databricks-claude-sonnet-4-5"
```
