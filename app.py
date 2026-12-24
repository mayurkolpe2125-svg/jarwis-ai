import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types
from gtts import gTTS
import io, base64, json, urllib.parse

st.set_page_config(page_title="J.A.R.V.I.S. // MAYUR'S AI", page_icon="🦾", layout="centered")

st.markdown("""<style>
.stApp { background-color: #030812; color: #00f0ff; }
h1 { color: #00f0ff !important; text-shadow: 0 0 15px #00f0ff; font-family: monospace; text-align: center; }
div[data-testid="stTextInput"] { opacity: 0; height: 0px; overflow: hidden; margin: 0; padding: 0; }
</style>""", unsafe_allow_html=True)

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

state_payload = json.dumps({
    "history": st.session_state.history,
    "last_audio": st.session_state.last_audio,
    "launch_url": st.session_state.launch_url,
    "was_started": st.session_state.auto_started,
    "wake_mode": st.session_state.wake_mode,
    "last_mode": st.session_state.last_mode,
    "saved_lang": st.session_state.lang,
})

html_body = """
<div id="jarvisRoot" style="background:#071326;border:2px solid #00f0ff;border-radius:15px;padding:18px;text-align:center;font-family:monospace;color:#00f0ff;">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;border-bottom:1px solid #00f0ff33;padding-bottom:8px;">
    <span style="font-size:12px;">MAYUR'S AI // <span id="istClock">BOOTING...</span></span>
    <div style="display:flex;gap:6px;align-items:center;">
      <label style="font-size:11px;cursor:pointer;background:#030812;padding:4px 7px;border:1px solid #00f0ff66;border-radius:5px;"><input type="checkbox" id="wakeToggle"> Wake: "Jarvis"</label>
      <select id="langSelect" style="background:#030812;color:#00f0ff;border:1px solid #00f0ff;border-radius:5px;padding:4px 6px;font-size:12px;"><option value="en">English</option><option value="mr">मराठी</option></select>
    </div>
  </div>
  <div style="display:flex;justify-content:center;gap:6px;margin-bottom:12px;flex-wrap:wrap;">
    <a href="https://youtube.com" target="_blank" style="text-decoration:none;background:#030812;color:#ff4444;border:1px solid #ff444488;padding:5px 10px;border-radius:6px;font-size:11px;">▶ YouTube</a>
    <a href="https://whatsapp.com" target="_blank" style="text-decoration:none;background:#030812;color:#25d366;border:1px solid #25d36688;padding:5px 10px;border-radius:6px;font-size:11px;">💬 WhatsApp</a>
    <a href="https://spotify.com" target="_blank" style="text-decoration:none;background:#030812;color:#1db954;border:1px solid #1db95488;padding:5px 10px;border-radius:6px;font-size:11px;">🎵 Spotify</a>
    <a href="https://google.com" target="_blank" style="text-decoration:none;background:#030812;color:#4da6ff;border:1px solid #4da6ff88;padding:5px 10px;border-radius:6px;font-size:11px;">🔍 Google</a>
  </div>
  <div id="reactor" style="width:95px;height:95px;margin:0 auto 12px;border-radius:50%;border:4px solid #00f0ff;box-shadow:0 0 25px #00f0ff;display:flex;align-items:center;justify-content:center;font-weight:bold;font-size:12px;">STANDBY</div>
  <div style="display:flex;justify-content:center;gap:8px;margin-bottom:10px;flex-wrap:wrap;">
    <button id="btnStart" type="button" style="background:#00f0ff;color:#030812;border:none;padding:9px 14px;font-weight:bold;border-radius:8px;cursor:pointer;">⚡ START VOICE</button>
    <button id="btnStop" type="button" style="background:#ff2a55;color:#fff;border:none;padding:9px 14px;font-weight:bold;border-radius:8px;cursor:pointer;">🛑 STOP</button>
    <button id="btnReplay" type="button" style="display:none;background:#00ff88;color:#030812;border:none;padding:9px 12px;font-weight:bold;border-radius:8px;cursor:pointer;">🔊 REPLAY</button>
    <a id="launchLink" href="#" target="_blank" style="display:none;background:#ffaa00;color:#030812;text-decoration:none;padding:9px 12px;font-weight:bold;border-radius:8px;font-size:13px;">🚀 OPEN APP</a>
    <button id="btnClear" type="button" style="background:transparent;color:#00f0ff;border:1px solid #00f0ff66;padding:9px 12px;border-radius:8px;cursor:pointer;">🗑️ CLEAR</button>
  </div>
  <div id="status" style="font-size:13px;color:#7ef9ff;">Standby: Ready, Sir.</div>
  <div id="liveHear" style="font-size:12px;color:#ffaa00;min-height:18px;margin-top:4px;"></div>
  <div id="log" style="margin-top:10px;text-align:left;background:#030812;padding:12px;border-radius:10px;height:180px;overflow-y:auto;border:1px solid #00f0ff44;font-size:13px;"></div>
  <div style="margin-top:10px;display:flex;gap:8px;">
    <input id="manualInput" type="text" placeholder="Type command here..." style="flex:1;background:#030812;border:1px solid #00f0ff;color:#00f0ff;padding:9px;border-radius:6px;">
    <button id="btnSend" type="button" style="background:#00f0ff;color:#030812;border:none;padding:9px 16px;font-weight:bold;border-radius:6px;cursor:pointer;">SEND</button>
  </div>
  <audio id="jarvisAudio" style="display:none;"></audio>
</div>
<img src="x" style="display:none;" onerror="
const CFG = JSON.parse(this.getAttribute('data-cfg'));
const langSel = document.getElementById('langSelect');
const wakeChk = document.getElementById('wakeToggle');
const statusEl = document.getElementById('status');
const liveHearEl = document.getElementById('liveHear');
const reactorEl = document.getElementById('reactor');
const logDiv = document.getElementById('log');
const audioEl = document.getElementById('jarvisAudio');
const launchLink = document.getElementById('launchLink');
const btnReplay = document.getElementById('btnReplay');
let currentLang = CFG.saved_lang;
