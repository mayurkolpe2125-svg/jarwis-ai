import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types
from gtts import gTTS
import io, base64, json, urllib.parse

st.set_page_config(page_title="J.A.R.V.I.S. // MAYUR'S AI", page_icon="🦾", layout="centered")
st.markdown("<style>.stApp{background:#030812;color:#00f0ff}h1{color:#00f0ff!important;text-shadow:0 0 15px #00f0ff;font-family:monospace;text-align:center}div[data-testid='stTextInput']{opacity:0;height:0;overflow:hidden;margin:0;padding:0}</style>", unsafe_allow_html=True)
st.title("J.A.R.V.I.S. // MARK III")

api_key = st.secrets.get("GEMINI_API_KEY", "").strip()
if not api_key:
    with st.sidebar:
        api_key = st.text_input("Paste Gemini API Key:", type="password").strip()
if not api_key:
    st.info("👈 Paste your Gemini API Key in the sidebar (or set GEMINI_API_KEY in Secrets), Sir.")
    st.stop()

for k, v in [("history", []), ("last_audio", ""), ("launch_url", ""), ("auto_started", False), ("wake_mode", False), ("last_mode", "voice"), ("lang", "en"), ("last_msg_id", "")]:
    if k not in st.session_state:
        st.session_state[k] = v

def make_audio_b64(text, lang):
    try:
        clean = text.replace("*", "").replace("#", "").replace("`", "")
        tts = gTTS(text=clean, lang="mr", slow=False) if lang == "mr" else gTTS(text=clean, lang="en", tld="co.uk", slow=False)
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        return base64.b64encode(fp.read()).decode("utf-8")
    except Exception:
        return ""

def build_app_url(app_name, query):
    q = urllib.parse.quote_plus(query.strip()) if query else ""
    a = app_name.lower().strip()
    if a == "youtube": return f"https://youtube.com{q}" if q else "https://youtube.com"
    if a == "whatsapp": return f"https://whatsapp.com{q}" if q else "https://whatsapp.com"
    if a == "spotify": return f"https://spotify.com{q}" if q else "https://spotify.com"
    if a == "google": return f"https://google.com{q}" if q else "https://google.com"
    return ""

q = st.text_input("voice_bridge", key="voice_bridge_input")
if q and q.count("|") >= 4:
    mode, lang, wake_flag, msg_id, raw = q.split("|", 4)
    txt = raw.strip()
    if msg_id != st.session_state.last_msg_id:
        st.session_state.last_msg_id = msg_id
        st.session_state.lang = lang
        st.session_state.wake_mode = (wake_flag == "1")
        st.session_state.launch_url = ""
        if mode == "clear":
            st.session_state.history, st.session_state.last_audio = [], ""
        elif txt:
            st.session_state.last_mode = mode
            st.session_state.auto_started = (mode == "voice")
            st.session_state.history.append({"sender": "MAYUR", "text": txt})
            lang_rule = "Reply ONLY in natural Marathi (मराठी देवनागरी लिपीत). Address him as 'सर' or 'मयूर'." if lang == "mr" else "Address him as Sir or Mayur. Be concise, witty, polite, and British."
            sys_msg = f"You are Mayur's AI JARVIS. {lang_rule} Keep 'reply' under 3 sentences. You control 4 apps: 'youtube', 'whatsapp', 'spotify', 'google'. If the user asks to open/search/play/message on one of these 4 apps, set 'app' to that app and 'query' to the search text; otherwise 'none' and ''."
            try:
                client = genai.Client(api_key=api_key)
                prompt = "\n".join([f"{m['sender']}: {m['text']}" for m in st.session_state.history[-8:]])
                res = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=sys_msg,
                        temperature=0.5,
                        response_mime_type="application/json",
                        response_schema={
                            "type": "OBJECT",
                            "properties": {
                                "reply": {"type": "STRING"},
                                "app": {"type": "STRING", "enum": ["none", "youtube", "whatsapp", "spotify", "google"]},
                                "query": {"type": "STRING"}
                            },
                            "required": ["reply", "app", "query"]
                        }
                    )
                )
                data = json.loads(res.text)
                reply = data.get("reply", "Done, Sir.").strip()
                if data.get("app", "none") != "none":
                    st.session_state.launch_url = build_app_url(data["app"], data.get("query", ""))
            except Exception as e:
                reply = f"Apologies Sir, error: {e}"
            st.session_state.history.append({"sender": "J.A.R.V.I.S.", "text": reply})
            st.session_state.last_audio = make_audio_b64(reply, lang) if mode == "voice" else ""

cfg_b64 = base64.b64encode(json.dumps({
    "history": st.session_state.history,
    "last_audio": st.session_state.last_audio,
    "launch_url": st.session_state.launch_url,
    "was_started": st.session_state.auto_started,
    "wake_mode": st.session_state.wake_mode,
    "last_mode": st.session_state.last_mode,
    "saved_lang": st.session_state.lang,
}).encode("utf-8")).decode("utf-8")

