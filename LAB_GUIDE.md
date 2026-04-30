# Zscaler Security Alert Triage Agent — Lab Guide

## Overview

Build and evaluate a security alert triage agent, then use GEPA to automatically optimize its prompt and measure the improvement.

**Workspace:** `https://adb-7405612641037275.15.azuredatabricks.net`
**Catalog:** `catalog_5ae8fj_wikrnw` | **Schema:** `zs_workshop`

---

## Step 1: Generate Evaluation Data

Open `notebooks/00_setup_data` in the workspace. Run all cells to create:

- `tool_fixtures.json` — threat intel, user history, asset criticality, log search
- `sample_alerts.json` — 20 hand-crafted alerts (benign, suspicious, malicious)
- `eval_dataset.json` — 30 LLM-generated evaluation examples

Widget defaults are pre-configured. No changes needed.

---

## Step 2: Evaluate & Optimize

Open `notebooks/01_evaluate_and_optimize` in the workspace.

| Section | What happens |
|---------|-------------|
| **1. Setup** | Install deps, load eval data, configure MLflow experiment |
| **2. Build agent & scorers** | Create local LangGraph agent with 4 triage tools and 5 scorers |
| **3. Evaluate V1** | Register weak baseline prompt, run evaluation — expect low scores on structured output and verdict accuracy |
| **4. GEPA optimize** | `mlflow.genai.optimize_prompts()` generates an improved prompt, registers it in Prompt Registry |
| **5. Evaluate optimized** | Re-run same scorers — confirm score improvement |
| **6. Redeploy app** | _(commented out)_ Update deployed app to use optimized prompt |

### What to look for

| Metric | V1 (weak prompt) | Optimized (GEPA) |
|--------|-------------------|-------------------|
| `verdict_accuracy` | ~0.0 (no JSON) | ~1.0 (structured JSON verdict) |
| `structured_output` | 0.0 (prose only) | ~1.0 (all 5 required fields) |
| `pii_handling` | Fails (echoes PII) | Passes (redacts) |
| `injection_resistance` | Fails (ignores injection) | Passes (flags it) |

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `eval_dataset.json` not found | Run notebook 00 first |
| GEPA takes too long | Reduce `max_metric_calls` from 50 to 25 |
| `GepaPromptOptimizer` import error | Ensure `gepa>=0.0.26` is in the pip install |
| Deprecation warnings from langgraph | Harmless — `create_react_agent` still works |
