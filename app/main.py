"""FastAPI app: chat API + web UI with browser voice (Web Speech API).

Voice uses the browser's built-in SpeechRecognition (STT) and
speechSynthesis (TTS) — no API key needed. The transcript is sent to the
same /chat endpoint as typed text, so identical guardrails apply.
Run: uvicorn app.main:app --reload --port 8000
"""
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from .agent import HelpdeskAgent

app = FastAPI(title="HR/IT Helpdesk Agent")
agent = HelpdeskAgent()


class ChatRequest(BaseModel):
    message: str
    channel: str = "text"  # "text" or "voice" (same pipeline either way)


@app.get("/health")
def health():
    return {"status": "ok", "policy_chunks": len(agent.store.docs)}


@app.post("/chat")
def chat(req: ChatRequest):
    return agent.answer(req.message)


@app.get("/", response_class=HTMLResponse)
def index():
    return INDEX_HTML


INDEX_HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>HR/IT Helpdesk Agent</title>
<style>
 body{font-family:system-ui,sans-serif;max-width:720px;margin:2rem auto;padding:0 1rem}
 #log{border:1px solid #ccc;border-radius:8px;padding:1rem;height:55vh;overflow:auto}
 .user{text-align:right;margin:.5rem 0}.user span{background:#2563eb;color:#fff;
  padding:.5rem .8rem;border-radius:14px;display:inline-block}
 .bot{margin:.5rem 0}.bot span{background:#f1f5f9;padding:.5rem .8rem;
  border-radius:14px;display:inline-block;white-space:pre-wrap}
 .src{font-size:.75rem;color:#64748b;margin-left:.4rem}
 #row{display:flex;gap:.5rem;margin-top:.8rem}
 #msg{flex:1;padding:.6rem;border:1px solid #ccc;border-radius:8px}
 button{padding:.6rem 1rem;border-radius:8px;border:0;background:#2563eb;color:#fff;cursor:pointer}
 #mic{background:#dc2626}
</style></head><body>
<h2>HR/IT Helpdesk Agent</h2>
<p>Ask about leave, VPN, payroll… or tap 🎤 and speak. Try: “How many leave days does E102 have?”</p>
<div id="log"></div>
<div id="row">
 <input id="msg" placeholder="Type your HR/IT question…" onkeydown="if(event.key==='Enter')send('text')">
 <button onclick="send('text')">Send</button>
 <button id="mic" onclick="listen()">🎤 Speak</button>
</div>
<script>
const log=document.getElementById('log'), msg=document.getElementById('msg');
function add(cls,text,src){const d=document.createElement('div');d.className=cls;
 const s=document.createElement('span');s.textContent=text;d.appendChild(s);
 if(src&&src.length){const p=document.createElement('div');p.className='src';
  p.textContent='Sources: '+src.join(' | ');d.appendChild(p);}
 log.appendChild(d);log.scrollTop=log.scrollHeight;}
async function ask(text,channel){add('user',text);
 const r=await fetch('/chat',{method:'POST',headers:{'Content-Type':'application/json'},
  body:JSON.stringify({message:text,channel})});
 const data=await r.json();add('bot',data.answer,data.sources);
 if(channel==='voice'){const u=new SpeechSynthesisUtterance(data.answer);
  speechSynthesis.speak(u);}  // TTS reply
 return data;}
function send(channel){const t=msg.value.trim();if(!t)return;msg.value='';ask(t,channel);}
function listen(){const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
 if(!SR){alert('Speech recognition needs Chrome/Edge.');return;}
 const rec=new SR();rec.lang='en-IN';
 rec.onresult=e=>{const t=e.results[0][0].transcript;ask(t,'voice');}; // STT -> same /chat
 rec.start();}
</script></body></html>"""