js_lines = [
    f"const CFG = JSON.parse(atob('{cfg_b64}'));",
    "const langSel = document.getElementById('langSelect');",
    "const wakeChk = document.getElementById('wakeToggle');",
    "const statusEl = document.getElementById('status');",
    "const liveHearEl = document.getElementById('liveHear');",
    "const reactorEl = document.getElementById('reactor');",
    "const logDiv = document.getElementById('log');",
    "const audioEl = document.getElementById('jarvisAudio');",
    "const launchLink = document.getElementById('launchLink');",
    "const btnReplay = document.getElementById('btnReplay');",
    "let currentLang = CFG.saved_lang, wakeWordOnly = CFG.wake_mode;",
    "langSel.value = currentLang; wakeChk.checked = wakeWordOnly;",
    "if (CFG.last_audio) btnReplay.style.display = 'inline-block';",
    "function tickClock(){ document.getElementById('istClock').innerText = new Date().toLocaleTimeString('en-IN',{timeZone:'Asia/Kolkata',hour12:true}) + ' IST'; }",
    "tickClock(); setInterval(tickClock, 1000);",
    "if (!CFG.history.length) { logDiv.innerText = '[MAYUR AI JARVIS]: Online. Try Open YouTube or Search Pune on Google, Sir.'; } else {",
    "  CFG.history.forEach(m => { const r = document.createElement('div'); r.style.marginBottom='8px'; const b = document.createElement('strong'); b.style.color = m.sender==='MAYUR'?'#00f0ff':'#00ff88'; b.innerText = m.sender+': '; const s = document.createElement('span'); s.style.color='#e0faff'; s.textContent = m.text; r.appendChild(b); r.appendChild(s); logDiv.appendChild(r); });",
    "}",
    "logDiv.scrollTop = logDiv.scrollHeight;",
    "if (CFG.launch_url) { launchLink.href = CFG.launch_url; launchLink.style.display = 'inline-block'; const w = window.open(CFG.launch_url, '_blank'); if (!w) statusEl.innerText = 'Pop-up blocked: Click OPEN APP above, Sir.'; }",
    "const SR = window.SpeechRecognition || window.webkitSpeechRecognition;",
    "let rec = null, autoLoop = CFG.was_started, isBusy = false;",
    "function setReactor(lbl, col){ reactorEl.innerText = lbl; reactorEl.style.borderColor = col; reactorEl.style.boxShadow = '0 0 25px ' + col; }",
    "function sendToPython(text, mode){ const clean = text.trim(); if (!clean && mode !== 'clear') return; isBusy = true; if (rec) try{rec.stop();}catch(e){} setReactor('THINKING','#ffaa00'); statusEl.innerText = currentLang==='mr'?'विचार करत आहे, सर...':'Processing, Sir...'; const inputs = window.parent.document.querySelectorAll('input[aria-label=\"voice_bridge\"]'); if (inputs.length>0){ const stInput = inputs[0]; const payload = mode+'|'+currentLang+'|'+(wakeWordOnly?'1':'0')+'|'+Date.now()+'|'+clean; Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set.call(stInput,payload); stInput.dispatchEvent(new Event('input',{bubbles:true})); stInput.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',code:'Enter',keyCode:13,which:13,bubbles:true})); } }",
    "function playAudioB64(b64, onDone){ if(!b64){if(onDone)onDone();return;} isBusy=true; setReactor('SPEAKING','#00ff88'); statusEl.innerText=currentLang==='mr'?'जर्विस बोलत आहे, सर...':'JARVIS speaking, Sir...'; audioEl.src='data:audio/mp3;base64,'+b64; audioEl.onended=()=>{isBusy=false;if(onDone)onDone();}; audioEl.onerror=()=>{isBusy=false;if(onDone)onDone();}; audioEl.play().catch(()=>{isBusy=false;statusEl.innerText='Click REPLAY to hear response, Sir.';if(onDone)onDone();}); }",
    "function startListening(){ if(!autoLoop||isBusy)return; if(!SR){statusEl.innerText='Voice unsupported—use text box below, Sir.';return;} if(!rec){ rec=new SR(); rec.interimResults=true; rec.onresult=(e)=>{ let interim='',finalTxt=''; for(let i=e.resultIndex;i<e.results.length;++i){ if(e.results[i].isFinal)finalTxt+=e.results[i][0].transcript; else interim+=e.results[i][0].transcript; } if(interim)liveHearEl.innerText='Hearing: '+interim; if(finalTxt.trim()){ let spoken=finalTxt.trim(); liveHearEl.innerText=''; if(wakeWordOnly){ if(spoken.toLowerCase().includes('jarvis')||spoken.includes('जर्विस')){ spoken=spoken.replace(/hey jarvis|jarvis|जर्विस/gi,'').trim()||'Yes Sir?'; sendToPython(spoken,'voice'); } else { statusEl.innerText='Ignored (say Jarvis first), Sir.'; } } else { sendToPython(spoken,'voice'); } } }; rec.onerror=(e)=>{statusEl.innerText='Mic error: '+e.error;}; rec.onend=()=>{if(autoLoop&&!isBusy)setTimeout(startListening,300);}; } rec.lang=currentLang==='mr'?'mr-IN':'en-US'; try{rec.start();setReactor('LISTENING','#00f0ff');statusEl.innerText=currentLang==='mr'?'ऐकत आहे, सर... बोला.':'Listening continuously, Sir...';}catch(e){} }",
