"""Agent server entry point. load_dotenv must run before agent imports (auth config)."""

# ruff: noqa: E402
import os
from pathlib import Path

from dotenv import load_dotenv

# Load env vars from .env before any other imports (agent needs auth config)
load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env", override=True)

import logging

from databricks_ai_bridge.long_running import LongRunningAgentServer
from mlflow.genai.agent_server import setup_mlflow_git_based_version_tracking

logger = logging.getLogger(__name__)

# Need to import the agent to register the functions with the server
import agent_server.agent  # noqa: F401

from agent_server.utils import replace_fake_id


class AgentServer(LongRunningAgentServer):
    def transform_stream_event(self, event, response_id):
        return replace_fake_id(event, response_id)


agent_server = AgentServer(
    "ResponsesAgent",
    enable_chat_proxy=True,
    task_timeout_seconds=float(os.getenv("TASK_TIMEOUT_SECONDS", "3600")),
    poll_interval_seconds=float(os.getenv("POLL_INTERVAL_SECONDS", "1.0")),
)

# Define the app as a module level variable to enable multiple workers
app = agent_server.app  # noqa: F841
try:
    setup_mlflow_git_based_version_tracking()
except Exception:
    logger.info("Git-based version tracking not available (expected in deployed apps).")


# Serve a minimal chat UI at root so the Databricks "Open" button works
from fastapi.responses import HTMLResponse


@app.get("/", response_class=HTMLResponse)
async def root():
    return """<!DOCTYPE html>
<html><head><title>Zscaler Triage Agent</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: -apple-system, system-ui, sans-serif; background: #f5f5f5; height: 100vh; display: flex; flex-direction: column; }
  .header { background: #1b1b1b; color: white; padding: 16px 24px; font-size: 18px; font-weight: 600; }
  .chat { flex: 1; overflow-y: auto; padding: 24px; }
  .msg { max-width: 80%; margin-bottom: 16px; padding: 12px 16px; border-radius: 12px; line-height: 1.5; white-space: pre-wrap; }
  .user { background: #0066cc; color: white; margin-left: auto; }
  .assistant { background: white; border: 1px solid #ddd; }
  .input-row { display: flex; padding: 16px; background: white; border-top: 1px solid #ddd; }
  textarea { flex: 1; padding: 12px; border: 1px solid #ccc; border-radius: 8px; resize: none; font-size: 14px; font-family: inherit; }
  button { margin-left: 8px; padding: 12px 24px; background: #0066cc; color: white; border: none; border-radius: 8px; cursor: pointer; font-size: 14px; }
  button:disabled { background: #999; }
  .spinner { display: inline-block; width: 16px; height: 16px; border: 2px solid #ccc; border-top-color: #333; border-radius: 50%; animation: spin 0.8s linear infinite; }
  @keyframes spin { to { transform: rotate(360deg); } }
</style></head>
<body>
<div class="header">Security Alert Triage Agent</div>
<div class="chat" id="chat"></div>
<div class="input-row">
  <textarea id="input" rows="2" placeholder="Paste an alert to triage..." onkeydown="if(event.key==='Enter'&&!event.shiftKey){event.preventDefault();send()}"></textarea>
  <button id="btn" onclick="send()">Send</button>
</div>
<script>
const chat=document.getElementById('chat'), input=document.getElementById('input'), btn=document.getElementById('btn');
function addMsg(role, text){const d=document.createElement('div');d.className='msg '+role;d.textContent=text;chat.appendChild(d);chat.scrollTop=chat.scrollHeight;return d;}
async function send(){
  const text=input.value.trim(); if(!text)return;
  addMsg('user',text); input.value=''; btn.disabled=true;
  const loading=addMsg('assistant',''); loading.innerHTML='<div class="spinner"></div> Analyzing...';
  try{
    const r=await fetch('/invocations',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({input:[{role:'user',content:text}]})});
    const data=await r.json();
    if(!r.ok){loading.textContent='Error: '+(data.detail||r.statusText);return;}
    const texts=[];
    for(const item of data.output||[]){if(item.type==='message')for(const c of item.content||[])if(c.type==='output_text')texts.push(c.text);}
    loading.textContent=texts.join('\\n')||JSON.stringify(data,null,2);
  }catch(e){loading.textContent='Error: '+e.message;}
  finally{btn.disabled=false; input.focus();}
}
</script></body></html>"""


def main():
    agent_server.run(app_import_string="agent_server.start_server:app")
