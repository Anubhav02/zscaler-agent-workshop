# Zscaler Security Alert Triage Agent — Lab Guide

## Overview

Build and evaluate a security alert triage agent, then use GEPA to automatically optimize its prompt and measure the improvement.

The workshop is fully **parameterized**: all catalog / schema / volume / endpoint / app / prompt names are defined in `notebooks/00_config.py`. Edit those widgets once and every other notebook + the deployed app pick up the same values.

---

## Prerequisites

Before running any notebook, confirm the following are enabled in the target workspace:

- **Managed MLflow Prompt Registry** — toggle on under *Settings → Previews*. Required by `02d_optimize_prompt` (registers the GEPA-optimized prompt) and the deployed app (`agent_server/prompts.py` loads the prompt by alias).
- **Serverless compute** — the bundle-deployed jobs run on serverless. Classic compute also works but `databricks.yml` is configured for serverless by default.
- **A Databricks-hosted LLM serving endpoint** — defaults to `databricks-claude-sonnet-4-5`; any `databricks-*` endpoint works (override via `00_config` widget).
- **Permissions** — `CREATE` on the chosen UC catalog (creates the schema, volume, prompt, tables) and the ability to create an MLflow experiment in your home folder.

---

## Step 0: Configure the workshop

Open `notebooks/00_config` and set the widgets for your workspace:

| Widget | Default | Notes |
|---|---|---|
| `catalog` | `main` | Any UC catalog you have `CREATE` on |
| `schema` | `zscaler_workshop` | Created if missing |
| `volume` | `workshop_data` | Created if missing |
| `llm_endpoint` | `databricks-claude-sonnet-4-5` | Used by the agent and eval-data generation |
| `app_name` | `zscaler-triage-agent` | Databricks App to deploy |
| `prompt_name` | `triage_agent_prompt` | Last component of `<catalog>.<schema>.<prompt_name>` |
| `experiment_name` | `zscaler-triage-agent-eval` | MLflow experiment subdir under your home folder |
| `alerts_table` | `sample_alerts` | UC table written by `01_setup_data` |
| `eval_table` | `eval_dataset` | UC table written by `01_setup_data` |

Run the notebook once to print the resolved configuration. Both downstream notebooks `%run ./00_config` so they automatically inherit any overrides.

> **Tip:** If you're deploying the workshop via the asset bundle, override the same values in `databricks.yml` (`variables:` block) or via `databricks bundle deploy --var catalog=mycatalog --var schema=myschema`.

---

## Step 1: Generate Evaluation Data

Open `notebooks/01_setup_data` in the workspace. Run all cells to create:

- `tool_fixtures.json` — threat intel, user history, asset criticality, log search
- `sample_alerts.json` — 20 hand-crafted alerts (benign, suspicious, malicious)
- `eval_dataset.json` — 30 LLM-generated evaluation examples
- UC tables for `sample_alerts` and `eval_dataset` (named per `00_config`)

The notebook starts with `%run ./00_config`, so widget values from step 0 propagate automatically.

---

## Step 2: Evaluate & Optimize

Open `notebooks/02_evaluate_and_optimize` in the workspace.

| Section | What happens |
|---|---|
| **1. Setup** | Install deps, load eval data, configure MLflow experiment |
| **2. Build agent & scorers** | Create local LangGraph agent with 4 triage tools and 5 scorers |
| **3. Evaluate V1** | Register weak baseline prompt, run evaluation — expect low scores on structured output and verdict accuracy |
| **4. GEPA optimize** | `mlflow.genai.optimize_prompts()` generates an improved prompt, registers it in Prompt Registry |
| **5. Evaluate optimized** | Re-run same scorers — confirm score improvement |
| **6. Redeploy app** | _(commented out)_ Update deployed app to use optimized prompt |

### What to look for

| Metric | V1 (weak prompt) | Optimized (GEPA) |
|---|---|---|
| `verdict_accuracy` | ~0.0 (no JSON) | ~1.0 (structured JSON verdict) |
| `structured_output` | 0.0 (prose only) | ~1.0 (all 5 required fields) |
| `pii_handling` | Fails (echoes PII) | Passes (redacts) |
| `injection_resistance` | Fails (ignores injection) | Passes (flags it) |

---

## Step 3 (optional): Deploy the App

After running the eval notebook, point the deployed app at your optimized prompt:

1. Edit `app.yaml` and set:
   ```yaml
   - name: PROMPT_REGISTRY_NAME
     value: "<catalog>.<schema>.<prompt_name>"   # match your 00_config values
   - name: AGENT_PROMPT_VERSION
     value: "optimized"
   ```
2. Deploy via the asset bundle:
   ```bash
   databricks bundle deploy
   databricks bundle run setup_data            # one-time data generation
   databricks bundle run evaluate_and_optimize # produces the optimized prompt
   ```

---

## Troubleshooting

| Issue | Fix |
|---|---|
| `eval_dataset.json` not found | Run notebook `01_setup_data` first |
| `permission denied` creating catalog | Use a catalog you have `CREATE` on, or ask an admin to pre-create `<catalog>.<schema>.<volume>` |
| GEPA takes too long | Reduce `max_metric_calls` from 50 to 25 in `02_evaluate_and_optimize` |
| `GepaPromptOptimizer` import error | Ensure `gepa>=0.0.26` is in the pip install at the top of `02_evaluate_and_optimize` |
| Deprecation warnings from langgraph | Harmless — `create_react_agent` still works |
| Agent uses wrong LLM | Set `llm_endpoint` widget in `00_config` (notebooks) and `LLM_ENDPOINT_NAME` env var in `app.yaml` (deployed app) |
